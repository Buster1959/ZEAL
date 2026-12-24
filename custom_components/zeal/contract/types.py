"""Immutable contract data types shared between ZEAL Core and modules.

ZEAL-020 IF-002 to IF-007 and IF-010. Modules must only exchange these types
with Core; they never receive Home Assistant objects.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Protocol, Union


class OperatingMode(str, Enum):
    """Per-module, per-target operating mode (ARC-06)."""

    SIMULATION = "simulation"
    MONITOR = "monitor"
    SHADOW = "shadow"
    ACTIVE = "active"

    @property
    def writes_physical(self) -> bool:
        return self is OperatingMode.ACTIVE


class PriorityClass(str, Enum):
    """Intent priority. SAFETY is reserved for Core (IF-005)."""

    SAFETY = "safety"
    MANUAL = "manual"
    HYGIENE = "hygiene"
    COMFORT_FLOOR = "comfort_floor"
    COMFORT = "comfort"
    OPTIMISATION = "optimisation"

    @property
    def rank(self) -> int:
        return _PRIORITY_RANK[self]


_PRIORITY_RANK = {
    PriorityClass.SAFETY: 0,
    PriorityClass.MANUAL: 1,
    PriorityClass.HYGIENE: 2,
    PriorityClass.COMFORT_FLOOR: 3,
    PriorityClass.COMFORT: 4,
    PriorityClass.OPTIMISATION: 5,
}

MODULE_PRIORITY_CLASSES = frozenset(PriorityClass) - {PriorityClass.SAFETY}


class StatusState(str, Enum):
    OK = "ok"
    AT_RISK = "at_risk"
    FAULT = "fault"
    UNKNOWN = "unknown"


class PlanKind(str, Enum):
    REQUIRED = "required"
    PREFERRED = "preferred"
    PROTECTED = "protected"


class Placement(str, Enum):
    TAB = "tab"
    OVERVIEW_CARD = "overview_card"
    QUICK_ACTION = "quick_action"
    SETUP_SECTION = "setup_section"
    EQUIPMENT_DETAIL = "equipment_detail"


class Permission(str, Enum):
    ADMIN = "admin"
    STANDARD = "standard"


class GatewayOutcome(str, Enum):
    REQUESTED = "requested"
    ACCEPTED = "accepted"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    WOULD_HAVE = "would_have"  # read-only modes: recorded, not executed
    REJECTED = "rejected"
    UNKNOWN = "unknown"


# --------------------------------------------------------------------------
# Actions
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SetTemperature:
    temperature: float
    unit: str = "°C"


@dataclass(frozen=True, slots=True)
class SetMode:
    mode: str


@dataclass(frozen=True, slots=True)
class Demand:
    on: bool


@dataclass(frozen=True, slots=True)
class Charge:
    start: bool
    until_temperature: float | None = None


Action = Union[SetTemperature, SetMode, Demand, Charge]


# --------------------------------------------------------------------------
# Registration
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CapabilityRef:
    capability: str
    equipment_role: str | None = None


@dataclass(frozen=True, slots=True)
class SafetyRuleRef:
    rule_id: str
    params: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ViewDeclaration:
    view_id: str
    title: str
    icon: str
    element: str
    placement: Placement
    permission: Permission = Permission.STANDARD
    order: int = 100
    module_url: str | None = None


ControllerFactory = Callable[[Mapping[str, Any]], "Controller"]


@dataclass(frozen=True, slots=True)
class ModuleManifest:
    module_id: str
    name: str
    version: str
    contract_versions: tuple[str, ...]
    controller_factory: ControllerFactory
    capabilities_required: tuple[CapabilityRef, ...] = ()
    capabilities_optional: tuple[CapabilityRef, ...] = ()
    config_schema_version: int = 1
    config_migrations: Mapping[int, Callable[[dict], dict]] = field(default_factory=dict)
    safety_rules: tuple[SafetyRuleRef, ...] = ()
    views: tuple[ViewDeclaration, ...] = ()
    reason_codes: Mapping[str, str] = field(default_factory=dict)
    reconcile_interval: timedelta = timedelta(minutes=15)
    icon: str = "mdi:puzzle"
    # Local target key -> inclusive Celsius limits. Core namespaces keys by module.
    temperature_targets: Mapping[str, tuple[float, float]] = field(default_factory=dict)
    target_labels: Mapping[str, str] = field(default_factory=dict)
    cylinder_boost: bool = False


# --------------------------------------------------------------------------
# Snapshot
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class EquipmentState:
    equipment_id: str
    kind: str
    available: bool
    reported: Mapping[str, Any]
    capabilities: Mapping[str, str]  # capability -> advertised|observed|verified|unknown
    value_age: timedelta | None = None
    health: str = "ok"  # ok|stale|dead|unavailable|unknown
    last_outcome: GatewayOutcome | None = None
    virtual: bool = False


@dataclass(frozen=True, slots=True)
class TariffWindow:
    start: datetime
    end: datetime
    price: float  # currency units per kWh
    estimate: bool = False


@dataclass(frozen=True, slots=True)
class TariffState:
    current_price: float | None
    windows: tuple[TariffWindow, ...] = ()
    estimate: bool = True
    standard_price: float | None = None


@dataclass(frozen=True, slots=True)
class PlanWindow:
    start: datetime
    end: datetime
    kind: PlanKind
    priority_class: PriorityClass
    earliest_start: datetime | None = None
    latest_finish: datetime | None = None
    max_deferral: timedelta | None = None


@dataclass(frozen=True, slots=True)
class DemandPlan:
    plant: str
    windows: tuple[PlanWindow, ...]
    reason_codes: tuple[str, ...] = ()
    module_id: str = ""


@dataclass(frozen=True, slots=True)
class SafetyState:
    lockouts: Mapping[str, tuple[str, ...]] = field(default_factory=dict)  # target -> reason codes
    limits: Mapping[str, Mapping[str, float]] = field(default_factory=dict)  # target -> {max_temperature: ..}


@dataclass(frozen=True, slots=True)
class Snapshot:
    now: datetime
    timezone: str
    revision: int
    trigger: str
    mode: Mapping[str, OperatingMode]  # target -> mode
    equipment: Mapping[str, EquipmentState]
    tariff: TariffState
    safety: SafetyState
    plans: tuple[DemandPlan, ...]
    config: Mapping[str, Any]
    runtime: Mapping[str, Any]
    topology: Mapping[str, Any] = field(default_factory=dict)
    policy: Mapping[str, Any] = field(default_factory=dict)
    environment: Mapping[str, Any] = field(default_factory=dict)


# --------------------------------------------------------------------------
# Controller output
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Intent:
    target: str
    action: Action
    priority_class: PriorityClass
    valid_until: datetime
    reason_codes: tuple[str, ...] = ()
    correlation_id: str = ""


@dataclass(frozen=True, slots=True)
class StatusItem:
    item_id: str
    label: str
    state: StatusState
    reason_codes: tuple[str, ...] = ()
    detail: str = ""


@dataclass(frozen=True, slots=True)
class ModuleStatus:
    summary: str
    items: tuple[StatusItem, ...] = ()


@dataclass(frozen=True, slots=True)
class ControllerResult:
    intents: tuple[Intent, ...] = ()
    plans: tuple[DemandPlan, ...] = ()
    status: ModuleStatus | None = None
    runtime_update: Mapping[str, Any] | None = None


class Controller(Protocol):
    """Pure, synchronous module controller (IF-005)."""

    def evaluate(self, snapshot: Snapshot) -> ControllerResult: ...
