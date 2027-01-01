"""Module settings must stay consistent with durable storage."""
import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock

from custom_components.zeal.runtime import ModuleFacade


class TestModuleSave(IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = SimpleNamespace(
            config={"schema_version": 1, "values": {"target": 43}},
            controller=object(),
            manifest=SimpleNamespace(controller_factory=Mock()),
            config_store=SimpleNamespace(async_save=AsyncMock()),
        )
        self.core = SimpleNamespace(
            registry=SimpleNamespace(modules={"demo": self.module}),
            _lock=asyncio.Lock(), audit=Mock(), async_evaluate=AsyncMock(),
        )
        self.facade = ModuleFacade(self.core, "demo")

    async def test_failed_write_then_retry(self):
        original = self.module.controller
        save = self.module.config_store.async_save
        save.side_effect = OSError("disk full")
        with self.assertRaises(OSError):
            await self.facade.async_update_config({"target": 46})
        self.assertIs(self.module.controller, original)
        self.assertEqual(self.facade.config, {"target": 43})
        self.core.audit.assert_not_called()
        self.core.async_evaluate.assert_not_awaited()

        save.side_effect = None
        await self.facade.async_update_config({"target": 46})
        self.assertEqual(self.facade.config, {"target": 46})
        self.assertEqual(save.await_args.args[0], {"schema_version": 1, "values": {"target": 46}})
        self.assertIs(self.module.controller, self.module.manifest.controller_factory.return_value)
        self.core.async_evaluate.assert_awaited_once_with("config_change")

    async def test_overlapping_updates(self):
        async def slow_save(data):
            await asyncio.sleep(0)
            self.assertNotEqual(self.module.config, data)

        self.module.config_store.async_save.side_effect = slow_save
        await asyncio.gather(
            self.facade.async_update_config({"target": 46}),
            self.facade.async_update_config({"enabled": True}),
        )
        self.assertEqual(self.facade.config, {"target": 46, "enabled": True})
