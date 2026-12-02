import sys, time
# clean slate: stop the previous run's feed timer (the hardware watchdog keeps
# running, so the new run must start within ~8s) and forget its modules
old = sys.modules.get("enviro.watchdog")
if old is not None and old._timer is not None:
    old._timer.deinit()
for m in list(sys.modules):
    if m in ("main", "enviro", "config") or m.startswith("enviro."):
        del sys.modules[m]
import phew
phew.remote_mount = True  # make sleep() exit instead of waiting for the alarm (wait loop is tested separately)
import uos
class _OS:
    # os.statvfs() fails on an mpremote mount; main.py calls it unconditionally
    def __getattr__(self, n): return getattr(uos, n)
    def statvfs(self, p): return (4096, 4096, 212, 97, 97, 0, 0, 0, 0, 255)
sys.modules["os"] = _OS()
import os
print("HARNESS: remote_mount=%s os-wrapped=%s" % (phew.remote_mount, type(os).__name__ == "_OS"))
t0 = time.ticks_ms()
try:
    import main
    print("HARNESS: main returned without reaching sleep()")
except SystemExit:
    print("HARNESS: main reached sleep() and exited (remote mount)")
import enviro
w = enviro.watchdog
print("HARNESS: run took %d ms; watchdog running=%s; deadline remaining=%ss" % (time.ticks_diff(time.ticks_ms(), t0), w.is_running(), w.remaining_seconds()))
w.kick(1500)
print("HARNESS: deadline extended 1500s for the next test")
