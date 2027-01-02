"""ZEAL Core runtime: module registry, evaluation loop, arbitration, persistence.

Implements ZEAL-018 MC-002..MC-012 and ZEAL-020 IF-003..IF-009 for the Core
skeleton. Physical control is not available in this build (gateway.py).
"""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
from math import isfinite
import logging
from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from .schedule import current as current_holiday
from .weekly import validate, resolve

from .const import (
    AUDIT_MAX_ENTRIES,
    CONTROLLER_TIMEOUT,
    DEFAULT_TARIFF,
    DOMAIN,
    SIGNAL_STATUS,
    STATIC_URL,
    STORE_CORE_CONFIG,
    STORE_MODULE_CONFIG,
    STORE_MODULE_RUNTIME,
    STORE_VERSION,
)
from .contract.reasons import is_valid_code
from .contract.registry import IncompatibleContract, RegistrationRejected
from .recovery import current_runtime, load_state, valid_tariff
from .contract.types import (
    Charge, Demand, PriorityClass, SetMode, SetTemperature,
    ControllerResult,
    DemandPlan,
    EquipmentState,
    GatewayOutcome,
    Intent,
    MODULE_PRIORITY_CLASSES,
    ModuleManifest,
    ModuleStatus,
    OperatingMode,
    SafetyState,
    Snapshot,
    TariffState,
    TariffWindow,
)
from .contract.version import CONTRACT_VERSION, best_supported
from .gateway import Gateway, VirtualWaterHeater
from .safety import SafetyRule, build_rule

_LOGGER = logging.getLogger(__name__)

ALLOWED_MODES = (OperatingMode.SIMULATION, OperatingMode.MONITOR, OperatingMode.SHADOW)


@dataclass
class RegisteredModule:
    manifest: ModuleManifest
    contract_version: str
    controller: Any
    mode: OperatingMode
    config_store: Store
    runtime_store: Store
    config: dict[str, Any]
    runtime: dict[str, Any]
    status: ModuleStatus | None = None
    plans: tuple[DemandPlan, ...] = ()
    errors: int = 0
    timeouts: int = 0
    consecutive_faults: int = 0
    last_error: str | None = None
    last_evaluated: datetime | None = None
    static_url: str | None = None
    unsub_timer: Callable[[], None] | None = None
    last_actions: dict[str, Any] = field(default_factory=dict)


class CoreModuleHandle:
    """ModuleHandle implementation given to a module on registration."""

    def __init__(self, core: "ZealCore", module_id: str, contract_version: str) -> None:
        self._core = core
        self.module_id = module_id
        self.contract_version = contract_version

    async def async_unregister(self, reason: str) -> None:
        await self._core.registry.async_unregister(self.module_id, reason)

    async def async_register_static_path(self, directory: Path) -> str:
        return await self._core.async_register_static_path(self.module_id, Path(directory))

    def register_ws_command(self, name: str, schema: dict, handler, *, admin: bool = False) -> None:
        self._core.register_module_ws(self.module_id, name, schema, handler, admin=admin)

    def add_virtual_equipment(self, equipment_id: str, kind: str, **params: Any) -> None:
        if kind != "water_heater":
            raise RegistrationRejected(f"unsupported virtual equipment kind {kind!r}")
        if equipment_id in self._core.gateway.virtual:
            raise RegistrationRejected(f"equipment {equipment_id!r} already exists")
        self._core.gateway.virtual[equipment_id] = VirtualWaterHeater(
            equipment_id=equipment_id, owner=self.module_id, **params
        )
        self._core.bind_rules(equipment_id, self.module_id)

    async def async_request_evaluation(self, trigger: str = "module") -> None:
        await self._core.async_evaluate(trigger)


class ModuleRegistry:
    def __init__(self, core: "ZealCore") -> None:
        self._core = core
        self.modules: dict[str, RegisteredModule] = {}
        self.rules: dict[str, list[SafetyRule]] = {}  # equipment -> bound rules
        self.rules_for_module: dict[str, list[SafetyRule]] = {}

    async def async_register(self, manifest: ModuleManifest) -> CoreModuleHandle:
        core = self._core
        mid = manifest.module_id
        if not is_valid_code(f"{mid}.x") or "." in mid:
            raise RegistrationRejected(f"invalid module id {mid!r}")
        if not isinstance(manifest.temperature_targets, Mapping):
            raise RegistrationRejected("Invalid temperature targets")
        for key, bounds in manifest.temperature_targets.items():
            if (not isinstance(key, str) or not is_valid_code(f"{mid}.{key}")
                    or not isinstance(bounds, tuple) or len(bounds) != 2
                    or not all(type(v) in (int, float) and -273.15 <= v <= 1000 for v in bounds)
                    or bounds[0] >= bounds[1]):
                raise RegistrationRejected("Invalid temperature target or limits")
        if mid in self.modules:
            raise RegistrationRejected(f"module {mid!r} is already registered")
        version = best_supported(CONTRACT_VERSION, tuple(manifest.contract_versions))
        if version is None:
            core.raise_issue(mid, "incompatible_contract", {
                "module": manifest.name, "core": CONTRACT_VERSION,
                "module_versions": ", ".join(manifest.contract_versions)})
            raise IncompatibleContract(
                f"{manifest.name} supports contract {manifest.contract_versions}; Core provides {CONTRACT_VERSION}"
            )
        for code in manifest.reason_codes:
            if not is_valid_code(code) or not code.startswith(mid + "."):
                raise RegistrationRejected(f"invalid reason code {code!r}")
        try:
            rules = [build_rule(ref) for ref in manifest.safety_rules]
        except KeyError as err:
            raise RegistrationRejected(f"unknown safety rule {err.args[0]!r}") from err
        except ValueError as err:
            raise RegistrationRejected(f"invalid safety rule parameters: {err}") from err
        view_ids = [v.view_id for v in manifest.views]
        if len(view_ids) != len(set(view_ids)):
            raise RegistrationRejected("duplicate view ids")

        config_store = Store(core.hass, STORE_VERSION, STORE_MODULE_CONFIG.format(module_id=mid))
        runtime_store = Store(core.hass, STORE_VERSION, STORE_MODULE_RUNTIME.format(module_id=mid))
        stored_config, config_error = await load_state(config_store, f"{mid} settings")
        schema = stored_config.get("schema_version", manifest.config_schema_version)
        if (type(schema) is not int or schema < 1
                or not isinstance(stored_config.get("values", {}), dict)):
            config_error = True
            stored_config = {}
        elif schema > manifest.config_schema_version:
            raise RegistrationRejected("stored configuration requires a newer module")
        config = self._migrate_config(manifest, stored_config)
        saved, runtime_error = await load_state(runtime_store, f"{mid} runtime")
        runtime = current_runtime(saved, dt_util.utcnow())
        try:
            controller = manifest.controller_factory(dict(config.get("values", {})))
        except Exception as err:  # noqa: BLE001 - isolate module faults
            raise RegistrationRejected(f"controller could not be created: {err}") from err

        try:
            mode = OperatingMode(core.config["modes"].get(mid, OperatingMode.SIMULATION.value))
        except (TypeError, ValueError):
            mode = OperatingMode.MONITOR
            config_error = True
        if core.recovery_error or config_error or runtime_error or mode not in ALLOWED_MODES:
            mode = OperatingMode.MONITOR
            core.audit(mid, "module.recovery_monitor", {})
        if stored_config and config != stored_config:
            await config_store.async_save(config)
        if runtime != saved:
            await runtime_store.async_save(runtime)
        module = RegisteredModule(
            manifest=manifest, contract_version=version, controller=controller, mode=mode,
            config_store=config_store, runtime_store=runtime_store, config=config, runtime=runtime,
        )
        self.modules[mid] = module
        self.rules_for_module[mid] = rules
        module.unsub_timer = async_track_time_interval(
            core.hass, core.make_timer_callback(), manifest.reconcile_interval
        )
        ir.async_delete_issue(core.hass, DOMAIN, f"{mid}_incompatible_contract")
        core.audit("core", "module.registered", {"module": mid, "version": manifest.version,
                                                 "contract": version, "mode": mode.value})
        _LOGGER.info("ZEAL module %s %s registered (contract %s, mode %s)",
                     mid, manifest.version, version, mode.value)
        async_dispatcher_send(core.hass, SIGNAL_STATUS)
        return CoreModuleHandle(core, mid, version)

    async def async_unregister(self, module_id: str, reason: str) -> None:
        module = self.modules.pop(module_id, None)
        if module is None:
            return
        core = self._core
        ir.async_delete_issue(core.hass, DOMAIN, f"{module_id}_controller_fault")
        if module.unsub_timer:
            module.unsub_timer()
        released = core.gateway.release(module_id)
        # Simulation equipment belongs to the module and leaves with it; its
        # rule binding goes with it. Rules bound to physical equipment would be
        # retained by Core (MC-006) — none exist in this build.
        for eid in [e for e, eq in core.gateway.virtual.items() if eq.owner == module_id]:
            core.gateway.virtual.pop(eid)
            self.rules.pop(eid, None)
        self.rules_for_module.pop(module_id, None)
        core.audit("core", "module.unregistered", {"module": module_id, "reason": reason,
                                                   "released": released})
        async_dispatcher_send(core.hass, SIGNAL_STATUS)

    @staticmethod
    def _migrate_config(manifest: ModuleManifest, stored: dict) -> dict:
        version = int(stored.get("schema_version", manifest.config_schema_version))
        values = dict(stored.get("values", {}))
        while version < manifest.config_schema_version:
            migrate = manifest.config_migrations.get(version)
            if migrate is None:
                raise RegistrationRejected(f"no config migration from schema {version}")
            values = migrate(values)
            version += 1
        return {"schema_version": version, "values": values}


class ZealCore:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.registry = ModuleRegistry(self)
        self.gateway = Gateway()
        self.config: dict[str, Any] = {}
        self._config_store = Store(hass, STORE_VERSION, STORE_CORE_CONFIG)
        self._audit: deque[dict[str, Any]] = deque(maxlen=AUDIT_MAX_ENTRIES)
        self._lock = asyncio.Lock()
        self.config_lock = asyncio.Lock()
        self._inflight: dict[str, asyncio.Future] = {}
        self._revision = 0
        self._static_registered: set[str] = set()

    # -- lifecycle ---------------------------------------------------------
    async def async_setup(self) -> None:
        self.config, self.recovery_error = await load_state(self._config_store, "settings")
        self.config.setdefault("modes", {})
        if not isinstance(self.config["modes"], dict):
            self.config["modes"] = {}
            self.recovery_error = True
        disabled = self.config.get("disabled_modules", [])
        if not isinstance(disabled, list) or not all(isinstance(mid, str) for mid in disabled):
            self.config["disabled_modules"] = []
            self.recovery_error = True
        schedule = self.config.get("schedule", {})
        if (not isinstance(schedule, dict)
                or not all(isinstance(schedule.get(k, {}), dict) for k in ("profiles", "selections"))):
            self.config.pop("schedule", None)
            self.recovery_error = True
        if "tariff" in self.config and not valid_tariff(self.config["tariff"]):
            self.recovery_error = True
            del self.config["tariff"]
        self.config.setdefault("tariff", dict(DEFAULT_TARIFF))
        if self.recovery_error:
            self.audit("core", "core.recovery_monitor", {})

    async def async_shutdown(self) -> None:
        for mid in list(self.registry.modules):
            await self.registry.async_unregister(mid, "core_unloaded")

    def make_timer_callback(self):
        @callback
        def _tick(now: datetime) -> None:
            self.hass.async_create_task(self.async_evaluate("timer"))
        return _tick

    # -- configuration -----------------------------------------------------
    def enabled(self, mid):
        return mid in self.registry.modules and mid not in self.config.get("disabled_modules", ())

    async def async_set_enabled(self, mid, enabled):
        async with self.config_lock, self._lock:
            if mid not in self.registry.modules:
                raise ValueError("Module is no longer installed.")
            if self.enabled(mid) == enabled:
                return
            module = self.registry.modules[mid]
            disabled = set(self.config.get("disabled_modules", []))
            if enabled:
                disabled.discard(mid)
            else:
                disabled.add(mid)
            updated = dict(self.config, disabled_modules=sorted(disabled))
            if not enabled:
                schedule = self.config.get("schedule", {})
                selections = schedule.get("selections", {})
                kept = {key: value for key, value in selections.items() if not key.startswith(mid + ".")}
                if len(kept) != len(selections):
                    updated["schedule"] = dict(schedule, selections=kept,
                                               revision=schedule.get("revision", 0) + 1)
            await self._config_store.async_save(updated)
            self.config.update(updated)
            if not enabled:
                self.gateway.release(mid)
                module.status = None
                module.plans = ()
                module.last_actions.clear()
                module.last_evaluated = None
            self.audit("core", "module.enabled" if enabled else "module.disabled", {"module": mid})
        await self.async_evaluate("module_change")

    async def async_set_mode(self, module_id: str, mode: OperatingMode) -> None:
        if mode not in ALLOWED_MODES:
            raise ValueError("Active mode is not available in this build")
        async with self.config_lock, self._lock:
            if not self.enabled(module_id):
                raise ValueError("Enable the module before changing mode.")
            module = self.registry.modules[module_id]
            modes = {**self.config["modes"], module_id: mode.value}
            await self._config_store.async_save(dict(self.config, modes=modes))
            self.config["modes"] = modes
            if mode in (OperatingMode.MONITOR, OperatingMode.SHADOW):
                self.gateway.release(module_id)
            module.mode = mode
        self.audit("core", "module.mode_changed", {"module": module_id, "mode": mode.value})
        await self.async_evaluate("mode_change")

    def bind_rules(self, equipment_id: str, module_id: str) -> None:
        rules = self.registry.rules_for_module.get(module_id, [])
        self.registry.rules[equipment_id] = list(rules)

    # -- tariff --------------------------------------------------------------
    def tariff_state(self, now: datetime) -> TariffState:
        cfg = self.config.get("tariff") or DEFAULT_TARIFF
        tz = ZoneInfo(self.hass.config.time_zone)
        local = now.astimezone(tz)
        windows: list[TariffWindow] = []
        for day in (local.date() - timedelta(days=1), local.date(), local.date() + timedelta(days=1)):
            for w in cfg.get("windows", []):
                start = datetime.combine(day, time.fromisoformat(w["start"]), tz)
                end = datetime.combine(day, time.fromisoformat(w["end"]), tz)
                if end <= start:
                    end += timedelta(days=1)
                windows.append(TariffWindow(start, end, float(w["price"]), bool(cfg.get("estimate"))))
        windows = [w for w in windows if w.end > now]
        current = next((w.price for w in windows if w.start <= now < w.end), cfg.get("standard_price"))
        return TariffState(current_price=current, standard_price=cfg.get("standard_price"), windows=tuple(sorted(windows, key=lambda w: w.start)),
                           estimate=bool(cfg.get("estimate")))

    # -- evaluation ----------------------------------------------------------
    def schedule_targets(self):
        return {f"{mid}.{key}": bounds
                for mid, module in self.registry.modules.items() if self.enabled(mid)
                for key, bounds in module.manifest.temperature_targets.items()}

    def weekly_state(self, now, owner=None):
        profiles = self.config.get("schedule", {}).get("profiles", {})
        result = {}
        for key, bounds in self.schedule_targets().items():
            if owner is not None and key.split(".", 1)[0] != owner:
                continue
            if key not in profiles:
                continue
            try:
                profile = validate(profiles[key], bounds)
                selections = self.config["schedule"].get("selections", {}).get(key, {})
                result[key] = resolve(profile, selections, now, self.hass.config.time_zone)
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                result[key] = {"error": str(exc)}
        return result

    def build_snapshot(self, module: RegisteredModule, now: datetime, trigger: str) -> Snapshot:
        mid = module.manifest.module_id
        equipment: dict[str, EquipmentState] = {}
        modes: dict[str, OperatingMode] = {}
        limits: dict[str, dict[str, float]] = {}
        for eid, eq in self.gateway.virtual.items():
            if eq.owner != mid:
                continue
            equipment[eid] = EquipmentState(
                equipment_id=eid, kind=eq.kind, available=True, reported=eq.reported(),
                capabilities={"target_temperature": "verified", "charge": "verified"},
                value_age=timedelta(0), health="ok",
                last_outcome=self.gateway.last_outcome.get(eid), virtual=True,
            )
            modes[eid] = module.mode
            merged: dict[str, float] = {}
            for rule in self.registry.rules.get(eid, []):
                merged.update(rule.limits())
            if merged:
                limits[eid] = merged
        other_plans = tuple(p for m in self.registry.modules.values()
                            if m.manifest.module_id != mid for p in m.plans)
        return Snapshot(
            now=now, timezone=self.hass.config.time_zone, revision=self._revision, trigger=trigger,
            mode=modes, equipment=equipment, tariff=self.tariff_state(now),
            safety=SafetyState(limits=limits), plans=other_plans,
            config={**module.config.get("values", {}),
                    "core_weekly": self.weekly_state(now.timestamp(), mid),
                    "core_holiday": current_holiday(self.config.get("schedule", {}), now.timestamp()),
                    "boost_ended": 0 <= now.timestamp() - self.config.get("schedule", {}).get("boost_until", 0) < 120,
                    "core_boost": self.config.get("schedule", {}).get("boost_until", 0) > now.timestamp()}, runtime=current_runtime(module.runtime, now),
        )

    async def async_evaluate(self, trigger: str = "manual") -> None:
        async with self._lock:
            now = dt_util.now()
            self._revision += 1
            self.gateway.advance(now)
            candidates: dict[str, list[tuple[str, Intent]]] = {}
            for mid in sorted(self.registry.modules):
                if not self.enabled(mid):
                    continue
                module = self.registry.modules[mid]
                result = await self._run_controller(module, now, trigger)
                if result is None:
                    continue
                module.status = result.status
                module.plans = tuple(replace(p, module_id=mid) for p in result.plans)
                if result.runtime_update is not None:
                    updated = current_runtime(dict(result.runtime_update), dt_util.utcnow())
                    if updated != module.runtime:
                        await module.runtime_store.async_save(updated)
                        module.runtime = updated
                for intent in result.intents:
                    rejection = self.gateway.reject_invalid(now, mid, intent)
                    if rejection is not None:
                        self._audit_change(module, now, intent.target, intent, rejection.outcome,
                                           list(rejection.reason_codes))
                        continue
                    candidates.setdefault(intent.target, []).append((mid, intent))
            for target, items in candidates.items():
                items.sort(key=lambda mi: (mi[1].priority_class.rank, mi[0]))
                winner_mid, winner = items[0]
                for loser_mid, loser in items[1:]:
                    self.audit(loser_mid, "intent.superseded", {
                               "target": target, "action": repr(loser.action),
                               "winner": winner_mid, "priority": loser.priority_class.value,
                               "reason_codes": ["core.gateway.superseded"]})
                self._apply(now, winner_mid, winner)
            async_dispatcher_send(self.hass, SIGNAL_STATUS)

    async def _run_controller(self, module: RegisteredModule, now: datetime,
                              trigger: str) -> ControllerResult | None:
        mid = module.manifest.module_id
        # A timed-out executor thread can still be inside a stateful controller.
        if mid in self._inflight:
            return None

        def finished(future):
            if self._inflight.get(mid) is future:
                del self._inflight[mid]
            if not future.cancelled():
                future.exception()  # Consume late failures without applying late results.

        snapshot = self.build_snapshot(module, now, trigger)
        try:
            job = self.hass.async_add_executor_job(module.controller.evaluate, snapshot)
            self._inflight[mid] = job
            job.add_done_callback(finished)
            result = await asyncio.wait_for(asyncio.shield(job), CONTROLLER_TIMEOUT)
        except TimeoutError:
            return self._module_fault(module, "core.module.timeout", "evaluation timed out")
        except Exception as err:  # noqa: BLE001 - isolate module faults (MC-004)
            _LOGGER.exception("ZEAL module %s controller error", mid)
            return self._module_fault(module, "core.module.error", repr(err))
        try:
            problem = _validate_result(result, mid)
        except Exception as err:  # Malformed nested data belongs to this module alone.
            problem = repr(err)
        if problem:
            return self._module_fault(module, "core.module.invalid_output", problem)
        if module.last_error:
            self.audit(mid, "module.recovered", {})
        if module.last_error or module.last_evaluated is None:
            ir.async_delete_issue(self.hass, DOMAIN, f"{mid}_controller_fault")
        module.consecutive_faults = 0
        module.last_error = None
        module.last_evaluated = dt_util.now()
        return result

    def _module_fault(self, module: RegisteredModule, code: str, detail: str) -> None:
        if code == "core.module.timeout":
            module.timeouts += 1
        else:
            module.errors += 1
        module.consecutive_faults += 1
        module.status = None
        if module.last_error != code:
            self.raise_issue(module.manifest.module_id, "controller_fault", {
                "module": module.manifest.name, "reason": code,
            })
        module.last_error = code
        module.plans = ()
        self.audit(module.manifest.module_id, "module.fault", {"reason_codes": [code], "detail": detail})
        return None

    def _apply(self, now: datetime, module_id: str, intent: Intent) -> None:
        module = self.registry.modules[module_id]
        target = intent.target
        safety_codes: list[str] = []
        equipment = self.gateway.virtual.get(target)
        reported = equipment.reported() if equipment else {}
        current: Intent | None = intent
        for rule in self.registry.rules.get(target, []):
            decision = rule.apply(current, reported)
            safety_codes.extend(decision.reason_codes)
            current = decision.intent
            if current is None:
                break
        if current is None:
            self._audit_change(module, now, target, intent, GatewayOutcome.REJECTED, safety_codes)
            return
        record = self.gateway.execute(now, module_id, current, module.mode)
        self._audit_change(module, now, target, current, record.outcome,
                           safety_codes + list(record.reason_codes), requested=intent)

    def _audit_change(self, module, now, target, intent, outcome, codes, requested=None) -> None:
        original = repr((requested or intent).action)
        key = (original, repr(intent.action), outcome.value, module.mode, intent.priority_class,
               tuple(intent.reason_codes), tuple(codes))
        if module.last_actions.get(target) == key:
            return
        module.last_actions[target] = key
        self.audit(module.manifest.module_id, "intent.outcome", {
            "requested": original, "mode": module.mode.value,
            "target": target, "action": repr(intent.action), "outcome": outcome.value,
            "priority": intent.priority_class.value,
            "reason_codes": list(intent.reason_codes) + list(codes),
        }, when=now)

    # -- audit / issues / static ------------------------------------------------
    def audit(self, source: str, event: str, data: dict[str, Any], when: datetime | None = None) -> None:
        self._audit.append({"when": (when or dt_util.now()).isoformat(), "source": source,
                            "event": event, **data})

    def audit_entries(self, limit: int = 100) -> list[dict[str, Any]]:
        return list(self._audit)[-limit:]

    def raise_issue(self, module_id: str, key: str, placeholders: dict[str, str]) -> None:
        ir.async_create_issue(self.hass, DOMAIN, f"{module_id}_{key}", is_fixable=False,
                              severity=ir.IssueSeverity.ERROR, translation_key=key,
                              translation_placeholders=placeholders)

    async def async_register_static_path(self, module_id: str, directory: Path) -> str:
        from homeassistant.components.http import StaticPathConfig

        url = f"{STATIC_URL}/{module_id}"
        if url not in self._static_registered:
            await self.hass.http.async_register_static_paths(
                [StaticPathConfig(url, str(directory), cache_headers=False)]
            )
            self._static_registered.add(url)
        module = self.registry.modules.get(module_id)
        if module:
            module.static_url = url
        return url

    def register_module_ws(self, module_id: str, name: str, schema: dict, handler, *, admin: bool) -> None:
        """Register zeal/<module>/<name>. Re-registration after a module reload
        replaces the handler; HA itself keeps one command per type."""
        command = f"{DOMAIN}/{module_id}/{name}"
        handlers = self.hass.data[DOMAIN].setdefault("ws_handlers", {})
        first = command not in handlers
        handlers[command] = (handler, admin)
        if not first:
            return

        @websocket_api.websocket_command({vol.Required("type"): command, **schema})
        @websocket_api.async_response
        async def _ws(hass, connection, msg):
            data = hass.data.get(DOMAIN) or {}
            core = data.get("core")
            current = data.get("ws_handlers", {}).get(command)
            if core is None or current is None or not core.enabled(module_id):
                connection.send_error(msg["id"], "module_unavailable", f"{module_id} is not loaded")
                return
            fn, needs_admin = current
            if needs_admin and not connection.user.is_admin:
                connection.send_error(msg["id"], "unauthorized", "Administrator access required")
                return
            try:
                result = await fn(core.facade(module_id),
                                  {k: v for k, v in msg.items() if k not in ("id", "type")})
            except vol.Invalid as err:
                connection.send_error(msg["id"], "invalid_format", str(err))
                return
            connection.send_result(msg["id"], result)

        websocket_api.async_register_command(self.hass, _ws)

    def facade(self, module_id: str) -> "ModuleFacade":
        return ModuleFacade(self, module_id)

    # -- serialisation for UI --------------------------------------------------
    def describe_modules(self, is_admin: bool) -> list[dict[str, Any]]:
        out = []
        for mid in sorted(self.registry.modules):
            m = self.registry.modules[mid]
            enabled = self.enabled(mid)
            if not enabled and not is_admin:
                continue
            views = [
                {**_jsonable(asdict(v)),
                 "module_url": (v.module_url or (f"{m.static_url}/{mid}.js" if m.static_url else None))}
                for v in sorted(m.manifest.views, key=lambda v: v.order)
                if is_admin or v.permission.value == "standard"
            ]
            out.append({
                "module_id": mid, "name": m.manifest.name, "icon": m.manifest.icon,
                "version": m.manifest.version, "contract_version": m.contract_version,
                "mode": m.mode.value, "views": views if enabled else [], "enabled": enabled,
                "schedule_labels": {
                    f"{mid}.{key}": m.manifest.target_labels.get(key, key.replace("_", " ").title())
                    for key in m.manifest.temperature_targets if enabled and is_admin
                },
                "cylinder_boost": enabled and is_admin and m.manifest.cylinder_boost,
                "status": _jsonable(asdict(m.status)) if m.status else None,
                "plans": [_jsonable(asdict(p)) for p in m.plans],
                "health": ("disabled" if not enabled else "fault" if m.last_error else
                           "healthy" if m.last_evaluated else "pending"),
                "available": m.last_evaluated is not None and not m.last_error,
                **({"diagnostics": {
                    "errors": m.errors,
                    "timeouts": m.timeouts,
                    "consecutive_faults": m.consecutive_faults,
                    "equipment": sorted(eid for eid, eq in self.gateway.virtual.items()
                                        if eq.owner == mid),
                }} if is_admin else {}),
                "last_error": m.last_error,
                "last_evaluated": m.last_evaluated.isoformat() if m.last_evaluated else None,
                "reason_codes": dict(m.manifest.reason_codes),
                "equipment": {eid: eq.reported() for eid, eq in self.gateway.virtual.items()
                              if eq.owner == mid},
            })
        return out


class ModuleFacade:
    """Limited Core services available to module WebSocket handlers (IF-009)."""

    def __init__(self, core: ZealCore, module_id: str) -> None:
        self._core = core
        self.module_id = module_id

    @property
    def config(self) -> dict[str, Any]:
        return dict(self._core.registry.modules[self.module_id].config.get("values", {}))

    async def async_update_config(self, values: dict[str, Any]) -> dict[str, Any]:
        async with self._core._lock:
            module = self._core.registry.modules[self.module_id]
            new_values = {**module.config.get("values", {}), **values}
            controller = module.manifest.controller_factory(dict(new_values))
            updated = dict(module.config, values=new_values)
            await module.config_store.async_save(updated)
            module.config = updated
            module.controller = controller
        self._core.audit(self.module_id, "module.config_changed", {"keys": sorted(values)})
        await self._core.async_evaluate("config_change")
        return dict(new_values)

    async def async_update_runtime(self, values: dict[str, Any]) -> None:
        """Persist a module runtime update and reconcile equipment."""
        async with self._core._lock:
            module = self._core.registry.modules[self.module_id]
            updated = {**module.runtime, **values}
            if updated != module.runtime:
                await module.runtime_store.async_save(updated)
                module.runtime = updated
        await self._core.async_evaluate("module_ws")

    async def async_reset_simulation(self, equipment_id: str) -> None:
        """Reset an owned virtual cylinder while preserving its model settings."""
        async with self._core._lock:
            equipment = self._core.gateway.virtual.get(equipment_id)
            if equipment is None or equipment.owner != self.module_id:
                raise vol.Invalid("unknown equipment")
            equipment.temperature = 45.0
            equipment.target_temperature = 45.0
            equipment.charging = False
            equipment.charge_until = None
            equipment.last_update = dt_util.now()
            equipment.energy_kwh = 0.0
            equipment.draws.clear()
        await self._core.async_evaluate("simulation_reset")

    def simulate_draw(self, equipment_id: str, drop_c: float) -> None:
        eq = self._core.gateway.virtual.get(equipment_id)
        if eq is None or eq.owner != self.module_id:
            raise vol.Invalid("unknown equipment")
        eq.advance(dt_util.now())
        eq.temperature -= drop_c

    async def async_request_evaluation(self) -> None:
        await self._core.async_evaluate("module_ws")


def _validate_result(result: Any, module_id: str) -> str | None:
    if not isinstance(result, ControllerResult):
        return "controller did not return ControllerResult"
    if result.runtime_update is not None and not isinstance(result.runtime_update, Mapping):
        return "invalid runtime update"
    if result.status is not None and not isinstance(result.status, ModuleStatus):
        return "invalid module status"
    if not isinstance(result.intents, tuple) or not isinstance(result.plans, tuple):
        return "expected tuples of intents and plans"
    for intent in result.intents:
        if not isinstance(intent, Intent):
            return "intent has wrong type"
        if intent.priority_class not in MODULE_PRIORITY_CLASSES:
            return "modules may not use SAFETY priority"
        if not isinstance(intent.priority_class, PriorityClass):
            return "invalid priority"
        if not isinstance(intent.target, str) or not intent.target.strip():
            return "invalid target"
        action = intent.action
        if not isinstance(action, (Charge, Demand, SetTemperature, SetMode)):
            return "unknown action"
        if isinstance(action, Charge) and not isinstance(action.start, bool):
            return "invalid charge state"
        if isinstance(action, Demand) and not isinstance(action.on, bool):
            return "invalid demand state"
        if isinstance(action, SetMode) and not isinstance(action.mode, str):
            return "invalid mode"
        if isinstance(action, SetTemperature) or (
            isinstance(action, Charge) and action.until_temperature is not None
        ):
            value = action.temperature if isinstance(action, SetTemperature) else action.until_temperature
            if type(value) not in (int, float) or not isfinite(value):
                return "invalid temperature"
        if not isinstance(intent.valid_until, datetime) or intent.valid_until.utcoffset() is None:
            return "valid_until must be timezone-aware"
        for code in intent.reason_codes:
            if not is_valid_code(code) or not code.startswith(module_id + "."):
                return f"invalid reason code {code!r}"
    for plan in result.plans:
        if not isinstance(plan, DemandPlan):
            return "plan has wrong type"
        for w in plan.windows:
            if w.start >= w.end:
                return "plan window has no length"
    return None


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, timedelta):
        return value.total_seconds()
    if hasattr(value, "value") and isinstance(getattr(value, "value"), str):
        return value.value
    return value
