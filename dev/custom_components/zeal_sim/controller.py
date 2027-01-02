"""Simulated hot-water controller — pure, no Home Assistant imports (IF-005, IF-012).

Exercises the contract with ZEAL-019 behaviour in simplified form:
off-peak charging to the storage target, a daytime comfort floor, bath
readiness with an early-afternoon top-up, and protected periods published as a
demand plan. Not the DHW module; a reference for the contract only.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, date, datetime, time, timedelta
from math import ceil
from typing import Any
from zoneinfo import ZoneInfo

from custom_components.zeal.contract import (
    Charge,
    ControllerResult,
    DemandPlan,
    Intent,
    ModuleStatus,
    PlanKind,
    PlanWindow,
    PriorityClass,
    Snapshot,
    StatusItem,
    StatusState,
)

EQUIPMENT_ID = "sim.water_heater"
PLANT_ID = "plant.sim_heat_pump"
SIM_CHARGE_KW = 6.0
SIM_KWH_PER_C = 0.27
SIM_LOSS_C_PER_H = 0.1

DEFAULTS: dict[str, Any] = {
    "legionella_enabled": False,
    "legionella_start": "",
    "legionella_schedule": "first_sunday",
    "baseline_outdoor_mean": 10,
    "legionella_interval_days": 7,
    "legionella_target": 60,
    "storage_target": 52.0,       # installer design temperature (ZEAL-019)
    "comfort_floor": 42.0,
    "bath_time": "17:30",
    "bath_required": 46.0,        # stored temperature needed at bath start
    "expected_daytime_drop": 7.0,  # °C use between morning and bath (evidence)
    "topup_after": "12:00",
    "protected_start": "16:00",
    "protected_end": "19:00",
    "floor_hysteresis": 3.0,
}


def baseline_target(local: datetime, mean=None, outdoor=None) -> int:
    """Reference setpoint only. Never dispatch this value to the gateway."""
    temperature = 10.0
    for sensor in (mean, outdoor):
        try:
            reading = float(sensor)
        except (TypeError, ValueError):
            continue
        if -float("inf") < reading < float("inf"):
            temperature = reading
            break
    cold = max(0, min(1, (15 - temperature) / 10))
    clock = local.time()
    if local.weekday() == 6 and local.day <= 7 and time(0, 30) <= clock < time(6, 1):
        return 60
    if time(4) <= clock < time(6, 1):
        return round(48 + 4 * cold)
    if clock >= time(19, 1) or clock < time(4):
        return 35
    return round(40 + 4 * cold) + int(clock >= time(16, 1))


class SimHotWaterController:
    def __init__(self, config: Mapping[str, Any]) -> None:
        values = {**DEFAULTS, **dict(config)}
        self.enabled = values["legionella_enabled"]
        if type(self.enabled) is not bool:
            raise ValueError("Choose enabled or disabled.")
        start = values["legionella_start"]
        if not isinstance(start, str):
            raise ValueError("Invalid cycle start date.")
        self.start = date.fromisoformat(start) if start else None
        days = values["legionella_interval_days"]
        target = values["legionella_target"]
        if type(days) is not int or not 1 <= days <= 28:
            raise ValueError("Enter a Legionella interval of 1 to 28 whole days.")
        if type(target) is not int or not 60 <= target <= 65:
            raise ValueError("Enter a whole Legionella target from 60 to 65 °C.")
        self.hygiene_preview = f"Every {days} days" if days > 1 else "Daily"
        schedule = values["legionella_schedule"]
        if schedule not in ("first_sunday", "interval"):
            raise ValueError("Choose first Sunday or a fixed interval.")
        if schedule == "first_sunday":
            self.hygiene_preview = "First Sunday of each month"
        self.interval = days if schedule == "interval" else None
        if self.enabled and self.interval and not self.start:
            raise ValueError("Select the first cycle date.")
        self.cycle_target = target
        self.hygiene_preview += f" · 00:30–06:01 · {target} °C"
        self.mean = values["baseline_outdoor_mean"]
        if type(self.mean) not in (int, float) or not -50 <= self.mean <= 60:
            raise ValueError("Enter a simulated outdoor mean from -50 to 60 °C.")
        self.storage_target = float(values["storage_target"])
        self.comfort_floor = float(values["comfort_floor"])
        self.bath_time = time.fromisoformat(values["bath_time"])
        self.bath_required = float(values["bath_required"])
        self.expected_drop = float(values["expected_daytime_drop"])
        self.topup_after = time.fromisoformat(values["topup_after"])
        self.protected = (time.fromisoformat(values["protected_start"]),
                          time.fromisoformat(values["protected_end"]))
        self.floor_hysteresis = float(values["floor_hysteresis"])
        if not 30 <= self.comfort_floor < self.storage_target <= 85:
            raise ValueError("comfort_floor must be below storage_target")

    def cycle_active(self, local: datetime) -> bool:
        if not self.enabled or not time(0, 30) <= local.time() < time(6, 1):
            return False
        if self.interval:
            elapsed = (local.date() - self.start).days
            return elapsed >= 0 and elapsed % self.interval == 0
        return local.weekday() == 6 and local.day <= 7

    def boost_readiness(self, snapshot: Snapshot, temp: float, target: float, boosted: bool) -> StatusItem:
        config = snapshot.config
        reasons = ("sim.bath_boost",) if boosted else ()
        state = StatusState.OK
        if config.get("core_holiday"):
            reasons += ("sim.holiday",)
            detail = "Simulated boost is paused during Holiday mode."
        elif temp >= self.bath_required:
            detail = "Simulated cylinder is ready now."
        elif target < self.bath_required:
            state = StatusState.AT_RISK
            detail = f"The {target:g} °C boost limit is below the {self.bath_required:g} °C bath target."
        else:
            minutes = ceil(60 * (self.bath_required - temp) / (SIM_CHARGE_KW / SIM_KWH_PER_C - SIM_LOSS_C_PER_H))
            ready = snapshot.now.astimezone(UTC) + timedelta(minutes=minutes)
            deadline = snapshot.runtime["bath_boost_until"] if boosted else snapshot.now.timestamp() + 3600
            if deadline and ready.timestamp() > deadline:
                state = StatusState.AT_RISK
                detail = "The simulated bath target is unlikely to be reached before boost ends."
            else:
                local = ready.astimezone(ZoneInfo(snapshot.timezone))
                detail = f"Estimated ready in {minutes} min (around {local:%H:%M}) {'while boosting' if boosted else 'if boosted now'}."
        return StatusItem("boost_readiness", "Simulated boost", state, reasons, detail)

    def evaluate(self, snapshot: Snapshot) -> ControllerResult:
        tz = ZoneInfo(snapshot.timezone)
        now = snapshot.now
        local = now.astimezone(tz)
        heater = snapshot.equipment.get(EQUIPMENT_ID)
        valid = now + timedelta(minutes=20)
        if heater is None or not heater.available:
            return ControllerResult(status=ModuleStatus(
                summary="Hot water: equipment unavailable",
                items=(StatusItem("equipment", "Water heater", StatusState.UNKNOWN,
                                  ("sim.equipment.unavailable",)),)))

        temp = float(heater.reported.get("temperature", 0))
        charging = bool(heater.reported.get("charging"))
        max_temp = snapshot.safety.limits.get(EQUIPMENT_ID, {}).get("max_temperature")
        normal_max = min(52, max_temp if max_temp is not None else 52)
        target = min(self.storage_target, normal_max)
        active = self.cycle_active(local) and max_temp is not None and max_temp >= self.cycle_target
        cycle = "active" if active else "scheduled" if self.enabled else "disabled"

        off_peak = next((w for w in snapshot.tariff.windows
                         if w.start <= now < w.end
                         and snapshot.tariff.current_price is not None
                         and w.price <= snapshot.tariff.current_price
                         and (snapshot.tariff.standard_price is None
                              or w.price < snapshot.tariff.standard_price)), None)
        bath_at = datetime.combine(local.date(), self.bath_time, tz)
        if local.time() >= self.bath_time:
            bath_at += timedelta(days=1)
        p_start = datetime.combine(bath_at.date(), self.protected[0], tz)
        p_end = datetime.combine(bath_at.date(), self.protected[1], tz)
        in_protected = p_start <= local < p_end
        hours_to_bath = (bath_at - local).total_seconds() / 3600
        use_share = min(1.0, max(0.0, hours_to_bath / 10.0))
        projected = temp - self.expected_drop * use_share - 0.1 * hours_to_bath

        intents: list[Intent] = []
        reasons: tuple[str, ...]
        holiday = snapshot.config.get("core_holiday")
        bath_limit = target
        bath_deadline = snapshot.runtime.get("bath_boost_until")
        bath_requested = type(bath_deadline) in (int, float)
        bath_boost = (
            bath_requested and bath_deadline > now.timestamp()
            and not holiday and temp < self.bath_required <= bath_limit
        )
        bath_ended = bath_requested and not bath_boost
        runtime_update = None
        if bath_ended:
            runtime_update = dict(snapshot.runtime)
            runtime_update.pop("bath_boost_until")
        weekly = snapshot.config.get("core_weekly", {}).get(EQUIPMENT_ID, {}).get("value")
        if active:
            reasons = ("sim.hygiene.active",)
            if temp < self.cycle_target or charging:
                action = Charge(True, self.cycle_target) if temp < self.cycle_target else Charge(False)
                intents.append(Intent(EQUIPMENT_ID, action, PriorityClass.COMFORT, valid, reasons))
        elif holiday:
            reasons = ("sim.holiday",)
            if charging:
                intents.append(Intent(EQUIPMENT_ID, Charge(False), PriorityClass.COMFORT, valid, reasons))
        elif snapshot.config.get("core_boost"):
            reasons = ("sim.boost",)
            action = Charge(True, target) if temp < target else Charge(False)
            intents.append(Intent(EQUIPMENT_ID, action, PriorityClass.COMFORT, valid, reasons))
        elif bath_boost:
            reasons = ("sim.bath_boost",)
            intents.append(Intent(EQUIPMENT_ID, Charge(True, self.bath_required),
                                  PriorityClass.COMFORT, valid, reasons))
        elif bath_ended:
            reasons = ("sim.bath_boost.ended",)
            if charging:
                intents.append(Intent(EQUIPMENT_ID, Charge(False), PriorityClass.COMFORT, valid, reasons))
        elif temp < self.comfort_floor - self.floor_hysteresis:
            reasons = ("sim.charge.below_floor",)
            intents.append(Intent(EQUIPMENT_ID, Charge(True, min(normal_max, self.comfort_floor + 2)),
                                  PriorityClass.COMFORT_FLOOR, valid, reasons))
        elif weekly is not None and in_protected:
            reasons = ("sim.idle.protected",)
            if charging:
                reasons = ("sim.charge.stop_protected",)
                intents.append(Intent(EQUIPMENT_ID, Charge(False), PriorityClass.COMFORT, valid, reasons))
        elif weekly is not None:
            # Explicit weekly profiles replace routine optimisation only.
            target = min(target, max(self.comfort_floor, weekly))
            reasons = ("sim.weekly",)
            if temp < target - 1 or charging:
                action = Charge(True, target) if temp < target else Charge(False)
                intents.append(Intent(EQUIPMENT_ID, action, PriorityClass.COMFORT, valid, reasons))
        elif off_peak is not None and temp < target - 1:
            reasons = ("sim.charge.off_peak",)
            intents.append(Intent(EQUIPMENT_ID, Charge(True, target),
                                  PriorityClass.OPTIMISATION, valid, reasons))
        elif (not in_protected and local.time() >= self.topup_after
              and local.time() < self.protected[0] and projected < self.bath_required):
            reasons = ("sim.charge.bath_topup",)
            intents.append(Intent(EQUIPMENT_ID, Charge(True, target),
                                  PriorityClass.COMFORT, valid, reasons))
        elif charging and in_protected:
            reasons = ("sim.charge.stop_protected",)
            intents.append(Intent(EQUIPMENT_ID, Charge(False), PriorityClass.COMFORT, valid, reasons))
        elif projected < self.bath_required:
            if in_protected:
                reasons = ("sim.idle.protected",)
            elif local.time() < self.topup_after:
                reasons = ("sim.idle.waiting",)
            else:
                reasons = ("sim.idle.closed",)
        else:
            reasons = ("sim.idle.satisfied",)

        # Cancel or re-bound a continuing virtual charge on expiry or opt-out.
        if not active and not holiday and not bath_ended and charging and not intents:
            action = Charge(True, target) if temp < target and not snapshot.config.get("boost_ended") else Charge(False)
            reasons = ("sim.charge.normal",)
            intents.append(Intent(EQUIPMENT_ID, action, PriorityClass.COMFORT, valid, reasons))

        ready_state = StatusState.OK if projected >= self.bath_required else StatusState.AT_RISK
        shortfall = self.bath_required - projected
        label = "Bath at risk" if shortfall > 0 else "Bath on track"
        detail = f"Projected {projected:.1f} °C at bath time (needs {self.bath_required:g} °C)"
        if shortfall > 0:
            gap = f"{shortfall:.1f}" if shortfall >= 0.1 else "<0.1"
            detail += f" · Shortfall {gap} °C"
        if holiday:
            label = "Holiday · bath schedule paused"
            detail = f"Simulated heating minimum {holiday['floor']:g} °C · Vaillant Away requested in simulation only"
            ready_state = StatusState.OK
        next_off_peak = next((w for w in snapshot.tariff.windows if w.start > now
                              and snapshot.tariff.current_price is not None
                              and w.price < (snapshot.tariff.current_price or 0)), None)
        plans = (DemandPlan(PLANT_ID, (
            PlanWindow(p_start, p_end, PlanKind.PROTECTED, PriorityClass.COMFORT),
            *((PlanWindow(next_off_peak.start, next_off_peak.end, PlanKind.PREFERRED,
                          PriorityClass.OPTIMISATION),) if next_off_peak else ()),
        ), ("sim.plan.daily",)),)
        status = ModuleStatus(
            summary=f"Hot water {temp:.1f} °C",
            items=(
                StatusItem("bath", f"{label} · {self.bath_time.strftime('%H:%M')}", ready_state,
                           ("sim.readiness.projected",),
                           detail),
                self.boost_readiness(snapshot, temp, bath_limit, bath_boost),
                StatusItem("charge", "Heating now" if charging else "Not heating",
                           ready_state, reasons),
                StatusItem("baseline", "ASHP reference schedule", StatusState.OK, (),
                           f"{local:%H:%M} · {baseline_target(local, self.mean)} °C reference target "
                           f"at {self.mean:g} °C outdoor mean. Comparison only."),
                StatusItem("legionella", f"Legionella · {cycle.title()} (simulation)", StatusState.OK,
                           (f"sim.hygiene.{cycle}",), self.hygiene_preview),
            ),
        )
        return ControllerResult(intents=tuple(intents), plans=plans, status=status,
                                runtime_update=runtime_update)
