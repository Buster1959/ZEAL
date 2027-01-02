"""Shared site schedule. Never calls a physical device."""
from datetime import datetime
from zoneinfo import ZoneInfo
from uuid import uuid4


def slot(value, zone):
    try:
        dt = datetime.strptime(value, '%Y-%m-%dT%H:%M')
    except (ValueError, TypeError):
        raise ValueError('Select a date and time.') from None
    if dt.minute % 5:
        raise ValueError('Select a five-minute interval.')
    local = dt.replace(tzinfo=ZoneInfo(zone))
    if local.utcoffset() != local.replace(fold=1).utcoffset():
        raise ValueError('This time is skipped or repeated by the clock change. Select another time.')
    return local.timestamp()


def current(plan, now):
    for row in plan.get('holidays', []):
        if row['start'] <= now < row['end']:
            return row
    return None


def update(plan, request, now, zone, targets=None):
    rows = [r for r in plan.get('holidays', []) if r['end'] > now]
    boost = plan.get('boost_until', 0)
    action = request.get('action')
    key = request.get('key')
    old = next((r for r in rows if r['key'] == key), None)
    if request.get('revision', 0) != plan.get('revision', 0):
        raise ValueError('Schedule changed elsewhere. Reload before saving.')
    if action == "temporary":
        from .weekly import temporary
        return temporary(plan, request, now, zone, targets or {})
    if action == "weekly":
        from .weekly import change_profile
        return change_profile(plan, request, targets or {})
    if action in ('boost', 'cancel_boost'):
        if action == 'boost' and current(plan, now):
            raise ValueError('End Holiday mode before boosting the cylinder.')
        boost = min([now+3600]+[r['start'] for r in rows]) if action == "boost" else now
    elif action in ('save', 'remove'):
        if (key or action == 'remove') and not old:
            raise ValueError('Holiday no longer available. Reload the schedule.')
        if old:
            rows.remove(old)
        if action == 'save':
            start = now if request.get('now') is True else slot(request.get('start'), zone)
            if old and old['start'] <= now:
                start = old['start']
            elif start < now:
                raise ValueError('Choose a future departure or Start now.')
            end = slot(request.get('end'), zone)
            if end <= max(start, now):
                raise ValueError('Return must be after departure and in the future.')
            if any(r['start'] < end and start < r['end'] for r in rows):
                raise ValueError('This holiday overlaps another holiday.')
            floor = request.get('floor')
            if type(floor) not in (float, int) or not 5 <= floor <= 25:
                raise ValueError('Select a simulated heating minimum from 5 to 25 °C.')
            rows.append(dict(key=key or uuid4().hex, start=start, end=end, floor=floor))
            if start < boost:
                boost = start
    else:
        raise ValueError('Unknown schedule action.')
    return dict(plan, holidays=sorted(rows, key=lambda r:r['start']), boost_until=boost,
                revision=plan.get('revision', 0)+1)
