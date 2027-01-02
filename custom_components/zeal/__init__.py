"""ZEAL Core — shared services for installable ZEAL modules (ADR-001).

Development build: simulation, monitor and shadow modes only; no physical
equipment control (ZEAL-020 approval scope).
"""
from __future__ import annotations

import asyncio
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from . import websocket
from .const import CORE_VERSION, DOMAIN
from .panel import async_register_panel, async_remove_panel
from .runtime import ZealCore

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Prepare the shared readiness event modules wait on (IF-003)."""
    hass.data.setdefault(DOMAIN, {"ready": asyncio.Event(), "core": None})
    websocket.async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    data = hass.data.setdefault(DOMAIN, {"ready": asyncio.Event(), "core": None})
    core = ZealCore(hass, entry)
    await core.async_setup()
    data["core"] = core
    await async_register_panel(hass)
    data["ready"].set()
    _LOGGER.info("ZEAL Core %s started (development build: no physical control)", CORE_VERSION)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    data = hass.data.get(DOMAIN, {})
    core: ZealCore | None = data.get("core")
    if core is not None:
        await core.async_shutdown()
    data["core"] = None
    if "ready" in data:
        data["ready"].clear()
    async_remove_panel(hass)
    return True
