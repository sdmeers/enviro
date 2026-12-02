# deadline watchdog
# ===========================================================================
# the rp2040 hardware watchdog resets the board if it isn't fed for
# WDT_TIMEOUT_MS. a (soft) timer feeds it every second, but only while the
# current deadline is in the future. each long-running step sets a fresh
# deadline sized for that step with kick(). if a step overruns (e.g. a network
# call that never returns) the feeding stops and the board resets ~8s later.
# if the interpreter wedges completely the timer can't run either, so the
# board resets in that case too.
#
# once started the hardware watchdog cannot be stopped. a soft reset (e.g.
# mpremote without "resume") stops the timer, so the board then resets ~8s
# later. see maintenance mode in main.py for working on the board over USB.
#
# a byte of battery-backed RAM in the PCF85063A RTC records whether the last
# run ended with a deliberate reset, so the next boot can log why it started.

import time

import machine

WDT_TIMEOUT_MS = 8000   # rp2040 maximum is 8388ms
FEED_PERIOD_MS = 1000

RTC_I2C_ADDRESS = 0x51
RTC_RAM_REGISTER = 0x03  # PCF85063A "RAM_byte" register
MARK_RUNNING = 0xA5      # set at boot
MARK_CLEAN = 0x5A        # set just before a deliberate machine.reset()

_wdt = None
_timer = None
_deadline = None


def _feed(_t):
  if _wdt is not None and _deadline is not None and time.ticks_diff(_deadline, time.ticks_ms()) > 0:
    _wdt.feed()


def start(seconds):
  # start the hardware watchdog with an initial deadline
  global _wdt, _timer
  kick(seconds)
  if _wdt is None:
    _wdt = machine.WDT(timeout=WDT_TIMEOUT_MS)
    _timer = machine.Timer(-1)
    _timer.init(period=FEED_PERIOD_MS, mode=machine.Timer.PERIODIC, callback=_feed)


def kick(seconds):
  # (re)set the deadline to `seconds` from now. it replaces the current
  # deadline, so size it for the step that is about to start. feeding here too
  # gives the step a full WDT_TIMEOUT_MS before the timer's next feed (a TLS
  # handshake blocks the timer for ~3.7s on this board)
  global _deadline
  _deadline = time.ticks_add(time.ticks_ms(), int(seconds * 1000))
  if _wdt is not None:
    _wdt.feed()


def is_running():
  return _wdt is not None


def remaining_seconds():
  if _deadline is None:
    return None
  return time.ticks_diff(_deadline, time.ticks_ms()) // 1000


# boot marker
# ---------------------------------------------------------------------------
def _read_marker(i2c):
  return i2c.readfrom_mem(RTC_I2C_ADDRESS, RTC_RAM_REGISTER, 1)[0]


def _write_marker(i2c, value):
  i2c.writeto_mem(RTC_I2C_ADDRESS, RTC_RAM_REGISTER, bytes([value]))


def mark_running(i2c):
  _write_marker(i2c, MARK_RUNNING)


def mark_clean_reset(i2c):
  _write_marker(i2c, MARK_CLEAN)


def describe_boot(reset_cause, marker):
  # pure: explain why this boot happened from machine.reset_cause() and the
  # marker left by the previous run. on the rp2040 machine.reset() also
  # reports WDT_RESET, so the marker is what tells the two apart.
  if reset_cause == machine.PWRON_RESET:
    return "power on"
  if marker == MARK_CLEAN:
    return "scheduled reset"
  if marker == MARK_RUNNING:
    return "watchdog or unexpected reset (previous run did not finish)"
  if marker is None:
    return f"unknown (reset cause {reset_cause}, boot marker unreadable)"
  return f"unknown (reset cause {reset_cause}, marker 0x{marker:02x})"


def boot_reason(i2c):
  # read why we booted, then mark this run as in progress
  try:
    marker = _read_marker(i2c)
  except OSError:
    marker = None  # i2c error: still start, and say we couldn't tell
  reason = describe_boot(machine.reset_cause(), marker)
  mark_running(i2c)
  return reason
