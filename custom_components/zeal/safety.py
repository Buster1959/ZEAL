"""Core safety rule library (ZEAL-020 IF-007, ZEAL-018 MC-006).

Rules are implemented here, in Core, and referenced by modules by ID. They are
applied to every intent before the gateway, independently of module state.
Rules that are declared but not yet implemented inhibit the affected target
rather than allowing unprotected control (SFT-004, CS-005).
"""
from __future__ import annotations

from math import isfinite
from dataclasses import dataclass, replace
from typing import Any

from .contract.types import Charge, Intent, SafetyRuleRef, SetTemperature


@dataclass(frozen=True, slots=True)
class SafetyDecision:
    intent: Intent | None
    reason_codes: tuple[str, ...] = ()


class SafetyRule:
    rule_id: str = ""
    implemented: bool = True

    def __init__(self, params: dict[str, Any]) -> None:
        self.params = params

    def limits(self) -> dict[str, float]:
        return {}

    def apply(self, intent: Intent, reported: dict[str, Any]) -> SafetyDecision:
        return SafetyDecision(intent)


class MaxStorageTemperature(SafetyRule):
    """Cap stored-water targets (scald protection; 52 °C without TMV, ZEAL-019)."""

    rule_id = "dhw.max_storage_temperature"

    def __init__(self, params: dict[str, Any]) -> None:
        super().__init__(params)
        maximum = params.get("max_temperature")
        if not isinstance(maximum, (int, float)) or not 30 <= maximum <= 85:
            raise ValueError("max_temperature must be between 30 and 85 °C")
        self.maximum = float(maximum)

    def limits(self) -> dict[str, float]:
        return {"max_temperature": self.maximum}

    def apply(self, intent: Intent, reported: dict[str, Any]) -> SafetyDecision:
        action = intent.action
        if isinstance(action, SetTemperature) and action.temperature > self.maximum:
            return SafetyDecision(
                replace(intent, action=replace(action, temperature=self.maximum)),
                ("core.safety.max_temperature",),
            )
        if isinstance(action, Charge) and action.start:
            target = action.until_temperature
            if target is None:
                target = reported.get("target_temperature")
            if type(target) not in (float, int) or not isfinite(target):
                return SafetyDecision(None, ("core.safety.invalid_target",))
            # Pin the effective stop temperature even if the equipment target later changes.
            bounded = replace(action, until_temperature=min(target, self.maximum))
            codes = ("core.safety.max_temperature",) if target > self.maximum else ()
            return SafetyDecision(replace(intent, action=bounded), codes)
        return SafetyDecision(intent)


class ElevatedTargetLockout(SafetyRule):
    """DHW-010 / SFT-014: while the reported target is elevated (manufacturer
    disinfection), inhibit ZEAL writes. Minimum lockout duration and release
    criteria require evidence before active use; in this build the rule blocks
    for as long as the elevated target is reported."""

    rule_id = "dhw.elevated_target_lockout"

    def __init__(self, params: dict[str, Any]) -> None:
        super().__init__(params)
        self.threshold = float(params.get("threshold", 60.0))

    def apply(self, intent: Intent, reported: dict[str, Any]) -> SafetyDecision:
        target = reported.get("target_temperature")
        if isinstance(target, (int, float)) and target >= self.threshold:
            return SafetyDecision(None, ("core.safety.lockout",))
        return SafetyDecision(intent)


class NotYetImplemented(SafetyRule):
    """Declared rule without a validated implementation: inhibit control."""

    implemented = False

    def apply(self, intent: Intent, reported: dict[str, Any]) -> SafetyDecision:
        return SafetyDecision(None, ("core.safety.lockout",))


RULES: dict[str, type[SafetyRule]] = {
    MaxStorageTemperature.rule_id: MaxStorageTemperature,
    ElevatedTargetLockout.rule_id: ElevatedTargetLockout,
}
DECLARED_ONLY = (
    "heat.ufh_floor_limit",
    "flow.dewpoint",
    "flow.emitter_isolation",
    "flow.plant_shutdown",
)


def build_rule(ref: SafetyRuleRef) -> SafetyRule:
    """Instantiate a rule. Raises KeyError for unknown IDs, ValueError for bad params."""
    if ref.rule_id in RULES:
        return RULES[ref.rule_id](dict(ref.params))
    if ref.rule_id in DECLARED_ONLY:
        rule = NotYetImplemented(dict(ref.params))
        rule.rule_id = ref.rule_id
        return rule
    raise KeyError(ref.rule_id)
