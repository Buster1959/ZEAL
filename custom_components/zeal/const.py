"""Constants for ZEAL Core."""
from __future__ import annotations

DOMAIN = "zeal"
CORE_VERSION = "0.1.1"
PANEL_URL_PATH = "zeal"
STATIC_URL = "/zeal_static"
CORE_STATIC_URL = f"{STATIC_URL}/core"

STORE_VERSION = 1
STORE_CORE_CONFIG = "zeal.core.config"
STORE_CORE_SAFETY = "zeal.core.safety"
STORE_MODULE_CONFIG = "zeal.module.{module_id}.config"
STORE_MODULE_RUNTIME = "zeal.module.{module_id}.runtime"

CONTROLLER_TIMEOUT = 0.2  # seconds per evaluation (IF-005, proposed, NFR-006)
AUDIT_MAX_ENTRIES = 500

SIGNAL_STATUS = "zeal_status_updated"

# Working tariff estimate (ZEAL-019 §2): E.ON Next Drive Smart as published
# 28 Oct 2026. Configuration, not behaviour; replaced when the tariff is known.
DEFAULT_TARIFF = {
    "estimate": True,
    "currency": "GBP",
    "standard_price": 0.34322,
    "windows": [{"start": "00:00", "end": "06:00", "price": 0.065, "label": "Off-peak"}],
}
