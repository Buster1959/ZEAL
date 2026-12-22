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
