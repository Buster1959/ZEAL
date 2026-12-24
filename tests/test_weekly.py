"""Universal scheduler: civil time, revision protection and simulated dispatch."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.zeal.schedule import update
from custom_components.zeal.weekly import validate, evaluate
from custom_components.zeal.contract.testing import SnapshotBuilder
from custom_components.zeal_sim.controller import SimHotWaterController, EQUIPMENT_ID

ZONE = "Europe/London"
BOUNDS = (35, 52)


def stamp(iso):
    return datetime.fromisoformat(iso).timestamp()


def profile(*slots):
    days = [[] for _ in range(7)]
    for day, at, value in slots:
        days[day].append(dict(at=at, value=value))
    return dict(enabled=True, days=days)


def test_sparse_week_and_restart():
    p = validate(profile((0, "20:00", 42), (0, "06:00", 48)), BOUNDS)
    monday = stamp("2027-01-04T06:00+00:00")
    assert evaluate(p, monday - 1, ZONE) == dict(value=42, next=dict(at=monday, value=48))
    assert evaluate(p, monday, ZONE)["value"] == 48
    assert evaluate(p, monday + 6 * 86400, ZONE)["value"] == 42
    assert evaluate(dict(p, enabled=False), monday, ZONE) == {}


def test_dst_spring_collapses_and_autumn_runs_once():
    p = validate(profile((6, "00:00", 40), (6, "01:05", 44), (6, "01:55", 51)), BOUNDS)
    spring = stamp("2027-03-28T01:00+00:00")
    assert evaluate(p, spring - 1, ZONE)["next"] == dict(at=spring, value=51)
    assert evaluate(p, spring, ZONE)["value"] == 51
    assert evaluate(p, stamp("2027-10-31T01:01+00:00"), ZONE)["value"] == 51


@pytest.mark.parametrize("bad", [
    profile(), profile((0,"24:00",42)), profile((1,"08:03",42)),
    profile((2,"08:00",42),(2,"08:00",50)), profile((0,"00:00",True)),
    profile((0,"01:00",53)), profile((1,"18:00",float("nan"))),
    dict(enabled=True, days=[[]]), dict(enabled="yes", days=[[]]*7),
])
def test_invalid_profile(bad):
    with pytest.raises(ValueError):
        validate(bad, BOUNDS)


def test_revision_and_holiday_preservation():
    targets = {EQUIPMENT_ID: BOUNDS}
    request = dict(action="weekly", target=EQUIPMENT_ID, profile=profile((0,"12:00",48)))
    plan = update({}, request, 0, ZONE, targets)
    with pytest.raises(ValueError):
        update(plan, request, 0, ZONE, targets)
    with pytest.raises(ValueError):
        update({}, request, 0, ZONE, {})
    holiday = update(plan, dict(action="save", revision=1, now=True,
                     end="2027-01-04T16:00", floor=12), 100, ZONE)
    assert holiday["profiles"] == plan["profiles"]
    assert update(holiday, dict(request, revision=2), 101, ZONE, targets)["holidays"] == holiday["holidays"]


def test_weekly_simulation_priority():
    now = datetime(2027, 1, 4, 10, tzinfo=ZoneInfo(ZONE))
    def run(limit=52, **kwargs):
        snap = (SnapshotBuilder(now).equipment(EQUIPMENT_ID, temperature=44)
                .safety_limit(EQUIPMENT_ID, max_temperature=limit)
                .config(core_weekly={EQUIPMENT_ID: {"value": 50}}, **kwargs).build())
        return SimHotWaterController({}).evaluate(snap).intents
    assert run()[0].action.until_temperature == 50
    assert run(48)[0].action.until_temperature == 48
    assert run(core_boost=True)[0].action.until_temperature == 52
    assert not run(core_holiday={"floor": 12}, core_boost=True)
