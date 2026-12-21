"""Validate persisted Core state without replaying equipment commands."""
from datetime import datetime, time, timezone
import logging
from math import isfinite

_LOGGER = logging.getLogger(__name__)


async def load_state(store, label):
    """Distinguish first use from a failed read or a malformed state."""
    try:
        data = await store.async_load()
    except Exception:
        _LOGGER.exception("Unable to load ZEAL %s", label)
        return {}, True
    if data is None:
        return {}, False
    if not isinstance(data, dict):
        _LOGGER.warning("Invalid ZEAL %s", label)
        return {}, True
    return data, False


def valid_tariff(data):
    try:
        if not isinstance(data, dict) or not isinstance(data.get("windows"), list):
            return False
        prices = [data["standard_price"]]
        for window in data["windows"]:
            for key in ("start", "end"):
                if time.fromisoformat(window[key]).tzinfo is not None:
                    return False
            prices.append(window["price"])
        return all(type(p) in (float, int) and isfinite(p) for p in prices)
    except (TypeError, ValueError, KeyError, OverflowError):
        return False


def current_runtime(data, now):
    """Keep unrelated module state and unexpired, timezone-aware overrides."""
    if "overrides" not in data:
        return dict(data)
    active = {}
    overrides = data["overrides"]
    if isinstance(overrides, dict):
        for target, item in overrides.items():
            if not isinstance(target, str) or not target or not isinstance(item, dict):
                continue
            try:
                deadline = datetime.fromisoformat(item["valid_until"])
                if deadline.tzinfo and deadline.astimezone(timezone.utc) > now.astimezone(timezone.utc):
                    active[target] = item
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
    return {**data, "overrides": active}
