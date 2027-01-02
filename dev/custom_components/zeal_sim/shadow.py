"""Compare a timestamped production reading with the owner's reference schedule."""
from datetime import datetime
from math import isfinite
from zoneinfo import ZoneInfo

from .controller import baseline_target


def number(value):
    try:
        n = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return n if isfinite(n) else None


def compare(data, now):
    ts = number(data.get('ts'))
    if ts is None or not -5 <= now - ts <= 150:
        return 'Stale', {}
    local = datetime.fromtimestamp(ts, ZoneInfo('Europe/London'))
    mean, outdoor, actual, tank = (number(data.get(k)) for k in ('mean','outdoor','setpoint','tank'))
    target = baseline_target(local, mean, outdoor)
    source = '7-day mean' if mean is not None else 'Outdoor fallback' if outdoor is not None else '10 °C default'
    delta = None if actual is None else round(actual - target, 2)
    attrs = dict(timestamp=local.isoformat(), reference=target, setpoint=actual, delta=delta,
                 tank=tank, mean=mean, outdoor=outdoor, source=source,
                 mode=data.get('mode'), boost=data.get('boost'))
    if (actual is None or tank is None or mean is None and outdoor is None
            or data.get('boost') not in ('on','off') or data.get('mode') in (None,'unknown','unavailable')):
        return 'Missing input', attrs
    return ('Match' if delta == 0 else 'Difference'), attrs
