import pytest
from conftest import load


@pytest.fixture
def wd(fake_machine, clock):
    mod = load("enviro/watchdog.py", "enviro_watchdog")
    return mod, fake_machine, clock


def run_for(clock, timer, seconds):
    for _ in range(seconds):
        clock.ms += 1000
        timer.cb(timer)


def test_feeds_until_deadline_then_stops(wd):
    w, m, clock = wd
    w.start(10)
    wdt = m.WDT.instances[-1]
    assert wdt.timeout == w.WDT_TIMEOUT_MS <= 8388
    run_for(clock, w._timer, 9)
    assert wdt.feeds == 9
    run_for(clock, w._timer, 20)  # deadline passed: no more feeding -> hardware resets
    assert wdt.feeds == 9


def test_kick_extends_and_replaces(wd):
    w, m, clock = wd
    w.start(5)
    wdt = m.WDT.instances[-1]
    run_for(clock, w._timer, 4)
    w.kick(30)  # feeds once immediately
    run_for(clock, w._timer, 29)
    assert wdt.feeds == 4 + 1 + 29
    run_for(clock, w._timer, 5)
    assert wdt.feeds == 34
    assert w.remaining_seconds() < 0


def test_start_twice_keeps_one_hardware_watchdog(wd):
    w, m, _ = wd
    w.start(5)
    w.start(5)
    assert len([i for i in m.WDT.instances]) == 1


def test_kick_before_start_is_harmless(wd):
    w, _, _ = wd
    w.kick(5)
    assert not w.is_running()


def test_describe_boot(wd):
    w, m, _ = wd
    assert w.describe_boot(m.PWRON_RESET, 0) == "power on"
    assert w.describe_boot(m.WDT_RESET, w.MARK_CLEAN) == "scheduled reset"
    assert "watchdog" in w.describe_boot(m.WDT_RESET, w.MARK_RUNNING)
    assert "unknown" in w.describe_boot(m.WDT_RESET, 0)
    assert "unreadable" in w.describe_boot(m.WDT_RESET, None)


def test_boot_reason_reads_then_marks_running(wd):
    w, m, _ = wd

    class I2C:
        def __init__(self, ram):
            self.ram = ram

        def readfrom_mem(self, addr, reg, n):
            assert (addr, reg, n) == (0x51, 0x03, 1)
            return bytes([self.ram])

        def writeto_mem(self, addr, reg, data):
            assert (addr, reg) == (0x51, 0x03)
            self.ram = data[0]

    i2c = I2C(w.MARK_CLEAN)
    m.cause = m.WDT_RESET
    assert w.boot_reason(i2c) == "scheduled reset"
    assert i2c.ram == w.MARK_RUNNING
    assert "watchdog" in w.boot_reason(i2c)  # no clean reset in between
    w.mark_clean_reset(i2c)
    assert i2c.ram == w.MARK_CLEAN


def test_kick_feeds_immediately_once_running(wd):
    w, m, _ = wd
    w.start(5)
    wdt = m.WDT.instances[-1]
    before = wdt.feeds
    w.kick(30)
    assert wdt.feeds == before + 1
