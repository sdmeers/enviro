import sys, time
old = sys.modules.get("enviro.watchdog")
if old is not None and old._timer is not None:
    old._timer.deinit()
for m in list(sys.modules):
    if m in ("main", "enviro", "config") or m.startswith("enviro."):
        del sys.modules[m]
import phew
phew.remote_mount = False  # exercise the real usb-power wait loop
import enviro
enviro.watchdog.start(600)
class Wrap:
    def __init__(s, r): s.r = r
    def __getattr__(s, n): return getattr(s.r, n)

dt = enviro.rtc.datetime()
enviro.rtc.set_alarm(0, dt[4], (dt[3] + 1) % 24)  # park the real alarm an hour away
class NoAlarm(Wrap):
    def set_alarm(s, *a): pass                     # ...and stop sleep() moving it
enviro.rtc = NoAlarm(enviro.rtc)
enviro.ALARM_GRACE_S = 5
print("S1: alarm cannot fire; expect the cap to log and reset ~5s after the next slot")
enviro.sleep()
