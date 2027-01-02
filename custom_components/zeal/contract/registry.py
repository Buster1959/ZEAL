"""Module registration API (ZEAL-020 IF-003).

Modules call :func:`async_register_module` from their ``async_setup_entry``.
Core must already be loaded (manifest ``"dependencies": ["zeal"]``) and have a
configured entry; otherwise :class:`CoreUnavailable` is raised and the module
must stay inactive (MC-002).
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from .types import ModuleManifest

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

DOMAIN = "zeal"
CORE_READY_TIMEOUT = 60.0


class ZealContractError(Exception):
    """Base class for contract errors."""


class CoreUnavailable(ZealContractError):
    """ZEAL Core is not installed, not configured or not ready."""


class IncompatibleContract(ZealContractError):
    """The module's supported contract versions are not compatible with Core."""


class RegistrationRejected(ZealContractError):
    """Core rejected the manifest (duplicate ID, unknown safety rule, invalid view...)."""


WsHandler = Callable[[Any, dict[str, Any]], Awaitable[Any]]


class ModuleHandle(Protocol):
    """Returned by Core after successful registration."""

    module_id: str
    contract_version: str

    async def async_unregister(self, reason: str) -> None: ...

    async def async_register_static_path(self, directory: Path) -> str:
        """Serve ``directory`` at /zeal_static/<module_id>/ and return that URL."""
        ...

    def register_ws_command(
        self, name: str, schema: dict, handler: WsHandler, *, admin: bool = False
    ) -> None:
        """Expose ``zeal/<module_id>/<name>`` with Core-enforced permissions."""
        ...

    def add_virtual_equipment(self, equipment_id: str, kind: str, **params: Any) -> None:
        """Simulation-only equipment owned by this module (IF-012)."""
        ...

    async def async_request_evaluation(self, trigger: str = "module") -> None: ...


async def async_get_core(hass: "HomeAssistant", timeout: float = CORE_READY_TIMEOUT):
    """Return the running Core, waiting briefly for it to finish starting."""
    data = hass.data.get(DOMAIN)
    if not data:
        raise CoreUnavailable("ZEAL Core is not installed or not loaded")
    if data.get("core") is not None:
        return data["core"]
    if not hass.config_entries.async_entries(DOMAIN):
        # Installed but never set up: fail immediately rather than waiting.
        raise CoreUnavailable("ZEAL Core is installed but not set up; add the ZEAL integration first")
    ready: asyncio.Event = data["ready"]
    try:
        await asyncio.wait_for(ready.wait(), timeout)
    except TimeoutError as err:
        raise CoreUnavailable("ZEAL Core is installed but not configured or not ready") from err
    return data["core"]


async def async_register_module(hass: "HomeAssistant", manifest: ModuleManifest) -> ModuleHandle:
    """Register a module with Core. Raises a :class:`ZealContractError` on failure."""
    core = await async_get_core(hass)
    return await core.registry.async_register(manifest)
