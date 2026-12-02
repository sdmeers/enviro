"""Host (CPython) tests for the pure parts of the firmware.

MicroPython-only modules are replaced with small fakes so the files under
enviro/ can be imported unchanged. On-device tests live in tests/device/.
"""
import importlib.util
import sys
import types
from pathlib import Path
from typing import ClassVar

import pytest

ROOT = Path(__file__).resolve().parents[2]


class FakeClock:
    def __init__(self):
        self.ms = 0

    def ticks_ms(self):
        return self.ms

    def ticks_add(self, a, b):
        return a + b

    def ticks_diff(self, a, b):
        return a - b


def load(relpath, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def clock(monkeypatch):
    c = FakeClock()
    import time

    for n in ("ticks_ms", "ticks_add", "ticks_diff"):
        monkeypatch.setattr(time, n, getattr(c, n), raising=False)
    return c


@pytest.fixture
def fake_machine(monkeypatch):
    m = types.ModuleType("machine")
    m.PWRON_RESET, m.WDT_RESET = 1, 3
    m.cause = 3
    m.reset_cause = lambda: m.cause

    class WDT:
        instances: ClassVar[list] = []

        def __init__(self, timeout):
            self.timeout, self.feeds = timeout, 0
            WDT.instances.append(self)

        def feed(self):
            self.feeds += 1

    class Timer:
        PERIODIC = 1

        def __init__(self, _id):
            self.cb = None

        def init(self, period, mode, callback):
            self.period, self.cb = period, callback

    m.WDT, m.Timer = WDT, Timer
    monkeypatch.setitem(sys.modules, "machine", m)
    return m
