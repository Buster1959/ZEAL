"""Core WebSocket API: zeal/core/* (ZEAL-020 IF-009)."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import CORE_VERSION, DOMAIN, SIGNAL_STATUS
from .contract.reasons import CORE_REASONS
from .contract.types import OperatingMode
from .contract.version import CONTRACT_VERSION
from .runtime import ALLOWED_MODES


def _core(hass: HomeAssistant):
    data = hass.data.get(DOMAIN) or {}
    return data.get("core")


@callback
def async_register(hass: HomeAssistant) -> None:
    for handler in (ws_info, ws_modules, ws_subscribe, ws_set_mode, ws_enabled, ws_tariff, ws_audit, ws_evaluate, ws_schedule):
        websocket_api.async_register_command(hass, handler)


def _require_core(connection, msg, hass):
    core = _core(hass)
    if core is None:
        connection.send_error(msg["id"], "not_ready", "ZEAL Core is not configured")
    return core


@websocket_api.websocket_command({vol.Required("type"): "zeal/core/info"})
@callback
def ws_info(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    connection.send_result(msg["id"], {
        "core_version": CORE_VERSION,
        "contract_version": CONTRACT_VERSION,
        "is_admin": connection.user.is_admin,
        "allowed_modes": [m.value for m in ALLOWED_MODES],
        "physical_control": False,
        "tariff": core.config.get("tariff"),
        "core_reasons": CORE_REASONS,
    })


@websocket_api.websocket_command({vol.Required("type"): "zeal/core/modules"})
@callback
def ws_modules(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    connection.send_result(msg["id"], core.describe_modules(connection.user.is_admin))


@websocket_api.websocket_command({vol.Required("type"): "zeal/core/subscribe_modules"})
@callback
def ws_subscribe(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    is_admin = connection.user.is_admin

    @callback
    def _send() -> None:
        connection.send_message(websocket_api.event_message(
            msg["id"], {"modules": core.describe_modules(is_admin)}))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_STATUS, _send)
    connection.send_result(msg["id"])
    _send()


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): "zeal/core/set_mode",
    vol.Required("module_id"): str,
    vol.Required("mode"): vol.In([m.value for m in OperatingMode]),
})
@websocket_api.async_response
async def ws_set_mode(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    if msg["module_id"] not in core.registry.modules:
        connection.send_error(msg["id"], "not_found", "Module not loaded")
        return
    try:
        await core.async_set_mode(msg["module_id"], OperatingMode(msg["mode"]))
    except ValueError as err:
        connection.send_error(msg["id"], "not_allowed", str(err))
        return
    connection.send_result(msg["id"], {"mode": msg["mode"]})


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): "zeal/core/audit",
    vol.Optional("limit", default=100): vol.All(int, vol.Range(min=1, max=500)),
})
@callback
def ws_audit(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    connection.send_result(msg["id"], core.audit_entries(msg["limit"]))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "zeal/core/evaluate"})
@websocket_api.async_response
async def ws_evaluate(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    await core.async_evaluate("manual")
    connection.send_result(msg["id"])


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required('type'): 'zeal/core/schedule', vol.Optional('change'): dict})
@websocket_api.async_response
async def ws_schedule(hass, connection, msg):
    from .schedule import current, update
    from homeassistant.util import dt as dt_util
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    async with core.config_lock:
        plan = core.config.get('schedule', {})
        now = dt_util.utcnow().timestamp()
        zone = hass.config.time_zone
        if 'change' in msg:
            try:
                plan = update(plan, msg['change'], now, zone, core.schedule_targets())
                await core._config_store.async_save({**core.config, 'schedule': plan})
            except ValueError as exc:
                connection.send_error(msg['id'], 'invalid_schedule', str(exc))
                return
            except Exception:
                connection.send_error(msg['id'], 'save_failed', 'Could not write the Core schedule to storage.')
                return
            core.config['schedule'] = plan
            await core.async_evaluate('schedule')
        connection.send_result(msg['id'], {**plan, "targets": core.schedule_targets(),
            "weekly_state": core.weekly_state(now), 'zone':zone, 'now':now, 'active':current(plan,now),
            'holidays':[r for r in plan.get('holidays',[]) if r['end']>now]})

@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): "zeal/core/set_enabled",
    vol.Required("module_id"): str,
    vol.Required("enabled"): bool,
})
@websocket_api.async_response
async def ws_enabled(hass, connection, msg):
    core = _require_core(connection, msg, hass)
    if core is None:
        return
    try:
        await core.async_set_enabled(msg["module_id"], msg["enabled"])
    except ValueError as exc:
        connection.send_error(msg["id"], "invalid_module", str(exc))
        return
    except Exception:
        connection.send_error(msg["id"], "module_error", "Could not finish changing module state. Reload to check the saved state.")
        return
    connection.send_result(msg["id"], {"enabled": core.enabled(msg["module_id"])})


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): "zeal/core/set_tariff",
    vol.Required("revision"): int,
    vol.Required("tariff"): dict,
})
@websocket_api.async_response
async def ws_tariff(hass, connection, msg):
    from .recovery import fixed_tariff

    core = _require_core(connection, msg, hass)
    if core is None:
        return
    async with core.config_lock:
        current = core.config["tariff"]
        if msg["revision"] != current.get("revision", 0):
            connection.send_error(msg["id"], "stale", "Rates changed elsewhere. Reload before saving.")
            return
        try:
            tariff = fixed_tariff(msg["tariff"])
        except ValueError as exc:
            connection.send_error(msg["id"], "invalid_tariff", str(exc))
            return
        tariff["revision"] = msg["revision"] + 1
        try:
            await core._config_store.async_save(dict(core.config, tariff=tariff))
        except Exception:
            connection.send_error(msg["id"], "storage", "Could not save tariff to storage.")
            return
        core.config["tariff"] = tariff
        core.audit("core", "tariff.updated", {"revision": tariff["revision"]})
    await core.async_evaluate("tariff")
    connection.send_result(msg["id"], tariff)
