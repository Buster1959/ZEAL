"""Contract package tests (no Home Assistant runtime needed)."""
from __future__ import annotations

from pathlib import Path

from custom_components.zeal.contract.testing import find_direct_control
from custom_components.zeal.contract.version import best_supported, is_compatible

ROOT = Path(__file__).resolve().parents[1]


def test_version_compatibility_rules():
    assert is_compatible("1.0", "1.0")
    assert is_compatible("1.3", "1.1")
    assert not is_compatible("1.0", "1.1")  # module needs newer minor
    assert not is_compatible("2.0", "1.0")  # different major
    assert best_supported("1.2", ("1.0", "1.2", "2.0")) == "1.2"
    assert best_supported("1.0", ("2.0",)) is None


def test_purity_check_flags_direct_service_calls(tmp_path):
    bad = tmp_path / "bad.py"
    bad.write_text("async def f(hass):\n    await hass.services.async_call('water_heater','set_temperature',{})\n"
                   "    hass.states.async_set('x.y', 1)\n")
    findings = find_direct_control(tmp_path)
    assert len(findings) == 2


def test_reference_module_is_pure():
    """MC-011: module code must not call HA services or write states directly."""
    assert find_direct_control(ROOT / "dev" / "custom_components" / "zeal_sim") == []


def test_controller_module_has_no_home_assistant_imports():
    source = (ROOT / "dev" / "custom_components" / "zeal_sim" / "controller.py").read_text()
    assert "homeassistant" not in source
