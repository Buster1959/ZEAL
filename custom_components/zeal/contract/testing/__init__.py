"""Contract test kit for ZEAL modules (ZEAL-020 IF-011).

Usable without Home Assistant: build snapshots for pure controller tests, and
statically check module source for direct equipment control.
"""
from __future__ import annotations

import ast
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..types import (
    ControllerResult,
    DemandPlan,
    EquipmentState,
    Intent,
    MODULE_PRIORITY_CLASSES,
    OperatingMode,
    SafetyState,
    Snapshot,
    TariffState,
    TariffWindow,
)
from ..reasons import is_valid_code


class SnapshotBuilder:
    """Fluent builder for controller unit tests."""

    def __init__(self, now: datetime | None = None, tz: str = "Europe/London") -> None:
        self._now = now or datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
        self._tz = tz
        self._mode: dict[str, OperatingMode] = {}
        self._equipment: dict[str, EquipmentState] = {}
        self._tariff = TariffState(current_price=None)
        self._safety = SafetyState()
        self._plans: list[DemandPlan] = []
        self._config: dict[str, Any] = {}
        self._runtime: dict[str, Any] = {}
        self._environment: dict[str, Any] = {}
        self._trigger = "test"
        self._revision = 1

    def at(self, now: datetime) -> "SnapshotBuilder":
        self._now = now
        return self

    def equipment(self, equipment_id: str, kind: str = "water_heater", *,
                  mode: OperatingMode = OperatingMode.SIMULATION,
                  available: bool = True, virtual: bool = True, **reported: Any) -> "SnapshotBuilder":
        self._equipment[equipment_id] = EquipmentState(
            equipment_id=equipment_id, kind=kind, available=available,
            reported=dict(reported), capabilities={}, value_age=timedelta(0),
            health="ok" if available else "unavailable", virtual=virtual,
        )
        self._mode[equipment_id] = mode
        return self

    def tariff(self, current_price: float | None, *windows: tuple[datetime, datetime, float],
               estimate: bool = True) -> "SnapshotBuilder":
        self._tariff = TariffState(
            current_price=current_price,
            windows=tuple(TariffWindow(s, e, p, estimate) for s, e, p in windows),
            estimate=estimate,
        )
        return self

    def safety_limit(self, target: str, **limits: float) -> "SnapshotBuilder":
        merged = {**self._safety.limits, target: dict(limits)}
        self._safety = replace(self._safety, limits=merged)
        return self

    def plan(self, plan: DemandPlan) -> "SnapshotBuilder":
        self._plans.append(plan)
        return self

    def config(self, **values: Any) -> "SnapshotBuilder":
        self._config.update(values)
        return self

    def runtime(self, **values: Any) -> "SnapshotBuilder":
        self._runtime.update(values)
        return self

    def environment(self, **values: Any) -> "SnapshotBuilder":
        self._environment.update(values)
        return self

    def build(self) -> Snapshot:
        return Snapshot(
            now=self._now, timezone=self._tz, revision=self._revision, trigger=self._trigger,
            mode=dict(self._mode), equipment=dict(self._equipment), tariff=self._tariff,
            safety=self._safety, plans=tuple(self._plans), config=dict(self._config),
            runtime=dict(self._runtime), environment=dict(self._environment),
        )


def assert_valid_result(result: ControllerResult, module_id: str) -> None:
    """Assert a controller result respects the contract (MC-004, IF-005)."""
    assert isinstance(result, ControllerResult), "controller must return ControllerResult"
    for intent in result.intents:
        assert isinstance(intent, Intent)
        assert intent.priority_class in MODULE_PRIORITY_CLASSES, "modules may not use SAFETY priority"
        assert intent.valid_until.tzinfo is not None, "valid_until must be timezone-aware"
        for code in intent.reason_codes:
            assert is_valid_code(code) and code.startswith(module_id + "."), f"bad reason code {code}"
    for plan in result.plans:
        for window in plan.windows:
            assert window.start < window.end, "plan window must have positive length"


FORBIDDEN_CALLS = ("async_call", "call_service", "async_set", "services.call")


def find_direct_control(package_dir: Path) -> list[str]:
    """Static check: list direct HA service/state writes in module source (MC-011).

    Modules must issue intents only. Flags attribute access such as
    ``hass.services.async_call`` or ``hass.states.async_set``.
    """
    findings: list[str] = []
    for path in sorted(Path(package_dir).rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                chain = _attr_chain(node)
                if ("services" in chain and chain[-1] in ("async_call", "call")) or (
                    "states" in chain and chain[-1] in ("async_set", "set")
                ):
                    findings.append(f"{path.name}:{node.lineno}: {'.'.join(chain)}")
    return findings


def _attr_chain(node: ast.Attribute) -> list[str]:
    parts: list[str] = []
    cur: ast.AST = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return list(reversed(parts))
