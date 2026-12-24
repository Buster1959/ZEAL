"""Register the ZEAL panel and Core static assets."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import CORE_STATIC_URL, CORE_VERSION, DOMAIN, PANEL_URL_PATH

FRONTEND_DIR = Path(__file__).parent / "frontend"
_STATIC_FLAG = f"{DOMAIN}_core_static_registered"


async def async_register_panel(hass: HomeAssistant) -> None:
    if not hass.data.get(_STATIC_FLAG):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CORE_STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )
        hass.data[_STATIC_FLAG] = True
    frontend.async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title="ZEAL",
        sidebar_icon="mdi:home-thermometer",
        frontend_url_path=PANEL_URL_PATH,
        require_admin=False,
        config={
            "_panel_custom": {
                "name": "zeal-core-panel",
                "embed_iframe": False,
                "trust_external": False,
                "module_url": f"{CORE_STATIC_URL}/zeal-panel.js?v={CORE_VERSION}",
            }
        },
        update=PANEL_URL_PATH in hass.data.get("frontend_panels", {}),
    )


def async_remove_panel(hass: HomeAssistant) -> None:
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
