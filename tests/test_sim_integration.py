"""End-to-end: ZEAL Core + zeal_sim installed as separate integrations."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.zeal.const import DOMAIN

LONDON = ZoneInfo("Europe/London")


async def _client(hass, hass_ws_client, user):
    """WebSocket client with a token minted after the clock was frozen."""
    refresh = await hass.auth.async_create_refresh_token(user, "https://example.com/")
    return await hass_ws_client(hass, access_token=hass.auth.async_create_access_token(refresh))


async def _setup(hass, *, with_core=True):
    await hass.config.async_set_time_zone("Europe/London")
    if with_core:
        core_entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN)
        core_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(core_entry.entry_id)
    sim_entry = MockConfigEntry(domain="zeal_sim", unique_id="zeal_sim")
    sim_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(sim_entry.entry_id)
    await hass.async_block_till_done()
    return sim_entry


async def test_sim_registers_and_charges_off_peak(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 1, 0, tzinfo=LONDON))
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    assert "sim" in core.registry.modules
    wh = core.gateway.virtual["sim.water_heater"]
    assert wh.charging and wh.charge_until == 52

    client = await _client(hass, hass_ws_client, hass_admin_user)
    await client.send_json({"id": 1, "type": "zeal/core/modules"})
    (module,) = (await client.receive_json())["result"]
    assert module["module_id"] == "sim"
    assert {v["placement"] for v in module["views"]} == {"overview_card", "tab"}
    assert module["views"][0]["module_url"] == "/zeal_static/sim/sim.js"
    assert module["status"]["summary"].startswith("Hot water")


async def test_simulated_charge_progresses_and_stops_at_cap(hass, freezer):
    freezer.move_to(datetime(2026, 12, 1, 1, 0, tzinfo=LONDON))
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    freezer.move_to(datetime(2026, 12, 1, 3, 0, tzinfo=LONDON))
    await core.async_evaluate("test")
    wh = core.gateway.virtual["sim.water_heater"]
    assert wh.temperature == pytest.approx(52, abs=0.2)
    assert not wh.charging


async def test_monitor_mode_via_websocket_stops_writes(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 1, 0, tzinfo=LONDON))
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    core.gateway.virtual["sim.water_heater"].charging = False
    client = await _client(hass, hass_ws_client, hass_admin_user)
    await client.send_json({"id": 1, "type": "zeal/core/set_mode", "module_id": "sim", "mode": "monitor"})
    assert (await client.receive_json())["success"]
    assert core.gateway.virtual["sim.water_heater"].charging is False
    await client.send_json({"id": 2, "type": "zeal/core/set_mode", "module_id": "sim", "mode": "active"})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "not_allowed"


async def test_module_config_and_simulated_bath(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 14, 0, tzinfo=LONDON))
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    client = await _client(hass, hass_ws_client, hass_admin_user)
    await client.send_json({"id": 1, "type": "zeal/sim/set_config", "values": {"comfort_floor": 60}})
    msg = await client.receive_json()
    assert not msg["success"]  # floor above storage target rejected
    await client.send_json({"id": 2, "type": "zeal/sim/set_config", "values": {"bath_time": "18:00"}})
    assert (await client.receive_json())["result"]["bath_time"] == "18:00"
    before = core.gateway.virtual["sim.water_heater"].temperature
    await client.send_json({"id": 3, "type": "zeal/sim/simulate_bath", "drop": 10})
    assert (await client.receive_json())["success"]
    assert core.gateway.virtual["sim.water_heater"].temperature < before - 9


async def test_module_without_core_stays_inactive(hass):
    entry = await _setup(hass, with_core=False)
    assert entry.state.name in ("SETUP_RETRY", "SETUP_ERROR", "NOT_LOADED")


async def test_unloading_module_releases_and_removes(hass, freezer):
    freezer.move_to(datetime(2026, 12, 1, 1, 0, tzinfo=LONDON))
    entry = await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "sim" not in core.registry.modules
    assert "sim.water_heater" not in core.gateway.virtual


async def test_legionella_settings_preview_only(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 14, 0, tzinfo=LONDON))
    await _setup(hass)
    client = await _client(hass, hass_ws_client, hass_admin_user)
    core = hass.data[DOMAIN]["core"]
    key = "legionella_interval_days"
    temp = "legionella_target"
    await client.send_json({"id": 1, "type": "zeal/sim/get_config"})
    defaults = (await client.receive_json())["result"]
    assert defaults["legionella_schedule"] == "first_sunday"
    assert (defaults[key], defaults[temp]) == (7, 60)
    for i, bad in enumerate(({key: 0}, {key: 29}, {key: True}, {key: 2.5},
                             {temp: 59}, {temp: 66}, {temp: None}, {temp: 60.5}), 2):
        await client.send_json({"id": i, "type": "zeal/sim/set_config", "values": bad})
        assert not (await client.receive_json())["success"]
    for i, pair in enumerate(((1, 60), (28, 65), (5, 63)), 10):
        values = {key: pair[0], temp: pair[1], "legionella_schedule": "interval"}
        await client.send_json({"id": i, "type": "zeal/sim/set_config", "values": values})
        assert (await client.receive_json())["success"]
        module = core.registry.modules["sim"]
        stored = (await module.config_store.async_load())["values"]
        assert (stored[key], stored[temp]) == pair
        item = next(x for x in module.status.items if x.item_id == "legionella")
        assert "Disabled" in item.label and str(pair[1]) in item.detail
        heater = core.gateway.virtual["sim.water_heater"]
        assert heater.target_temperature <= 52
        assert heater.charge_until is None or heater.charge_until <= 52


async def test_opt_in_virtual_cycle(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 6, 1, 0, tzinfo=LONDON))
    await _setup(hass)
    client = await _client(hass, hass_ws_client, hass_admin_user)
    core = hass.data[DOMAIN]["core"]
    heater = core.gateway.virtual["sim.water_heater"]
    for i, enabled in enumerate((True, False), 1):
        await client.send_json({"id": i, "type": "zeal/sim/set_config",
                                "values": {"legionella_enabled": enabled}})
        assert (await client.receive_json())["success"]
        assert heater.charge_until == (60 if enabled else 52)


async def test_shared_holiday_and_guest_boost(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 10, 2, tzinfo=LONDON))
    await _setup(hass)
    client = await _client(hass, hass_ws_client, hass_admin_user)
    core = hass.data[DOMAIN]['core']
    heater = core.gateway.virtual['sim.water_heater']
    async def change(i, **kwargs):
        await client.send_json(dict(id=i,type='zeal/core/schedule',change=kwargs))
        return await client.receive_json()
    assert (await change(1,action='boost'))['success']
    assert heater.charging and heater.charge_until == 52
    assert (await change(2,action='cancel_boost',revision=1))['success']
    assert not heater.charging
    assert (await change(3,action='boost',revision=2))['success']
    result = await change(4,action='save',now=True,end='2026-12-02T16:05',floor=12,revision=3)
    assert result['success'], result
    assert not heater.charging
    assert result['result']['active']['floor'] == 12
    assert not (await change(5,action='boost',revision=4))['success']
    assert (await change(6,action='remove',revision=4,key=result['result']['active']['key']))['success']
    assert not heater.charging


async def test_weekly_schedule_websocket(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 10, 2, tzinfo=LONDON))
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    client = await _client(hass, hass_ws_client, hass_admin_user)
    target = "sim.water_heater"

    async def change(seq, action, **fields):
        await client.send_json(dict(id=seq, type="zeal/core/schedule",
            change=dict(action=action, target=target, **fields)))
        return await client.receive_json()

    days = [[] for _ in range(7)]
    days[1] = [dict(at="06:00", value=48)]
    days[6] = [dict(at="07:00", value=50)]
    saved = await change(1, "weekly", profile=dict(enabled=True, days=days))
    assert saved["success"], saved
    assert saved["result"]["weekly_state"][target]["value"] == 48
    assert core.gateway.virtual[target].charge_until == 48
    assert not (await change(2, "temporary", kind="home", revision=0))["success"]
    home = await change(3, "temporary", kind="home", revision=1)
    assert home["result"]["weekly_state"][target]["value"] == 50
    assert core.gateway.virtual[target].charge_until == 50
    stored = (await core._config_store.async_load())["schedule"]
    assert stored["selections"][target]["home"]["source"] == "sunday"
    assert stored["profiles"][target]["days"] == days
    cancel = await change(4, "temporary", kind="home", revision=2, cancel=True)
    assert cancel["success"]
    assert core.gateway.virtual[target].charge_until == 48


async def test_module_toggle_retains_settings_and_blocks_simulation(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 1, 0, tzinfo=LONDON))
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    client = await _client(hass, hass_ws_client, hass_admin_user)
    heater = core.gateway.virtual["sim.water_heater"]
    assert heater.charging
    async def toggle(seq, enabled):
        await client.send_json(dict(id=seq, type="zeal/core/set_enabled", module_id="sim", enabled=enabled))
        assert (await client.receive_json())["success"]
    await toggle(1, False)
    assert not heater.charging
    assert core.describe_modules(False) == []
    assert core.describe_modules(True)[0]["health"] == "disabled"
    assert not core.schedule_targets()
    assert (await core._config_store.async_load())["disabled_modules"] == ["sim"]
    await core.async_evaluate("timer")
    assert not heater.charging
    await client.send_json(dict(id=2, type="zeal/sim/simulate_bath", drop=10))
    assert not (await client.receive_json())["success"]
    await toggle(3, True)
    assert heater.charging
    assert core.describe_modules(False)[0]["enabled"]


async def test_fixed_tariff_overnight_and_revision(hass, freezer, hass_ws_client, hass_admin_user):
    freezer.move_to(datetime(2026, 12, 1, 1, 0, tzinfo=LONDON))
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    client = await _client(hass, hass_ws_client, hass_admin_user)
    async def save(seq, revision, windows):
        await client.send_json(dict(id=seq, type="zeal/core/set_tariff", revision=revision,
                                    tariff=dict(standard_price=.3611, windows=windows)))
        return await client.receive_json()
    cheap = dict(start="23:00", end="06:00", price=.085)
    assert not (await save(1, 0, [cheap, dict(cheap, start="05:00")]))["success"]
    assert not (await save(2, 0, [dict(cheap, start="23:02")]))["success"]
    assert not (await save(3, 0, [dict(cheap, price=.4)]))["success"]
    assert (await save(4, 0, [cheap]))["success"]
    assert not (await save(5, 0, []))["success"]
    at = lambda hour: core.tariff_state(datetime(2026, 12, 1, hour, tzinfo=LONDON))
    assert at(1).current_price == .085
    assert at(6).current_price == .3611
    assert at(23).current_price == .085
    assert not at(1).estimate
    assert (await save(6, 1, []))["success"]
    assert at(1).current_price == .3611


async def test_non_admin_cannot_change_site_policy(hass, hass_ws_client, hass_read_only_user):
    await _setup(hass)
    client = await _client(hass, hass_ws_client, hass_read_only_user)
    for i, command in enumerate([
        dict(type="zeal/core/set_enabled", module_id="sim", enabled=False),
        dict(type="zeal/core/schedule", change=dict(action="boost")),
        dict(type="zeal/core/set_tariff", revision=0, tariff=dict(standard_price=.4, windows=[])),
    ], start=1):
        await client.send_json(dict(id=i, **command))
        result = await client.receive_json()
        assert not result["success"]
        assert result["error"]["code"] == "unauthorized"


async def test_module_navigation_scopes_schedule_and_admin_actions(hass):
    await _setup(hass)
    core = hass.data[DOMAIN]["core"]
    admin, = core.describe_modules(True)
    assert admin["name"] == "DHW"
    assert admin["schedule_labels"] == {"sim.water_heater": "Domestic hot water cylinder"}
    assert admin["cylinder_boost"]
    assert [v["title"] for v in admin["views"] if v["placement"] == "tab"] == [
        "Overview", "Learning", "Diagnostics", "Setup"]
    standard, = core.describe_modules(False)
    assert not standard["schedule_labels"] and not standard["cylinder_boost"]
    assert all(v["title"] != "Setup" for v in standard["views"])
    await core.async_set_enabled("sim", False)
    disabled, = core.describe_modules(True)
    assert not disabled["schedule_labels"] and not disabled["cylinder_boost"]
