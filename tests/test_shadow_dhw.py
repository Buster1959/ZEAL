from custom_components.zeal_sim.shadow import compare


def test_shadow_health():
    t = 1797955800
    data = dict(ts=t, mean='10', outdoor='7', setpoint='43', tank='45', boost='off', mode='Manual')
    assert compare(data, t)[0] == 'Match'
    assert compare(data, t+151) == ('Stale', {})
    assert compare(data, t-60) == ('Stale', {})
    assert compare(dict(data, setpoint='unknown'), t)[0] == 'Missing input'
    assert compare(dict(data, setpoint='41'), t)[1]['delta'] == -2
    assert compare(dict(data, mean='unknown'), t)[1]['source'] == 'Outdoor fallback'
    assert compare(dict(data, mean='unknown',outdoor='nan'), t)[0] == 'Missing input'


async def test_outdoor_warning_lifecycle(hass, monkeypatch):
    import json
    import time
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, Mock
    from custom_components import zeal_shadow as shadow

    subscribe = AsyncMock()
    create, dismiss = Mock(), Mock()
    monkeypatch.setattr(shadow.mqtt, 'async_subscribe', subscribe)
    monkeypatch.setattr(shadow.persistent_notification, 'async_create', create)
    monkeypatch.setattr(shadow.persistent_notification, 'async_dismiss', dismiss)
    starts, ticks = [], []
    monkeypatch.setattr(shadow, 'async_at_started', lambda h, f: starts.append(f))
    monkeypatch.setattr(shadow, 'async_track_time_interval', lambda h, f, d: ticks.append(f))
    await shadow.async_setup(hass, {})
    await starts[0](None)
    receive = subscribe.call_args.args[2]
    now = time.time()
    monkeypatch.setattr(shadow, 'time', SimpleNamespace(time=lambda: now))

    def send(mean, outdoor='0'):
        nonlocal now
        now += 1
        payload = json.dumps(dict(ts=now, mean=mean, outdoor=outdoor, tank='45',
                                  setpoint='44', mode='Manual', boost='off'))
        receive(SimpleNamespace(retain=False, payload=payload))
        return hass.states.get('sensor.zeal_dhw_shadow').attributes

    assert 'outdoor_warning' not in send('0')
    create.assert_not_called()
    assert 'current outdoor' in send('unknown')['outdoor_warning']
    send('unavailable', '4')
    ticks[0]()
    create.assert_called_once()
    assert '10 °C' in send('nan', 'unknown')['outdoor_warning']
    assert create.call_count == 2
    assert all(c.kwargs['notification_id'] == shadow.WARNING_ID for c in create.call_args_list)
    now += 151
    ticks[0]()
    assert 'outdoor_warning' in hass.states.get('sensor.zeal_dhw_shadow').attributes
    dismiss.assert_not_called()
    assert 'outdoor_warning' not in send('-2')
    ticks[0]()
    dismiss.assert_called_once_with(hass, shadow.WARNING_ID)
