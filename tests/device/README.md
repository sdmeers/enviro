# On-device tests

These run the firmware on a real board over USB with `mpremote`. **They don't write to the
board's flash.** The firmware is served from a "staged tree" on the laptop through `mpremote mount`.

## Set up

1. Build a staged tree: a full copy of the board's filesystem (`mpremote fs cp -r :/ <dir>`) with
   this repo's changed files copied on top. Then edit the staged `config.py`:
   - set `custom_http_url` to `https://<laptop>:18443/v1/readings`;
   - blank `custom_http_username` and `custom_http_password`.

   Keep the staged tree out of synced folders, because it holds the Wi-Fi password.
2. On the laptop, start the mocks:
   - `python mock_tls.py`: HTTPS on 18443, with `GET /mode/{ok,stall,error}`. It needs `cert.pem`
     and `key.pem`, which you can make with
     `openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 2 -subj /CN=t`.
   - `python mock_ingest.py`: plain HTTP on 18090, plus a port 18091 that never replies.
3. Always use `mpremote resume …` once a test has started the watchdog. A soft reset stops the
   feeding timer, and the board then resets about 8 s later.
4. **Never kill a `mount` session part-way through.** The board can be left with Ctrl-C
   disabled, still inside the dead mount, and it then needs a USB power cycle.

## Tests

| Test | How | Expect |
| :--- | :--- | :--- |
| E1 normal cycle | `harness.py` | boot reason logged, one upload, `sleep()` reached |
| E2 backlog and damaged files | `prep_e2.py`, then `harness.py` | all good files uploaded oldest first; empty and `.tmp` files moved to `uploads_bad/` |
| E3 stalled server | mock `/mode/stall`, then `harness.py` | `OSError(110)` after about 20 s; reading kept; no watchdog reset |
| E4 NTP plus upload (two Wi-Fi connects) | delete staged `sync_time.txt`, then `harness.py` | clock synced, upload done, boot marker still `0xA5` |
| E5 maintenance mode | create staged `maintenance.txt`, then `exec "import main"` | flag consumed, logged, no watchdog |
| S1 missed alarm | `s1_cap.py` | logs "did not fire within 5s" and resets just after the slot |
| S2 normal alarm | `s2_alarm.py` | resets on the quarter-hour |
| S3 stale clock | `s3_stale.py` | logs "already passed", alarm moved to the next slot (checked in the RTC registers) |
| Watchdog fires | `t5_wdt_fire.py` (needs `mock_ingest.py`) | the board resets 20–28 s after the watchdog starts; marker `0xA5` |

`harness.py` sets `phew.remote_mount = True`, so `sleep()` exits instead of waiting for the
alarm. The wait loop is covered by S1 and S2.

Results from 2 Dec 2026 (MicroPython v1.22.2, Enviro Weather): all passed. See the commit message.
