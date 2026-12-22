"""Test VM only. Subscribe to one snapshot topic. No plant service calls."""
import json
import time
from datetime import timedelta

from homeassistant.components import mqtt
from homeassistant.core import callback
from homeassistant.helpers.storage import Store
from .thermal import Learner
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.start import async_at_started
from custom_components.zeal_sim.shadow import compare, number

TOPIC = 'zeal/shadow/dhw/v1'


async def async_setup(hass, config):
    last = {}
    store = Store(hass, 1, 'zeal_shadow.thermal')
    learner = Learner(await store.async_load())

    @callback
    def refresh(_=None):
        state, attrs = compare(last, time.time())
        hass.states.async_set('sensor.zeal_dhw_shadow', state,
                              dict(friendly_name='ZEAL DHW shadow', **attrs))
        fresh = -5 <= time.time() - learner.last <= 150
        hass.states.async_set('sensor.zeal_dhw_learning',
                              learner.status if fresh else 'Stale',
                              learner.summary(last) if fresh else {})
        for field in ('reference', 'setpoint', 'tank', 'delta'):
            value = attrs.get(field)
            hass.states.async_set('sensor.zeal_shadow_' + field,
                                  value if value is not None else 'unavailable',
                                  {'friendly_name': 'ZEAL shadow ' + field,
                                   'unit_of_measurement': '°C'})

    @callback
    def receive(msg):
        if msg.retain or len(msg.payload) > 2048:
            return
        try:
            data = json.loads(msg.payload)
        except (TypeError, ValueError):
            return
        if not isinstance(data, dict) or not all(isinstance(v, str) and len(v)<100
                for k, v in data.items() if k != 'ts'):
            return
        ts = number(data.get('ts'))
        if ts is None or ts <= last.get('ts', 0) or not -5 <= time.time()-ts <= 150:
            return
        learner.observe(dict(data, ts=ts))
        if learner.status in ('Recovery sample', 'Cooling sample'):
            store.async_delay_save(lambda: learner.history, 10)
        last.clear()
        last.update(data, ts=ts)
        refresh()

    async def start(_):
        refresh()
        async_track_time_interval(hass, refresh, timedelta(seconds=15))
        await mqtt.async_subscribe(hass, TOPIC, receive, qos=0)

    async_at_started(hass, start)
    return True
