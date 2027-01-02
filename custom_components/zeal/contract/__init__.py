"""Public ZEAL module contract. The only Core package modules may import (IF-001)."""
from __future__ import annotations

from .reasons import CORE_REASONS, is_valid_code
from .registry import (
    CoreUnavailable,
    IncompatibleContract,
    ModuleHandle,
    RegistrationRejected,
    ZealContractError,
    async_get_core,
    async_register_module,
)
from .types import (
    Action,
    CapabilityRef,
    Charge,
    Controller,
    ControllerResult,
    Demand,
    DemandPlan,
    EquipmentState,
    GatewayOutcome,
    Intent,
    ModuleManifest,
    ModuleStatus,
    OperatingMode,
    Permission,
    Placement,
    PlanKind,
    PlanWindow,
    PriorityClass,
    SafetyRuleRef,
    SafetyState,
    SetMode,
    SetTemperature,
    Snapshot,
    StatusItem,
    StatusState,
    TariffState,
    TariffWindow,
    ViewDeclaration,
)
from .version import CONTRACT_VERSION, is_compatible

__all__ = [name for name in dir() if not name.startswith("_")]
