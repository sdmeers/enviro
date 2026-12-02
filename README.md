# Enviro MicroPython firmware <!-- omit in toc -->

- [About Enviro](#about-enviro)
- [Powering Enviro boards](#powering-enviro-boards)
- [Supported products](#supported-products)
- [Supported endpoints](#supported-endpoints)
- [Documentation](#documentation)
- [This fork: hardened for an always-on USB-powered station](#this-fork-hardened-for-an-always-on-usb-powered-station)

## About Enviro

Our Enviro range of boards offer a wide array of environmental sensing and data logging functionality. They are designed to be setup in location for months at a time and take regular measurements.

On top of their individual features the boards all share a common set of functions:

- on-board Pico W with RP2040 MCU and WiFi functionality
- accurate real-time clock (RTC) to maintain the time between boots
- a collection of wake event triggers (user button, RTC, external trigger)
- battery power input suitable for 1.8-5.5V input (ideal for 2x or 3x alkaline/NiMH cells or a single cell LiPo)
- reset button for frictionless debugging
- user button to trigger wake events or enter provisioning mode
- activity and warn LEDs to show current status
- Qw/ST connector to allow you to customise your sensor suite

These common features mean that the modules can run off very little power for long periods of time. During sleep (when the RTC remains active) the boards only consume a few microamps of power meaning they can last for months on a small battery pack. The modules wake up at regular intervals (or on a fixed schedule) to take a reading, store it, and go back to sleep.

As well as logging data locally Enviro boards can also use the Pico W's wireless functionality to upload the data they capture to a [supported endpoint](#supported-endpoints). Wireless communications take a lot of power so this should be done as infrequently as possible.

## Powering Enviro boards

Enviro boards are designed to run for months on a set of batteries so that you can install them wherever they can gather the best data - perhaps on that high shelf in the corner of the kitchen that you can't quite reach, under a Stevenson screen in the back garden, or tucked in the shed.

You can use 3xAA or 3xAAA (either alkaline or NiMH), a single cell LiPo battery, or a USB cable to power Enviro boards.

## Supported products

- Enviro Indoor ([store link](https://shop.pimoroni.com/products/enviro-indoor))
- Enviro Grow ([store link](https://shop.pimoroni.com/products/enviro-grow))
- Enviro Weather ([store link](https://shop.pimoroni.com/products/enviro-weather))
- Enviro Urban ([store link](https://shop.pimoroni.com/products/enviro-urban))

## Supported endpoints
- [Adafruit IO](documentation/destinations/adafruit-io.md)
- [InfluxDB](documentation/destinations/influxdb.md)
- [MQTT](documentation/destinations/mqtt.md)
- [Custom HTTP endpoint](documentation/destinations/custom-http-endpoint.md)

## Documentation

- [Quickstart guide](documentation/getting-started.md)
- [Troubleshooting your Enviro board](documentation/troubleshooting.md)
- [Upgrading firmware](documentation/upgrading-firmware.md)
- Sensor info: [Indoor](documentation/boards/enviro-indoor.md) / [Grow](documentation/boards/enviro-grow.md) / [Weather](documentation/boards/enviro-weather.md) / [Urban](documentation/boards/enviro-urban.md)

- Getting Started with Enviro ([Learn link](https://learn.pimoroni.com/article/getting-started-with-enviro))
- Enviro and InfluxDB ([Learn link](https://learn.pimoroni.com/article/enviro-and-influxdb))
- Plant Monitoring with Enviro Grow ([Learn link](https://learn.pimoroni.com/article/plant-monitoring-with-enviro-grow))


## This fork: hardened for an always-on USB-powered station

This fork runs a roof-mounted Enviro Weather on USB power, posting to a custom HTTP endpoint every 15 minutes. Changes from upstream:

- **Upload timeout:** the HTTP destination gives up after `UPLOAD_TIMEOUT_S` (20 s), keeping the reading for the next wake.
- **Deadline watchdog** (`enviro/watchdog.py`): the RP2040 hardware watchdog, fed by a timer only while the current step's deadline (Wi-Fi attempt, NTP, each upload, the wait for the next alarm) hasn't passed. Overruns or a wedged interpreter reset the board.
- **Missed-alarm guard** (`enviro/schedule.py`): the PCF85063A alarm matches hour:minute only, so an alarm set for a time that has just passed would fire 24 h later. `sleep()` sets the alarm, re-reads the clock and recalculates if needed. On USB power it resets the board if the alarm hasn't fired 90 s after it was due.
- **Safer queue:** readings are written to `.tmp` and renamed. Unreadable files go to `uploads_bad/` instead of blocking the queue.
- **Log:** Wi-Fi status is logged only when it changes. The log is about twice as long, and each boot logs why it started (`power on`, `scheduled reset`, or `watchdog or unexpected reset`, from a marker in the RTC's RAM byte).
- **Maintenance mode:** create `maintenance.txt` on the board, then reset. The next boot pauses without starting the watchdog (the flag is one-shot, and the board resets itself after 2 h).

### Working on the board over USB

Once the watchdog is running, **only use `mpremote … resume …`**. Plain `mpremote` soft-resets the board, which stops the watchdog's feeding timer, and the board then resets about 8 s later. **`install-on-device-fs` is not safe for this reason.** Use `update-device.sh` instead:

```bash
./update-device.sh                        # dry run: doesn't touch the board
./update-device.sh --apply                # maintenance mode if needed, copy, SHA-256 check, reset
./update-device.sh --apply --no-reset     # copy and check now; reset on the next quarter-hour yourself
```

Every reset takes an immediate reading, so reset at :00/:15/:30/:45 to keep readings on schedule. For longer work: `mpremote resume fs touch :maintenance.txt + resume reset`, then use `mpremote` normally, and finish with `mpremote reset`. Never kill an `mpremote mount` session part-way through: it can leave the board needing a USB power cycle.

The `phew/` submodule here is empty. The board's copy of phew is the only one, so back up the whole filesystem (`mpremote resume fs cp -r :/ <dir>`) before changing anything. Tests: `tests/host/` (`uv run --no-project --with pytest pytest tests/host`) and `tests/device/README.md` (on-board tests).
