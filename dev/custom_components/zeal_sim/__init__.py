"""ZEAL Simulation — test-only reference module (ZEAL-020 IF-012).

Installs on a development Home Assistant alongside ZEAL Core. Controls only a
Core-owned virtual water heater; never physical equipment.
"""
from __future__ import annotations

import logging
from datetime import timedelta
from time import time
from pathlib import Path

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from custom_components.zeal.contract import (
    CoreUnavailable,
    ModuleManifest,
    Permission,
    Placement,
    SafetyRuleRef,
    ViewDeclaration,
    ZealContractError,
    async_register_module,
)

from .controller import (
    DEFAULTS, EQUIPMENT_ID, SIM_CHARGE_KW, SIM_KWH_PER_C, SIM_LOSS_C_PER_H, SimHotWaterController,
)

_LOGGER = logging.getLogger(__name__)
DOMAIN = "zeal_sim"
MODULE_ID = "sim"
VERSION = "0.1.9"

REASONS = {
    "sim.holiday": "Holiday active. Routine hot water paused.",
    "sim.bath_boost": "Heating the simulated cylinder to the bath target.",
    "sim.bath_boost.ended": "The one-off bath boost ended.",
    "sim.boost": "Guest boost enabled for the simulated cylinder.",
    "sim.hygiene.disabled": "Simulation disabled. Ordinary limit 52 °C.",
    "sim.hygiene.scheduled": "Awaiting the scheduled window. Ordinary limit 52 °C.",
    "sim.hygiene.active": "Virtual cylinder only. High-temperature window active.",
    "sim.charge.normal": "Returning to the ordinary storage limit.",
    "sim.charge.below_floor": "Heating: below the daytime minimum.",
    "sim.charge.off_peak": "Heating: cheap off-peak period.",
    "sim.charge.bath_topup": "Heating: top-up so the bath is ready.",
    "sim.charge.stop_protected": "Stopped: protected period (bath and evening heating).",
    "sim.idle.protected": "Top-up paused during the protected period.",
    "sim.idle.waiting": "Waiting for the bath top-up window to open.",
    "sim.idle.closed": "Outside the bath top-up window.",
    "sim.idle.satisfied": "Not heating: hot water is sufficient.",
    "sim.readiness.projected": "Projected from current temperature and typical daytime use.",
    "sim.equipment.unavailable": "The water heater is unavailable.",
    "sim.weekly": "Weekly storage target applied within normal limits.",
    "sim.plan.daily": "Daily plan: off-peak heating, protected evening period.",
}


def build_manifest() -> ModuleManifest:
    return ModuleManifest(
        module_id=MODULE_ID,
        temperature_targets={"water_heater": (35, 52)},
        name="DHW",
        target_labels={"water_heater": "Domestic hot water cylinder"},
        cylinder_boost=True,
        version=VERSION,
        contract_versions=("1.0",),
        controller_factory=SimHotWaterController,
        safety_rules=(SafetyRuleRef("dhw.max_storage_temperature", {"max_temperature": 65}),),
        views=(
            ViewDeclaration("card", "Hot water", "mdi:water-boiler", "zeal-sim-card",
                            Placement.OVERVIEW_CARD, Permission.STANDARD, 10),
            ViewDeclaration("status", "Overview", "mdi:water-thermometer", "zeal-sim-status",
                            Placement.TAB, Permission.STANDARD, 10),
            ViewDeclaration("learning", "Learning", "mdi:chart-line", "zeal-sim-learning",
                            Placement.TAB, Permission.STANDARD, 40),
            ViewDeclaration("diagnostics", "Diagnostics", "mdi:stethoscope", "zeal-sim-diagnostics",
                            Placement.TAB, Permission.STANDARD, 50),
            ViewDeclaration("setup", "Setup", "mdi:cog", "zeal-sim-setup",
                            Placement.TAB, Permission.ADMIN, 90),
        ),
        reason_codes=REASONS,
        reconcile_interval=timedelta(minutes=1),
        icon="mdi:water-boiler",
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    try:
        handle = await async_register_module(hass, build_manifest())
    except CoreUnavailable as err:
        raise ConfigEntryNotReady(str(err)) from err
    except ZealContractError as err:
        _LOGGER.error("ZEAL Simulation not started: %s", err)
        return False
    handle.add_virtual_equipment(
        EQUIPMENT_ID, "water_heater", temperature=45.0, target_temperature=45.0,
        charge_kw=SIM_CHARGE_KW, kwh_per_c=SIM_KWH_PER_C, loss_c_per_h=SIM_LOSS_C_PER_H,
    )
    await handle.async_register_static_path(Path(__file__).parent / "frontend")
    _register_ws(handle)
    entry.runtime_data = handle
    await handle.async_request_evaluation("startup")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    handle = getattr(entry, "runtime_data", None)
    if handle is not None:
        await handle.async_unregister("module_unloaded")
    return True


def _register_ws(handle) -> None:
    async def get_config(core, msg):
        return {**DEFAULTS, **core.config}

    async def set_config(core, msg):
        values = {k: v for k, v in msg["values"].items() if k in DEFAULTS}
        try:
            SimHotWaterController({**DEFAULTS, **core.config, **values})
        except (ValueError, TypeError) as err:
            raise vol.Invalid(str(err)) from err
        return await core.async_update_config(values)

    async def simulate_bath(core, msg):
        core.simulate_draw(EQUIPMENT_ID, float(msg.get("drop", 10.0)))
        await core.async_request_evaluation()
        return {"ok": True}

    async def reset_simulation(core, msg):
        await core.async_reset_simulation(EQUIPMENT_ID)
        return {"ok": True}

    async def set_bath_boost(core, msg):
        now = time()
        await core.async_update_runtime({"bath_boost_until": now + 3600 if msg["active"] else now})
        return {"ok": True}

    handle.register_ws_command("set_bath_boost", {vol.Required("active"): bool}, set_bath_boost, admin=True)
    handle.register_ws_command("reset_simulation", {}, reset_simulation)
    handle.register_ws_command("get_config", {}, get_config)
    handle.register_ws_command("set_config", {vol.Required("values"): dict}, set_config, admin=True)
    handle.register_ws_command(
        "simulate_bath", {vol.Optional("drop"): vol.All(vol.Coerce(float), vol.Range(min=0, max=30))},
        simulate_bath)
