"""Central command gateway (ARC-05, SFT-002) and virtual equipment.

This build has NO physical adapter: any intent for non-virtual equipment is
refused with ``core.gateway.no_physical_adapter`` (ZEAL-020 approval scope).
Virtual equipment is Core-owned so modules cannot bypass the model.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .contract.types import (
    Charge,
    Demand,
    GatewayOutcome,
    Intent,
    OperatingMode,
    SetMode,
    SetTemperature,
)

CYLINDER_KWH_PER_C = 0.27  # 236 L cylinder (ZEAL-019 §2)


@dataclass
class VirtualWaterHeater:
    """Simple first-order cylinder model for simulation (IF-012).

    Defaults follow the reference installation evidence: ~6 kW charge,
    ~0.1 °C/h standing loss, mains ~8 °C. Not a validated thermal model.
    """

    equipment_id: str
    owner: str
    temperature: float = 45.0
    target_temperature: float = 45.0
    charging: bool = False
    charge_until: float | None = None
    charge_kw: float = 6.0
    loss_c_per_h: float = 0.1
    kwh_per_c: float = CYLINDER_KWH_PER_C
    last_update: datetime | None = None
    energy_kwh: float = 0.0
    draws: list[tuple[datetime, float]] = field(default_factory=list)  # (when, °C drop)

    kind = "water_heater"

    def advance(self, now: datetime) -> None:
        if self.last_update is None:
            self.last_update = now
            return
        hours = max(0.0, (now - self.last_update).total_seconds() / 3600)
        self.last_update = now
        self.temperature -= self.loss_c_per_h * hours
        for when, drop in list(self.draws):
            if when <= now:
                self.temperature -= drop
                self.draws.remove((when, drop))
        if self.charging:
            stop_at = self.charge_until if self.charge_until is not None else self.target_temperature
            needed = max(0.0, stop_at - self.temperature)
            possible = self.charge_kw * hours / self.kwh_per_c
            gained = min(needed, possible)
            self.temperature += gained
            self.energy_kwh += gained * self.kwh_per_c
            if self.temperature >= stop_at - 1e-6:
                self.charging = False
                self.charge_until = None

    def reported(self) -> dict[str, Any]:
        return {
            "temperature": round(self.temperature, 2),
            "target_temperature": self.target_temperature,
            "charging": self.charging,
            "energy_kwh": round(self.energy_kwh, 3),
        }

    def apply(self, intent: Intent) -> None:
        action = intent.action
        if isinstance(action, SetTemperature):
            self.target_temperature = action.temperature
        elif isinstance(action, Charge):
            self.charging = action.start
            self.charge_until = action.until_temperature if action.start else None
        elif isinstance(action, (SetMode, Demand)):
            pass


@dataclass(frozen=True, slots=True)
class GatewayRecord:
    when: datetime
    module_id: str
    target: str
    action: str
    outcome: GatewayOutcome
    reason_codes: tuple[str, ...]


class Gateway:
    """Only path from intents to equipment. Deny by default."""

    def __init__(self) -> None:
        self.virtual: dict[str, VirtualWaterHeater] = {}
        self.last_outcome: dict[str, GatewayOutcome] = {}

    def advance(self, now: datetime) -> None:
        for equipment in self.virtual.values():
            equipment.advance(now)

    def release(self, module_id: str) -> list[str]:
        """Safe release (MC-005): stop virtual charges owned by the module."""
        released = []
        for eq in self.virtual.values():
            if eq.owner == module_id and eq.charging:
                eq.charging = False
                eq.charge_until = None
                released.append(eq.equipment_id)
        return released

    def reject_invalid(self, now: datetime, module_id: str, intent: Intent) -> GatewayRecord | None:
        """Record ineligible commands before arbitration and recheck at dispatch."""
        target = intent.target
        action_desc = repr(intent.action)
        if intent.valid_until <= now:
            return self._record(now, module_id, target, action_desc, GatewayOutcome.REJECTED,
                                ("core.gateway.expired",))
        equipment = self.virtual.get(target)
        if equipment is None:
            return self._record(now, module_id, target, action_desc, GatewayOutcome.REJECTED,
                                ("core.gateway.no_physical_adapter",))
        if equipment.owner != module_id:
            return self._record(now, module_id, target, action_desc, GatewayOutcome.REJECTED,
                                ("core.gateway.ownership_conflict",))
        return None

    def execute(self, now: datetime, module_id: str, intent: Intent,
                mode: OperatingMode) -> GatewayRecord:
        rejection = self.reject_invalid(now, module_id, intent)
        if rejection is not None:
            return rejection
        target = intent.target
        action_desc = repr(intent.action)
        equipment = self.virtual[target]
        if mode in (OperatingMode.MONITOR, OperatingMode.SHADOW):
            return self._record(now, module_id, target, action_desc, GatewayOutcome.WOULD_HAVE,
                                ("core.gateway.read_only_mode",))
        if mode is OperatingMode.ACTIVE:
            # ACTIVE is never granted in this build; defensive refusal.
            return self._record(now, module_id, target, action_desc, GatewayOutcome.REJECTED,
                                ("core.gateway.no_physical_adapter",))
        # SIMULATION on virtual equipment: apply (idempotent).
        equipment.apply(intent)
        return self._record(now, module_id, target, action_desc, GatewayOutcome.CONFIRMED, ())

    def _record(self, now, module_id, target, action, outcome, reasons) -> GatewayRecord:
        self.last_outcome[target] = outcome
        return GatewayRecord(now, module_id, target, action, outcome, tuple(reasons))
