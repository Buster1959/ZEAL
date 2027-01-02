"""ZEAL module contract version (ZEAL-018 MC-002, ZEAL-020 IF-001)."""
from __future__ import annotations

CONTRACT_VERSION = "1.0"


def parse_version(value: str) -> tuple[int, int]:
    """Parse a MAJOR.MINOR contract version string."""
    major, minor = value.split(".", 1)
    return int(major), int(minor)


def is_compatible(core_version: str, module_version: str) -> bool:
    """Same MAJOR and module MINOR <= Core MINOR (MC-002)."""
    core_major, core_minor = parse_version(core_version)
    mod_major, mod_minor = parse_version(module_version)
    return core_major == mod_major and mod_minor <= core_minor


def best_supported(core_version: str, supported: tuple[str, ...]) -> str | None:
    """Return the highest module-declared version compatible with Core."""
    compatible = [v for v in supported if is_compatible(core_version, v)]
    if not compatible:
        return None
    return max(compatible, key=parse_version)
