"""Simulation reset applies only to the requesting module's virtual cylinder."""
import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

import voluptuous as vol

from custom_components.zeal.gateway import VirtualWaterHeater
from custom_components.zeal.runtime import ModuleFacade


class TestSimulationReset(IsolatedAsyncioTestCase):
    async def test_reset_clears_session_and_preserves_model(self):
        equipment = VirtualWaterHeater("sim.water_heater", "sim", temperature=33,
                                       target_temperature=52, charging=True,
                                       charge_until=52, charge_kw=7, energy_kwh=2)
        equipment.draws.append((None, 3))
        foreign = VirtualWaterHeater("other", "other", temperature=28)
        core = SimpleNamespace(
            _lock=asyncio.Lock(),
            gateway=SimpleNamespace(virtual={equipment.equipment_id: equipment, "other": foreign}),
            async_evaluate=AsyncMock(),
        )
        facade = ModuleFacade(core, "sim")
        with self.assertRaises(vol.Invalid):
            await facade.async_reset_simulation("other")
        await facade.async_reset_simulation(equipment.equipment_id)
        self.assertEqual(equipment.reported(), {"temperature": 45.0, "target_temperature": 45.0,
                                                "charging": False, "energy_kwh": 0.0})
        self.assertEqual(equipment.charge_kw, 7)
        self.assertIsNone(equipment.charge_until)
        self.assertFalse(equipment.draws)
        self.assertEqual(foreign.temperature, 28)
        core.async_evaluate.assert_awaited_once_with("simulation_reset")
