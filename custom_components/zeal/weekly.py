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
    selections = dict(plan.get("selections", {}))
    if not profiles[target]["enabled"]:
        selections.pop(target, None)
    return dict(plan, profiles=profiles, selections=selections, revision=plan.get("revision", 0) + 1)


def temporary(plan, request, now, zone, targets):
    """Store one temporary selection per kind and target, without copying the week."""
    target = request.get("target")
    kind = request.get("kind")
    if not isinstance(target, str) or target not in targets:
        raise ValueError("Choose an installed target.")
    if kind not in ("home", "wfh", "manual"):
        raise ValueError("Choose Home Day, working from home or manual override.")
    selections = dict(plan.get("selections", {}))
    rows = {k: v for k, v in selections.get(target, {}).items() if v["end"] > now}
    if request.get("cancel") is True:
        rows.pop(kind, None)
    else:
        profile = validate(plan.get("profiles", {}).get(target), targets[target])
        if not profile["enabled"]:
            raise ValueError("Enable and save the weekly schedule first.")
        tz = ZoneInfo(zone)
        day = datetime.fromtimestamp(now, tz).date()
        start = now
        if kind == "manual":
            duration = request.get("duration")
            if duration == "next":
                end = evaluate(profile, now, zone)["next"]["at"]
            elif type(duration) is int and duration in (1, 2, 4):
                end = now + duration * 3600
            else:
                raise ValueError("Select 1, 2, 4 hours or the next weekly change.")
            source = "fixed"
        else:
            if request.get("tomorrow") is True:
                day += timedelta(days=1)
                start = _instant(day, "00:00", tz)
            end = _instant(day + timedelta(days=1), "00:00", tz)
            if kind == "wfh":
                from .schedule import slot
                end = slot(f"{day}T{request.get('until', '18:00')}", zone)
                if end <= start:
                    raise ValueError("Choose a future WFH end time.")
            source = request.get("source", "sunday" if kind == "home" else "normal")
        if source not in ("sunday", "saturday", "normal", "fixed"):
            raise ValueError("Choose a supported schedule source.")
        row = dict(start=start, end=end, source=source)
        if source == "fixed":
            row["value"] = _temperature(request.get("value"), targets[target])
        rows[kind] = row
    selections[target] = rows
    return dict(plan, selections=selections, revision=plan.get("revision", 0) + 1)


def _effective(profile, selections, now, zone):
    base = evaluate(profile, now, zone)
    if not base:
        return {}
    tz = ZoneInfo(zone)
    today = datetime.fromtimestamp(now, tz).date()
    for kind in ("manual", "wfh", "home"):
        row = selections.get(kind)
        if not row or not row["start"] <= now < row["end"]:
            continue
        source = row["source"]
        if source == "fixed":
            state = dict(value=row["value"], next=None)
        elif source == "normal":
            state = base
        else:
            # Map the referenced weekday to today. Inherit its previous evening
            # before the first transition, even if the referenced day is empty.
            shift = (6 if source == "sunday" else 5) - today.weekday()
            days = profile["days"]
            state = evaluate(dict(profile, days=days[shift:] + days[:shift]), now, zone)
        return dict(state, reason=kind, source=source, until=row["end"])
    return base


def resolve(profile, selections, now, zone):
    state = _effective(profile, selections, now, zone)
    if not state:
        return {}
    boundaries = [v[k] for v in selections.values() for k in ("start", "end") if v[k] > now]
    if state["next"]:
        boundaries.append(state["next"]["at"])
    for stamp in sorted(set(boundaries)):
        following = _effective(profile, selections, stamp, zone)
        if stamp == (state["next"] or {}).get("at") or any(
                following.get(k) != state.get(k) for k in ("reason", "value", "source")):
            state["next"] = dict(at=stamp, value=following["value"])
            break
    return state
