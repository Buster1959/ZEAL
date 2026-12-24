"""ZEAL Core integration tests (MC-002..MC-012, IF-003..IF-011)."""
from __future__ import annotations

import time as _time
from datetime import datetime, timedelta

import pytest
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.zeal.const import DOMAIN
from custom_components.zeal.contract import (
    Charge,
    ControllerResult,
    IncompatibleContract,
    Intent,
    ModuleManifest,
    ModuleStatus,
    OperatingMode,
    PriorityClass,
    RegistrationRejected,
    SafetyRuleRef,
    SetTemperature,
    async_register_module,
)
from custom_components.zeal.contract.types import GatewayOutcome


class Scripted:
    """Controller returning a fixed result, or raising / sleeping."""

    def __init__(self, intents=(), raise_exc=None, sleep=0.0, status="ok"):
        self.intents = intents
        self.raise_exc = raise_exc
        self.sleep = sleep
        self.status = status
        self.calls = 0

    def evaluate(self, snapshot):
        self.calls += 1
        if self.sleep:
            _time.sleep(self.sleep)
        if self.raise_exc:
            raise self.raise_exc
        intents = self.intents(snapshot) if callable(self.intents) else self.intents
        return ControllerResult(intents=tuple(intents), status=ModuleStatus(self.status))


def manifest(mid, controller, **kw):
    return ModuleManifest(module_id=mid, name=mid.title(), version="0.0.1",
                          contract_versions=kw.pop("contract_versions", ("1.0",)),
                          controller_factory=lambda cfg: controller, **kw)


def charge(target, temp, prio=PriorityClass.OPTIMISATION, mid="a", minutes=10):
    return Intent(target, Charge(True, temp), prio, dt_util.now() + timedelta(minutes=minutes),
                  (f"{mid}.test",))


@pytest.fixture
async def core(hass):
    await hass.config.async_set_time_zone("Europe/London")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return hass.data[DOMAIN]["core"]


async def test_core_setup_registers_panel_and_reports_dev_build(hass, core, hass_ws_client):
    assert "zeal" in hass.data["frontend_panels"]
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "zeal/core/info"})
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"]["contract_version"] == "1.0"
    assert msg["result"]["physical_control"] is False
    assert "active" not in msg["result"]["allowed_modes"]


async def test_incompatible_module_rejected_with_repair_issue(hass, core):
    with pytest.raises(IncompatibleContract):
        await async_register_module(hass, manifest("future", Scripted(), contract_versions=("2.0",)))
    assert ir.async_get(hass).async_get_issue(DOMAIN, "future_incompatible_contract")
    assert "future" not in core.registry.modules


async def test_unknown_safety_rule_and_duplicates_rejected(hass, core):
    with pytest.raises(RegistrationRejected):
        await async_register_module(hass, manifest("x", Scripted(),
                                    safety_rules=(SafetyRuleRef("dhw.made_up"),)))
    await async_register_module(hass, manifest("a", Scripted()))
    with pytest.raises(RegistrationRejected):
        await async_register_module(hass, manifest("a", Scripted()))


async def test_simulation_charges_virtual_equipment(hass, core):
    handle = await async_register_module(hass, manifest("a", Scripted([charge("a.wh", 50)])))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    assert core.gateway.virtual["a.wh"].charging is True
    assert core.gateway.last_outcome["a.wh"] is GatewayOutcome.CONFIRMED


async def test_monitor_mode_records_would_have_and_writes_nothing(hass, core):
    handle = await async_register_module(hass, manifest("a", Scripted([charge("a.wh", 50)])))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_set_mode("a", OperatingMode.MONITOR)
    assert core.gateway.virtual["a.wh"].charging is False
    assert core.gateway.last_outcome["a.wh"] is GatewayOutcome.WOULD_HAVE


async def test_active_mode_is_refused(hass, core):
    await async_register_module(hass, manifest("a", Scripted()))
    with pytest.raises(ValueError):
        await core.async_set_mode("a", OperatingMode.ACTIVE)


async def test_physical_targets_are_refused(hass, core):
    await async_register_module(hass, manifest("a", Scripted([charge("water_heater.real", 50)])))
    await core.async_evaluate("test")
    assert core.gateway.last_outcome["water_heater.real"] is GatewayOutcome.REJECTED
    entry = [e for e in core.audit_entries() if e.get("target") == "water_heater.real"][-1]
    assert "core.gateway.no_physical_adapter" in entry["reason_codes"]


async def test_core_safety_rule_caps_temperature(hass, core):
    handle = await async_register_module(hass, manifest(
        "a", Scripted([charge("a.wh", 70)]),
        safety_rules=(SafetyRuleRef("dhw.max_storage_temperature", {"max_temperature": 52}),)))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    assert core.gateway.virtual["a.wh"].charge_until == 52


async def test_declared_but_unimplemented_rule_inhibits(hass, core):
    handle = await async_register_module(hass, manifest(
        "a", Scripted([charge("a.wh", 50)]), safety_rules=(SafetyRuleRef("flow.dewpoint"),)))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    assert core.gateway.virtual["a.wh"].charging is False


async def test_faulty_module_is_isolated_and_others_continue(hass, core):
    broken = Scripted(raise_exc=RuntimeError("boom"))
    await async_register_module(hass, manifest("bad", broken))
    handle = await async_register_module(hass, manifest("good", Scripted([charge("good.wh", 50, mid="good")])))
    handle.add_virtual_equipment("good.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    assert core.registry.modules["bad"].last_error == "core.module.error"
    assert core.gateway.virtual["good.wh"].charging is True


async def test_slow_module_times_out(hass, core):
    await async_register_module(hass, manifest("slow", Scripted(sleep=0.5)))
    await core.async_evaluate("test")
    assert core.registry.modules["slow"].last_error == "core.module.timeout"


async def test_invalid_output_ignored(hass, core):
    bad = Intent("a.wh", Charge(True, 50), PriorityClass.SAFETY,
                 dt_util.now() + timedelta(minutes=5), ("a.x",))
    handle = await async_register_module(hass, manifest("a", Scripted([bad])))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    assert core.registry.modules["a"].last_error == "core.module.invalid_output"
    assert core.gateway.virtual["a.wh"].charging is False


async def test_cannot_control_another_modules_equipment(hass, core):
    owner = await async_register_module(hass, manifest("owner", Scripted()))
    owner.add_virtual_equipment("owner.wh", "water_heater", temperature=40.0)
    await async_register_module(hass, manifest("intruder", Scripted([charge("owner.wh", 50, mid="intruder")])))
    await core.async_evaluate("test")
    assert core.gateway.virtual["owner.wh"].charging is False
    assert core.gateway.last_outcome["owner.wh"] is GatewayOutcome.REJECTED


async def test_higher_priority_intent_wins(hass, core):
    def both(snapshot):
        return [Intent("a.wh", SetTemperature(45), PriorityClass.OPTIMISATION,
                       dt_util.now() + timedelta(minutes=5), ("a.low",)),
                Intent("a.wh", SetTemperature(48), PriorityClass.COMFORT_FLOOR,
                       dt_util.now() + timedelta(minutes=5), ("a.high",))]
    handle = await async_register_module(hass, manifest("a", Scripted(both)))
    handle.add_virtual_equipment("a.wh", "water_heater")
    await core.async_evaluate("test")
    # Intents for one target are arbitrated by priority: comfort floor beats optimisation.
    assert core.gateway.virtual["a.wh"].target_temperature == 48


async def test_unregister_releases_equipment(hass, core):
    handle = await async_register_module(hass, manifest("a", Scripted([charge("a.wh", 50)])))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    eq = core.gateway.virtual["a.wh"]
    await handle.async_unregister("test")
    assert eq.charging is False
    assert "a" not in core.registry.modules
    assert any(e["event"] == "module.unregistered" for e in core.audit_entries())


async def test_module_ws_command_round_trip(hass, core, hass_ws_client):
    handle = await async_register_module(hass, manifest("a", Scripted()))

    async def secret(facade, msg):
        return {"module": facade.module_id}

    handle.register_ws_command("secret", {}, secret, admin=True)
    admin = await hass_ws_client(hass)
    await admin.send_json({"id": 1, "type": "zeal/a/secret"})
    assert (await admin.receive_json())["result"] == {"module": "a"}


async def test_modules_listing_hides_admin_views_from_standard_users(hass, core):
    from custom_components.zeal.contract import Permission, Placement, ViewDeclaration
    await async_register_module(hass, manifest("a", Scripted(), views=(
        ViewDeclaration("s", "Status", "mdi:a", "x-a", Placement.TAB, Permission.STANDARD),
        ViewDeclaration("c", "Setup", "mdi:b", "x-b", Placement.TAB, Permission.ADMIN))))
    assert len(core.describe_modules(is_admin=True)[0]["views"]) == 2
    assert len(core.describe_modules(is_admin=False)[0]["views"]) == 1


@pytest.mark.parametrize("expired", [True, False])
async def test_ineligible_manual_command_cannot_displace_owner(hass, core, expired):
    commands = [charge("a.wh", 48)]
    if expired:
        commands.append(charge("a.wh", 60, PriorityClass.MANUAL, minutes=-1))
    else:
        other = charge("a.wh", 60, PriorityClass.MANUAL, mid="b")
        await async_register_module(hass, manifest("b", Scripted([other])))
    handle = await async_register_module(hass, manifest("a", Scripted(commands)))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    assert core.gateway.virtual["a.wh"].charge_until == 48


async def test_timeout_blocks_reentry_until_worker_returns(hass, core, monkeypatch):
    from threading import Event

    gate = Event()
    monkeypatch.setattr("custom_components.zeal.runtime.CONTROLLER_TIMEOUT", 0.1)

    def blocked(snapshot):
        gate.wait(5)
        return [charge("a.wh", 50)]

    controller = Scripted(blocked)
    handle = await async_register_module(hass, manifest("a", controller))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    try:
        await core.async_evaluate("first")
        assert core.registry.modules["a"].last_error == "core.module.timeout"
        await core.async_evaluate("second")
        assert controller.calls == 1
    finally:
        pending = core._inflight.get("a")
        gate.set()
        if pending is not None:
            await pending
        await hass.async_block_till_done()
    assert not core.gateway.virtual["a.wh"].charging
    await core.async_evaluate("retry")
    assert controller.calls == 2
    assert core.gateway.virtual["a.wh"].charging


async def test_bad_expiry_isolated_from_healthy_module(hass, core):
    bad = Intent("bad.wh", Charge(True, 50), PriorityClass.MANUAL, None)
    await async_register_module(hass, manifest("bad", Scripted([bad])))
    good = Scripted([charge("good.wh", 50, mid="good")])
    handle = await async_register_module(hass, manifest("good", good))
    handle.add_virtual_equipment("good.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("test")
    assert core.registry.modules["bad"].last_error == "core.module.invalid_output"
    assert core.gateway.virtual["good.wh"].charging


async def test_implicit_charge_target_is_bounded(hass, core):
    rule = SafetyRuleRef("dhw.max_storage_temperature", {"max_temperature": 52})
    controller = Scripted([charge("a.wh", None)])
    handle = await async_register_module(hass, manifest("a", controller, safety_rules=(rule,)))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    equipment = core.gateway.virtual["a.wh"]
    equipment.target_temperature = 65
    await core.async_evaluate("test")
    assert equipment.charge_until == 52


@pytest.mark.parametrize("mode", [OperatingMode.MONITOR, OperatingMode.SHADOW])
async def test_observation_mode_releases_active_charge(hass, core, mode):
    handle = await async_register_module(hass, manifest("a", Scripted([charge("a.wh", 50)])))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    equipment = core.gateway.virtual["a.wh"]
    await core.async_evaluate("test")
    assert equipment.charging
    await core.async_set_mode("a", mode)
    assert not equipment.charging


async def restart_core(core):
    await core.async_shutdown()
    restarted = type(core)(core.hass, core.entry)
    await restarted.async_setup()
    return restarted


@pytest.mark.parametrize("mode", [OperatingMode.MONITOR, OperatingMode.SHADOW])
async def test_restart_restores_module_settings_and_mode(core, mode):
    spec = manifest("a", Scripted())
    await core.registry.async_register(spec)
    await core.facade("a").async_update_config({"target": 48})
    await core.async_set_mode("a", mode)
    restarted = await restart_core(core)
    await restarted.registry.async_register(spec)
    assert restarted.registry.modules["a"].mode == mode
    assert restarted.facade("a").config == {"target": 48}
    await restarted.async_shutdown()


async def test_restart_filters_overrides_and_never_replays_charge(core):
    now = dt_util.utcnow()
    valid = {"valid_until": (now + timedelta(hours=1)).isoformat(), "target": 48}
    handle = await core.registry.async_register(manifest("a", Scripted([charge("a.wh", 48)])))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await core.async_evaluate("before")
    assert core.gateway.virtual["a.wh"].charging
    await core.registry.modules["a"].runtime_store.async_save({
        "counter": 3,
        "overrides": {"office": valid, "old": {"valid_until": now.isoformat()},
                      "bad": {}, "naive": {"valid_until": "2099-01-01T00:00:00"}},
    })
    restarted = await restart_core(core)
    seen = []
    controller = Scripted(lambda snapshot: seen.append(snapshot.runtime) or [])
    handle = await restarted.registry.async_register(manifest("a", controller))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    await restarted.async_evaluate("after")
    assert not restarted.gateway.virtual["a.wh"].charging
    expected = {"counter": 3, "overrides": {"office": valid}}
    assert seen == [expected]
    assert await restarted.registry.modules["a"].runtime_store.async_load() == expected
    await restarted.async_shutdown()


@pytest.mark.parametrize("settings", [
    {"modes": []}, {"modes": {"a": "unknown"}}, {"modes": {"a": "active"}},
    {"tariff": {"windows": [{}], "standard_price": 1}},
])
async def test_restart_invalid_core_settings_monitor(core, settings):
    await core._config_store.async_save(settings)
    restarted = await restart_core(core)
    await restarted.registry.async_register(manifest("a", Scripted()))
    await restarted.async_evaluate("restart")
    assert restarted.registry.modules["a"].mode == OperatingMode.MONITOR
    await restarted.async_shutdown()


async def test_unreadable_store_falls_back_to_monitor(core, monkeypatch):
    async def failed_read(self):
        raise OSError("read failure")

    with monkeypatch.context() as patch:
        patch.setattr(type(core._config_store), "async_load", failed_read)
        restarted = await restart_core(core)
    await restarted.registry.async_register(manifest("a", Scripted()))
    assert restarted.registry.modules["a"].mode == OperatingMode.MONITOR
    await restarted.async_shutdown()


async def test_migration_saved_once_across_restarts(core):
    await core.registry.async_register(manifest("a", Scripted()))
    await core.facade("a").async_update_config({"old": 49})
    upgraded = await restart_core(core)
    await upgraded.registry.async_register(manifest(
        "a", Scripted(), config_schema_version=2,
        config_migrations={1: lambda data: {"target": data["old"]}},
    ))
    restarted = await restart_core(upgraded)
    await restarted.registry.async_register(manifest("a", Scripted(), config_schema_version=2))
    assert restarted.facade("a").config == {"target": 49}
    await restarted.async_shutdown()


async def test_bad_module_data_is_local(core):
    await core.registry.async_register(manifest("a", Scripted()))
    await core.registry.modules["a"].config_store.async_save({"values": []})
    restarted = await restart_core(core)
    for mid in ("a", "b"):
        await restarted.registry.async_register(manifest(mid, Scripted()))
    assert restarted.registry.modules["a"].mode == OperatingMode.MONITOR
    assert restarted.registry.modules["b"].mode == OperatingMode.SIMULATION
    await restarted.async_shutdown()


def test_offset_override_expires_at_exact_boundary():
    from custom_components.zeal.recovery import current_runtime

    data = {"overrides": {"room": {"valid_until": "2026-10-25T01:30:00+01:00"}}}
    cutoff = datetime.fromisoformat("2026-10-25T00:30:00+00:00")
    assert current_runtime(data, cutoff - timedelta(seconds=1)) == data
    assert current_runtime(data, cutoff) == {"overrides": {}}


async def test_controller_health_fault_recovery_and_repairs(hass, core):
    controller = Scripted()
    await async_register_module(hass, manifest("a", controller))
    issues = ir.async_get(hass)
    assert core.describe_modules(True)[0]["health"] == "pending"
    await core.async_evaluate("first")
    success = core.describe_modules(True)[0]
    assert success["available"] and success["last_evaluated"]
    controller.raise_exc = ValueError("unavailable")
    for _ in range(2):
        await core.async_evaluate("failure")
    fault = core.describe_modules(True)[0]
    assert fault["health"] == "fault" and not fault["available"]
    assert fault["last_evaluated"] == success["last_evaluated"]
    assert fault["status"] is None
    assert fault["diagnostics"]["consecutive_faults"] == 2
    assert issues.async_get_issue(DOMAIN, "a_controller_fault")
    controller.raise_exc = None
    await core.async_evaluate("retry")
    recovered = core.describe_modules(True)[0]
    assert recovered["health"] == "healthy"
    assert recovered["diagnostics"]["errors"] == 2
    assert recovered["diagnostics"]["consecutive_faults"] == 0
    assert not issues.async_get_issue(DOMAIN, "a_controller_fault")
    assert any(e["event"] == "module.recovered" for e in core.audit_entries())


async def test_timeout_count_and_removal_clear_repair(hass, core):
    handle = await async_register_module(hass, manifest("a", Scripted(sleep=0.3)))
    await core.async_evaluate("slow")
    counters = core.describe_modules(True)[0]["diagnostics"]
    assert counters["errors"] == 0 and counters["timeouts"] == 1
    assert ir.async_get(hass).async_get_issue(DOMAIN, "a_controller_fault")
    await handle.async_unregister("removed")
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "a_controller_fault")


async def test_equipment_diagnostics_admin_only_and_limit_explained(hass, core):
    rule = SafetyRuleRef("dhw.max_storage_temperature", {"max_temperature": 52})
    controller = Scripted([charge("a.wh", 65)])
    handle = await async_register_module(hass, manifest("a", controller, safety_rules=(rule,)))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    assert "diagnostics" not in core.describe_modules(False)[0]
    assert core.describe_modules(True)[0]["diagnostics"]["equipment"] == ["a.wh"]
    for target in (65, 64, 64):
        controller.intents = [charge("a.wh", target)]
        await core.async_evaluate("limit")
    outcomes = [e for e in core.audit_entries() if e["event"] == "intent.outcome"]
    assert len(outcomes) == 2
    assert "64" in outcomes[-1]["requested"] and "52" in outcomes[-1]["action"]
    assert "core.safety.max_temperature" in outcomes[-1]["reason_codes"]


async def test_read_only_decisions_keep_historical_mode(hass, core):
    handle = await async_register_module(hass, manifest("a", Scripted([charge("a.wh", 50)])))
    handle.add_virtual_equipment("a.wh", "water_heater", temperature=40.0)
    for mode in (OperatingMode.MONITOR, OperatingMode.SHADOW):
        await core.async_set_mode("a", mode)
    outcomes = [e for e in core.audit_entries() if e["event"] == "intent.outcome"]
    assert [e["mode"] for e in outcomes] == ["monitor", "shadow"]


async def test_disabled_module_remains_inactive_on_restart(core):
    controller = Scripted()
    spec = manifest("a", controller, temperature_targets={"room": (5, 25)})
    await core.registry.async_register(spec)
    await core.async_set_enabled("a", False)
    restarted = await restart_core(core)
    await restarted.registry.async_register(spec)
    await restarted.async_evaluate("restart")
    assert not restarted.enabled("a")
    assert controller.calls == 0
    assert not restarted.schedule_targets()
    await restarted.async_set_enabled("a", True)
    assert controller.calls == 1
    await restarted.async_shutdown()


async def test_failed_module_save_preserves_state(core, monkeypatch):
    await core.registry.async_register(manifest("a", Scripted()))

    async def fail(*args):
        raise OSError("test")

    with monkeypatch.context() as patch:
        patch.setattr(type(core._config_store), "async_save", fail)
        with pytest.raises(OSError):
            await core.async_set_enabled("a", False)
    assert core.enabled("a")


async def test_weekly_target_isolation(core):
    for mid in ("a", "b"):
        await core.registry.async_register(manifest(mid, Scripted(), temperature_targets={"room": (5, 25)}))
    core.config["schedule"] = {"profiles": {
        "a.room": {"enabled": True, "days": None},
        "b.room": {"enabled": True, "days": [[{"at":"06:00","value":19}]] + [[] for _ in range(6)]},
    }}
    assert "error" in core.weekly_state(0)["a.room"]
    state = core.build_snapshot(core.registry.modules["b"], dt_util.now(), "test")
    assert list(state.config["core_weekly"]) == ["b.room"]
    assert state.config["core_weekly"]["b.room"]["value"] == 19
