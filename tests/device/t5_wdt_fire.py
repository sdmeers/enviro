# Watchdog must-fire test. Run from the staged firmware tree:
#   mpremote resume mount <staged tree> run tests/device/t5_wdt_fire.py
# with tests/device/mock_ingest.py running on MOCK_HOST (its port 18091 accepts
# connections and never sends anything). Expect the board to reset ~20-28s after
# "starting watchdog", and the next boot of the new firmware to log
# "watchdog or unexpected reset".
MOCK_HOST = "192.168.1.2"  # placeholder: the laptop running mock_ingest.py

import socket
import sys
import time

import network

old = sys.modules.get("enviro.watchdog")
if old is not None and old._timer is not None:
    old._timer.deinit()  # a feeder left by an earlier test must not mask this one
for m in list(sys.modules):
    if m in ("main", "enviro", "config") or m.startswith("enviro."):
        del sys.modules[m]

import config
import enviro

wl = network.WLAN(network.STA_IF)
wl.active(True)
wl.connect(config.wifi_ssid, config.wifi_password)
t0 = time.ticks_ms()
while wl.status() != 3 and time.ticks_diff(time.ticks_ms(), t0) < 30000:
    time.sleep_ms(200)
print("boot reason (for the record):", enviro.watchdog.boot_reason(enviro.i2c))
print("starting watchdog with a 20s deadline")
enviro.watchdog.start(20)
s = socket.socket()
s.connect(socket.getaddrinfo(MOCK_HOST, 18091)[0][-1])
print("blocking in recv() with no timeout (the 1 Dec failure mode)")
s.recv(10)
print("ERROR: recv returned - should never get here")
