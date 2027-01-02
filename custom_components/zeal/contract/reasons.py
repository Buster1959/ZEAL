"""Reason-code helpers (ZEAL-020 IF-002, ZEAL-015 DGN-006)."""
from __future__ import annotations

import re

_CODE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")

CORE_REASONS: dict[str, str] = {
    "core.gateway.read_only_mode": "Not sent: the module is in {mode} mode.",
    "core.gateway.no_physical_adapter": "Not sent: physical equipment control is not enabled in this build.",
    "core.gateway.ownership_conflict": "Not sent: another module owns this equipment.",
    "core.gateway.superseded": "Not sent: a higher-priority request applied.",
    "core.gateway.expired": "Not sent: the request expired before it could be applied.",
    "core.safety.max_temperature": "Limited to the configured maximum temperature.",
    "core.safety.invalid_target": "The equipment has no valid target temperature.",
    "core.safety.lockout": "Blocked by an active safety lockout.",
    "core.module.timeout": "The module took too long to decide and was skipped this cycle.",
    "core.module.error": "The module reported an error and was skipped this cycle.",
    "core.module.invalid_output": "The module returned an invalid request, which was ignored.",
}


def is_valid_code(code: str) -> bool:
    return bool(_CODE.match(code))


def code_module(code: str) -> str:
    return code.split(".", 1)[0]
