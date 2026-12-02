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

print("S2: real alarm; expect reset on the quarter-hour")
enviro.sleep()
