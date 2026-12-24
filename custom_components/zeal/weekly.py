"""Local weekly profiles. No Home Assistant or equipment dependencies."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
import re


def _temperature(value, bounds):
    if type(value) not in (int, float) or not bounds[0] <= value <= bounds[1]:
        raise ValueError(f"Choose a temperature between {bounds[0]} and {bounds[1]} °C.")
    return value


def validate(profile, bounds):
    """Return a canonical copy. Empty days inherit the last scheduled value."""
    if not isinstance(profile, dict) or type(profile.get("enabled")) is not bool:
        raise ValueError("Choose whether to enable this profile.")
    days = profile.get("days")
    if not isinstance(days, list) or len(days) != 7:
        raise ValueError("Supply all seven days, starting with Monday.")
    week = []
    for rows in days:
        if not isinstance(rows, list) or len(rows) > 288:
            raise ValueError("Invalid day. Use at most one entry per five-minute slot.")
        slots = {}
        for row in rows:
            at = row.get("at") if isinstance(row, dict) else None
            if not isinstance(at, str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5][05]", at, re.ASCII):
                raise ValueError("Select a five-minute interval.")
            if at in slots:
                raise ValueError(f"Duplicate time {at}. Choose different times for this day.")
            slots[at] = _temperature(row.get("value"), bounds)
        week.append([dict(at=k, value=v) for k, v in sorted(slots.items())])
    if profile["enabled"] and not any(week):
        raise ValueError("Add a transition before enabling the schedule.")
    return dict(enabled=profile["enabled"], days=week)


def _instant(day, at, zone):
    # Apply repeated slots once. Shift skipped slots to the first valid minute.
    local = datetime.combine(day, time.fromisoformat(at))
    while True:
        stamp = local.replace(tzinfo=zone, fold=0).timestamp()
        if datetime.fromtimestamp(stamp, zone).replace(tzinfo=None) == local:
            return stamp
        local += timedelta(minutes=1)


def evaluate(profile, now, zone):
    """Resolve from absolute time, including after downtime or a clock change."""
    if not profile or not profile["enabled"]:
        return {}
    tz = ZoneInfo(zone)
    today = datetime.fromtimestamp(now, tz).date()
    active = upcoming = None
    for offset in range(-7, 8):
        day = today + timedelta(days=offset)
        for row in profile["days"][day.weekday()]:
            stamp = _instant(day, row["at"], tz)
            if stamp <= now:
                active = row["value"]
            elif upcoming is None or stamp == upcoming["at"]:
                upcoming = dict(at=stamp, value=row["value"])
            else:
                return dict(value=active, next=upcoming)
    return dict(value=active, next=upcoming)


def change_profile(plan, request, targets):
    target = request.get("target")
    if not isinstance(target, str) or target not in targets:
        raise ValueError("Choose an available schedule target.")
    profiles = dict(plan.get("profiles", {}))
    profiles[target] = validate(request.get("profile"), targets[target])
    return dict(plan, profiles=profiles, revision=plan.get("revision", 0) + 1)
