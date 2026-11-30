"""Shared fixtures. Adds dev/custom_components (zeal_sim) to the custom
integrations path so the reference module loads alongside Core in tests."""
from __future__ import annotations

import threading
from pathlib import Path

import pytest

import custom_components

pytest_plugins = "pytest_homeassistant_custom_component"

_DEV = str(Path(__file__).resolve().parents[1] / "dev" / "custom_components")
if _DEV not in list(custom_components.__path__):
    custom_components.__path__.append(_DEV)

# Match HA Core's allowance for pycares' DNS shutdown thread (as in ZEAL-Heat).
_threading_enumerate = threading.enumerate
threading.enumerate = lambda: [
    t for t in _threading_enumerate() if "_run_safe_shutdown_loop" not in t.name
]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield
