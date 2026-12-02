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

class Stale(Wrap):
    first = [True]
    def datetime(s, *a):
        d = s.r.datetime(*a)
        if s.first[0] and not a:
            s.first[0] = False
            # pretend the clock was read 15 minutes earlier: the computed alarm has then already passed
            m = d[4] - 15; h = d[3]
            if m < 0: m += 60; h = (h - 1) % 24
            return (d[0], d[1], d[2], h, m, d[5], d[6])
        return d
enviro.rtc = Stale(enviro.rtc)
h, m = enviro.set_next_alarm()
real = enviro.rtc.r.datetime()
bcd = lambda b: (b >> 4) * 10 + (b & 15)
regs = enviro.i2c.readfrom_mem(0x51, 0x0B, 3)
print("S3: now %02d:%02d:%02d -> set_next_alarm returned %02d:%02d; rtc alarm registers min=%02d hour=%02d (enabled bits clear: %s)" % (real[3], real[4], real[5], h, m, bcd(regs[1] & 0x7F), bcd(regs[2] & 0x3F), (regs[1] & 0x80) == 0 and (regs[2] & 0x80) == 0))
print("S3: expected next slot", enviro.schedule.next_alarm(real[3], real[4], real[5], 15))
enviro.watchdog.kick(1500)
