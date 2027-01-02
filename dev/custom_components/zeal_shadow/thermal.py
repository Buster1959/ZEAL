"""Passive DHW observations. No equipment or Home Assistant dependencies."""
from collections import deque
from math import floor, isfinite
from statistics import median


# One 0.5 °C sensor step also occurs during natural cooling.
DRAW_DROP_C = 1.0


def temperature(raw, low, high):
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    return value if isfinite(value) and low <= value <= high else None


class Learner:
    """Keep independent, bounded histories by sensor availability and conditions."""

    def __init__(self, history=None):
        self.history = history or {}
        self.window = deque(maxlen=3000)
        self.until = self.last = 0
        self.status = "Waiting"
        self.profile = None
        self.hot_until = 0

    def record(self, kind, rate, duration):
        start = self.window[0][1]
        key = f"{self.profile}/{kind}/{floor(start / 5) * 5}"
        samples = self.history.setdefault(key, [])
        samples.append([round(rate, 4), round(duration / 60, 2)])
        del samples[:-60]
        self.window.clear()

    def observe(self, data):
        ts = data["ts"]
        if ts <= self.last:
            return
        tank = temperature(data.get("tank"), 1, 95)
        outside = temperature(data.get("outdoor"), -45, 60)
        room = temperature(data.get("ambient"), -10, 55)
        weather = "unknown" if outside is None else str(floor(outside / 5) * 5)
        profile = ("room" if room is not None else "tank") + "/" + weather
        if ts - self.last > 150 or self.profile != profile:
            self.window.clear()
        self.profile, self.last = profile, ts
        if tank is None:
            self.window.clear()
            self.status = "Invalid tank"
            return
        point = (ts, tank, room)
        if self.window:
            previous = self.window[-1][1]
            recent = [v for t, v, _ in reversed(self.window) if ts - t <= 300]
            if recent and max(recent) - tank >= DRAW_DROP_C:
                self.status = "Possible draw"
                self.until = ts + 1800
                self.window.clear()
                return
            if tank < previous and previous - self.window[0][1] >= 0.3:
                self.window.clear()
                self.until = ts + 1800
                self.status = "Settling or mixed"
                return
        if ts < self.until:
            self.status = "Settling"
            return
        self.window.append(point)
        start, base, _ = self.window[0]
        seconds = ts - start
        delta = tank - base
        boost = data.get("boost") == "on" or data.get("mode") == "Cylinder Boost"
        if len(self.window) > 1 and tank > previous and delta < 0:
            self.window.clear()
            self.window.append(point)
            self.status = "Transition"
            return
        if len(self.window) > 1 and tank > previous and seconds > 600 and previous - base < 0.1:
            # Do not count a long idle period as heating time.
            prior = self.window[-2]
            self.window.clear()
            self.window.extend([prior, point])
            self.status = "Transition"
            return
        if delta >= 0.3:
            self.hot_until = ts + 1800
            if seconds > 3600:
                self.window.clear()
                self.status = "Uncertain rise"
                return
            self.status = "Warming"
            if seconds >= 300 and delta >= 1 and seconds <= 3600:
                self.record("rise", delta * 3600 / seconds, seconds)
                self.window.append(point)
                self.status = "Recovery sample"
            return
        if delta <= -0.6 and seconds < 1800:
            self.status = "Boost or uncertain draw"
            self.window.clear()
            self.until = ts + 300
            return
        if boost or ts < self.hot_until:
            self.status = "Boost or settling"
            if delta < 0 or seconds >= 300:
                self.window.clear()
                self.window.append(point)
            return
        self.status = "Observing"
        if start < self.hot_until:
            self.window.clear()
            self.window.append(point)
            return
        if seconds >= 7200:
            loss = -delta * 3600 / seconds
            values = [v for _, v, _ in self.window]
            if 0 < loss <= 0.8 and max(values) <= base + 0.15 and min(values) >= tank - 0.15:
                if room is not None:
                    gap = median(v - a for _, v, a in self.window)
                    if gap <= 2:
                        self.window.clear()
                        self.status = "Uncertain differential"
                        return
                    loss /= gap
                self.record("loss", loss, seconds)
                self.status = "Cooling sample"
            else:
                self.window.clear()
                self.status = "Inconclusive"

    def summary(self, data):
        """Estimate only across observed bands with at least three samples each."""
        result = {"profile": self.profile, "bands": len(self.history)}
        tank = temperature(data.get("tank"), 1, 95)
        target = temperature(data.get("setpoint"), 1, 95)
        room = temperature(data.get("ambient"), -10, 55)
        if tank is None:
            return result
        minutes = 0
        for kind in ("loss", "rise"):
            at = tank
            while True:
                band = floor(at / 5) * 5
                samples = self.history.get(f"{self.profile}/{kind}/{band}", [])
                if at == tank:
                    result[kind + "_samples"] = len(samples)
                if len(samples) < 3:
                    break
                rate = median(s[0] for s in samples)
                if kind == "loss":
                    if room is None or tank - room > 2:
                        result["loss_c_per_hour"] = round(rate * (1 if room is None else tank-room), 3)
                    break
                if target is None or target <= tank:
                    break
                end = min(target, band + 5)
                minutes += 60 * (end - at) / rate
                if end == target:
                    result["warming_minutes"] = round(minutes, 1)
                    break
                at = end
        return result
