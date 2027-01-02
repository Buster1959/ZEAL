"""Pure controller tests for the reference module using the contract test kit."""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.zeal.contract import Charge, PlanKind, PriorityClass, StatusState
from custom_components.zeal.contract.testing import SnapshotBuilder, assert_valid_result
from custom_components.zeal_sim.controller import EQUIPMENT_ID, SimHotWaterController

LONDON = ZoneInfo("Europe/London")


def at(h: int, m: int = 0) -> datetime:
    return datetime(2026, 12, 1, h, m, tzinfo=LONDON)


def off_peak(now: datetime) -> SnapshotBuilder:
    start = now.replace(hour=0, minute=0)
    return SnapshotBuilder(now).tariff(0.065, (start, start + timedelta(hours=6), 0.065))


def day(now: datetime) -> SnapshotBuilder:
    tomorrow = now.replace(hour=0, minute=0) + timedelta(days=1)
    return SnapshotBuilder(now).tariff(0.34322, (tomorrow, tomorrow + timedelta(hours=6), 0.065))


@pytest.fixture
def controller():
    return SimHotWaterController({})


def test_charges_to_storage_target_off_peak(controller):
    snap = off_peak(at(1)).equipment(EQUIPMENT_ID, temperature=44.0).build()
    result = controller.evaluate(snap)
    assert_valid_result(result, "sim")
    (intent,) = result.intents
    assert intent.action == Charge(True, 52.0)
    assert intent.priority_class is PriorityClass.OPTIMISATION
    assert intent.reason_codes == ("sim.charge.off_peak",)


def test_respects_core_safety_limit(controller):
    snap = (off_peak(at(1)).equipment(EQUIPMENT_ID, temperature=40.0)
            .safety_limit(EQUIPMENT_ID, max_temperature=48.0).build())
    (intent,) = controller.evaluate(snap).intents
    assert intent.action == Charge(True, 48.0)


def test_no_daytime_charge_when_bath_projected_ready(controller):
    # 15:00 at 50 °C: 2.5 h of typical use left -> ~48 °C at bath time.
    snap = day(at(15)).equipment(EQUIPMENT_ID, temperature=50.0).build()
    result = controller.evaluate(snap)
    assert result.intents == ()
    bath = next(i for i in result.status.items if i.item_id == "bath")
    assert bath.state is StatusState.OK


def test_morning_at_risk_is_reported_but_waits_for_topup_window(controller):
    # 10:00 at 51 °C: typical daytime use projects ~45 °C at 17:30 (evidence:
    # ~7 °C/day). Reported at risk, but no day-rate charge before 12:00.
    result = controller.evaluate(day(at(10)).equipment(EQUIPMENT_ID, temperature=51.0).build())
    assert result.intents == ()
    bath = next(i for i in result.status.items if i.item_id == "bath")
    assert bath.state is StatusState.AT_RISK


def test_afternoon_topup_when_bath_at_risk(controller):
    snap = day(at(13)).equipment(EQUIPMENT_ID, temperature=45.0).build()
    result = controller.evaluate(snap)
    (intent,) = result.intents
    assert intent.reason_codes == ("sim.charge.bath_topup",)
    assert intent.priority_class is PriorityClass.COMFORT


def test_no_optimisation_charge_in_protected_period(controller):
    snap = day(at(17)).equipment(EQUIPMENT_ID, temperature=44.0, charging=True).build()
    (intent,) = controller.evaluate(snap).intents
    assert intent.action == Charge(False)
    assert intent.reason_codes == ("sim.charge.stop_protected",)


def test_floor_charge_overrides_protected_period(controller):
    snap = day(at(17)).equipment(EQUIPMENT_ID, temperature=36.0).build()
    (intent,) = controller.evaluate(snap).intents
    assert intent.priority_class is PriorityClass.COMFORT_FLOOR
    assert intent.reason_codes == ("sim.charge.below_floor",)


def test_publishes_protected_and_preferred_plan(controller):
    result = controller.evaluate(day(at(10)).equipment(EQUIPMENT_ID, temperature=50.0).build())
    (plan,) = result.plans
    kinds = [w.kind for w in plan.windows]
    assert PlanKind.PROTECTED in kinds and PlanKind.PREFERRED in kinds


def test_unavailable_equipment_reports_unknown_without_intents(controller):
    snap = day(at(10)).equipment(EQUIPMENT_ID, available=False, temperature=50.0).build()
    result = controller.evaluate(snap)
    assert result.intents == ()
    assert result.status.items[0].state is StatusState.UNKNOWN


def test_rejects_invalid_configuration():
    with pytest.raises(ValueError):
        SimHotWaterController({"comfort_floor": 55, "storage_target": 52})


@pytest.mark.parametrize("mean, fallback", [(0, 20), (15, 0), (10, 20), ("unknown", 5), (None, None)])
def test_ashp_reference_matches_owner_yaml(mean, fallback):
    from pathlib import Path
    import yaml
    from jinja2 import Environment
    from custom_components.zeal_sim.controller import baseline_target

    source = Path(__file__).parents[1] / "docs/ASHP_HOT_WATER_BASELINE.yaml"
    variables = yaml.safe_load(source.read_text())["variables"]
    env = Environment()
    templates = {k: env.from_string(v) for k, v in variables.items() if isinstance(v, str)}
    for day in (1, 6, 13):  # December 2026: Tuesday, first Sunday, second Sunday
        for hour, minute in ((0, 29), (0, 30), (3, 59), (4, 0), (6, 0), (6, 1),
                             (16, 0), (16, 1), (19, 0), (19, 1), (23, 59)):
            local = datetime(2026, 12, day, hour, minute, tzinfo=LONDON)
            ctx = dict(variables, now=lambda: local,
                       states=lambda name: mean if name.endswith("7d_mean") else fallback)
            for name, template in templates.items():
                value = template.render(ctx).strip()
                ctx[name] = value == "True" if name == "legionella_night" else value
            assert baseline_target(local, mean, fallback) == int(float(ctx["target"]))


def test_bath_shortfall_reasons(controller):
    for hour, temp, reason in [(10, 51, "waiting"), (16, 45, "protected"), (15, 50, "satisfied")]:
        result = controller.evaluate(day(at(hour)).equipment(EQUIPMENT_ID, temperature=temp).build())
        items = {i.item_id: i for i in result.status.items}
        assert not result.intents
        assert items["charge"].reason_codes == ("sim.idle." + reason,)
        assert ("Shortfall" in items["bath"].detail) == (reason != "satisfied")
        assert items["charge"].state == items["bath"].state


def test_cycle_expires_and_respects_limits():
    config = dict(legionella_enabled=True, legionella_target=63, storage_target=62)
    def action(day_number, hour, minute, limit=65, **override):
        c = SimHotWaterController({**config, **override})
        clock = at(hour, minute).replace(day=day_number)
        snap = (off_peak(clock).equipment(EQUIPMENT_ID, temperature=48, charging=True)
                .safety_limit(EQUIPMENT_ID, max_temperature=limit).build())
        return c.evaluate(snap).intents[0].action
    for d,h,m in [(6,0,29),(6,6,1),(7,1,0),(13,1,0)]:
        assert action(d,h,m) == Charge(True,52)
    for h,m in [(0,30),(4,0),(6,0)]:
        assert action(6,h,m) == Charge(True,63)
    assert action(6,1,0,legionella_enabled=False) == Charge(True,52)
    assert action(6,1,0,50) == Charge(True,50)
    config.update(legionella_schedule='interval',legionella_start='2026-12-08',legionella_interval_days=3)
    for d in (5,7,9,10):
        assert action(d,1,0) == Charge(True,52)
    for d in (8,11):
        assert action(d,1,0) == Charge(True,63)
    with pytest.raises(ValueError):
        action(8,1,0,legionella_start='')
    with pytest.raises(ValueError):
        action(8,1,0,legionella_enabled='false')


def test_boost_estimate_uses_current_virtual_temperature_and_site_clock(controller):
    result = controller.evaluate(day(at(17)).equipment(EQUIPMENT_ID, temperature=35).build())
    boost = next(i for i in result.status.items if i.item_id == "boost_readiness")
    assert "30 min (around 17:30)" in boost.detail
    assert "if boosted now" in boost.detail


def test_boost_estimate_withholds_unreachable_target(controller):
    snapshot = day(at(17)).equipment(EQUIPMENT_ID, temperature=35)
    result = controller.evaluate(snapshot.safety_limit(EQUIPMENT_ID, max_temperature=44).build())
    boost = next(i for i in result.status.items if i.item_id == "boost_readiness")
    assert boost.state is StatusState.AT_RISK
    assert "44 °C boost limit is below" in boost.detail


def test_bath_boost_stops_at_target_without_rearming(controller):
    now = at(17)
    runtime = {"bath_boost_until": now.timestamp() + 3600}

    def evaluate(temperature, charging, state):
        return controller.evaluate(day(now).equipment(
            EQUIPMENT_ID, temperature=temperature, charging=charging
        ).runtime(**state).build())

    assert evaluate(45, False, runtime).intents[0].action == Charge(True, 46)
    result = evaluate(46, True, runtime)
    assert result.intents[0].action == Charge(False)
    assert result.runtime_update == {}
    assert not evaluate(45.5, False, result.runtime_update).intents


def test_already_hot_bath_boost_clears_without_canceling_guest_boost(controller):
    now = at(17)
    snapshot = day(now).equipment(EQUIPMENT_ID, temperature=49.5)
    snapshot.runtime(bath_boost_until=now.timestamp() + 3600)
    ready = controller.evaluate(snapshot.build())
    assert not ready.intents
    assert ready.runtime_update == {}
    guest = controller.evaluate(snapshot.config(core_boost=True).build())
    assert guest.intents[0].action == Charge(True, 52)
