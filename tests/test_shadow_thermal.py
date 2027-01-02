"""Run standalone with unittest, without installing HA."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

spec = spec_from_file_location("thermal", Path(__file__).resolve().parents[1] /
                               "dev/custom_components/zeal_shadow/thermal.py")
thermal = module_from_spec(spec)
spec.loader.exec_module(thermal)


class ThermalTests(unittest.TestCase):
    def setUp(self):
        self.model = thermal.Learner()

    def feed(self, minute, tank, **kwargs):
        row = dict(ts=10000 + 60 * minute, tank=str(tank), **kwargs)
        self.model.observe(row)
        return self.model.summary(row)

    def test_boost_and_weather(self):
        for i in range(31):
            self.feed(i, 40 + i / 10, boost="on", outdoor="-6")
        self.assertEqual(self.model.history["tank/-10/rise/40"], [[6, 10]] * 3)
        self.model = thermal.Learner(self.model.history)
        self.assertEqual(self.feed(40, 41, outdoor="-6", setpoint="44")["warming_minutes"], 30)
        self.assertNotIn("warming_minutes", self.feed(41, 41, outdoor="6", setpoint="44"))
        self.assertNotIn("warming_minutes", self.feed(42, 41, outdoor="-6", setpoint="48"))

    def test_room_and_basic(self):
        for i in range(3 * 121):
            summary = self.feed(i, 49 - i / 200, ambient="19")
        self.assertAlmostEqual(summary["loss_c_per_hour"], 0.3, delta=0.02)
        for i in range(121):
            self.feed(400+i, 49 - i / 200)
        self.assertEqual(self.model.history["tank/unknown/loss/45"], [[0.3, 120]])
        self.assertEqual(len(self.model.history), 2)

    def test_idle_before_heat(self):
        for i in range(61):
            self.feed(i, 40)
        for i in range(1, 11):
            self.feed(60+i, 40+i/10)
        self.assertEqual(self.model.history["tank/unknown/rise/40"], [[6, 10]])

    def test_settling_then_cooling(self):
        for i in range(11):
            self.feed(i, 40 + i/10)
        for i in range(1, 152):
            self.feed(10+i, 41 - i/200)
        self.assertEqual(self.model.history["tank/unknown/loss/40"], [[0.3, 120]])

    def test_half_degree_steps_allow_natural_cooling(self):
        for minute in range(121):
            self.feed(minute, 49.0 if minute < 90 else 48.5)
        self.assertEqual(self.model.history["tank/unknown/loss/45"], [[0.25, 120]])

    def test_two_half_degree_drops_in_five_minutes_flag_draw(self):
        for minute in range(121):
            tank = 49.0 if minute < 100 else 48.5 if minute < 103 else 48.0
            self.feed(minute, tank)
            if minute == 103:
                self.assertEqual(self.model.status, "Possible draw")
        self.assertFalse(self.model.history)

    def test_draw(self):
        for i in range(121):
            self.feed(i, 49 if i < 100 else 47)
            if i == 100:
                self.assertEqual(self.model.status, "Possible draw")
        self.assertFalse(self.model.history)

    def test_boost_is_not_proof(self):
        for i in range(130):
            self.feed(i, 49 - i / 200, boost="on")
        self.assertFalse(self.model.history)

    def test_bad_readings_and_gaps(self):
        self.feed(0, 40)
        self.feed(0, 50)
        self.feed(10, 45)
        self.feed(11, "nan")
        self.assertFalse(self.model.window)
        self.assertFalse(self.model.history)


if __name__ == "__main__":
    unittest.main()
