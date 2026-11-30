"""Fail if a module package calls HA services or writes states directly (MC-011).

Usage: python scripts/check_module_purity.py <module package dir> [...]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from custom_components.zeal.contract.testing import find_direct_control  # noqa: E402


def main(paths: list[str]) -> int:
    failed = False
    for p in paths:
        for finding in find_direct_control(Path(p)):
            print(f"{p}: direct equipment control not allowed: {finding}")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] or ["dev/custom_components/zeal_sim"]))
