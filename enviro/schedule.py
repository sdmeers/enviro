# pure alarm-time arithmetic (no hardware imports, so it can be tested on a
# laptop as well as on the board)
# ===========================================================================

SECONDS_PER_DAY = 24 * 60 * 60


def next_alarm(hour, minute, second, reading_frequency, time_override=None):
  # returns (hour, minute) of the next wake-up, matching the original logic:
  # the next multiple of reading_frequency, or now + time_override minutes
  if time_override is not None:
    minute += time_override
  else:
    # if the time is very close to the end of the minute, advance to the next
    # minute so the alarm isn't set for a moment that is about to pass
    if second > 55:
      minute += 1
    minute = (minute // reading_frequency) * reading_frequency
    minute += reading_frequency

  while minute >= 60:
    minute -= 60
    hour += 1
  while hour >= 24:
    hour -= 24
  return hour, minute


def seconds_until(hour, minute, second, alarm_hour, alarm_minute):
  # seconds from hh:mm:ss until the alarm (which fires at second 0), allowing
  # for midnight. 0 means the alarm moment is now.
  now = hour * 3600 + minute * 60 + second
  alarm = alarm_hour * 3600 + alarm_minute * 60
  return (alarm - now) % SECONDS_PER_DAY


def alarm_missed(hour, minute, second, alarm_hour, alarm_minute, max_ahead_seconds):
  # the RTC alarm matches hour and minute only, so an alarm set for a moment
  # that has already passed won't fire until the same time tomorrow. that
  # shows up as the alarm being "further away than it could possibly be".
  wait = seconds_until(hour, minute, second, alarm_hour, alarm_minute)
  return wait == 0 or wait > max_ahead_seconds
