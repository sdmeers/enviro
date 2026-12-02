import math

from conftest import load

schedule = load("enviro/schedule.py", "enviro_schedule")


def original_alarm(hour, minute, second, freq, override=None):
    # verbatim logic from sleep() before this change
    if override is not None:
        minute += override
    else:
        if second > 55:
            minute += 1
        minute = math.floor(minute / freq) * freq
        minute += freq
    while minute >= 60:
        minute -= 60
        hour += 1
    if hour >= 24:
        hour -= 24
    return hour, minute


def test_next_alarm_matches_original_for_every_second_of_the_day():
    for freq in (1, 5, 10, 15, 30, 60):
        for h in range(24):
            for m in range(60):
                for s in range(60):
                    assert schedule.next_alarm(h, m, s, freq) == original_alarm(h, m, s, freq)


def test_next_alarm_override_matches_original():
    for override in (1, 5, 59, 60):
        for h in range(24):
            for m in range(60):
                assert schedule.next_alarm(h, m, 0, 15, override) == original_alarm(h, m, 0, 15, override)


def test_examples():
    assert schedule.next_alarm(13, 0, 6, 15) == (13, 15)
    assert schedule.next_alarm(13, 14, 50, 15) == (13, 15)
    assert schedule.next_alarm(13, 14, 56, 15) == (13, 30)  # too close: skip a slot
    assert schedule.next_alarm(23, 59, 58, 15) == (0, 15)
    assert schedule.next_alarm(23, 50, 0, 15) == (0, 0)


def test_seconds_until():
    assert schedule.seconds_until(13, 14, 50, 13, 15) == 10
    assert schedule.seconds_until(13, 0, 0, 13, 15) == 900
    assert schedule.seconds_until(23, 59, 30, 0, 0) == 30  # across midnight
    assert schedule.seconds_until(13, 15, 0, 13, 15) == 0
    assert schedule.seconds_until(13, 15, 1, 13, 15) == 86399


def test_alarm_missed():
    ahead = 16 * 60
    assert not schedule.alarm_missed(13, 14, 59, 13, 15, ahead)
    assert not schedule.alarm_missed(13, 0, 6, 13, 15, ahead)
    assert not schedule.alarm_missed(23, 59, 30, 0, 0, ahead)
    assert schedule.alarm_missed(13, 15, 0, 13, 15, ahead)  # due this very second
    assert schedule.alarm_missed(13, 15, 2, 13, 15, ahead)  # passed: would fire tomorrow


def test_1_dec_scenario_is_caught():
    # clock read at 13:14:50 gives a 13:15 alarm; if the alarm only reaches the
    # RTC at 13:15:02 the old code waited ~24h. the check sees it and the
    # recalculated alarm is the next slot.
    hour, minute = schedule.next_alarm(13, 14, 50, 15)
    assert (hour, minute) == (13, 15)
    assert schedule.alarm_missed(13, 15, 2, hour, minute, 16 * 60)
    assert schedule.next_alarm(13, 15, 2, 15) == (13, 30)
    assert not schedule.alarm_missed(13, 15, 2, 13, 30, 16 * 60)


def test_never_missed_when_set_immediately():
    # setting the alarm in the same second the clock was read can never be a
    # missed alarm, for any time of day
    for h in range(24):
        for m in range(60):
            for s in range(60):
                ah, am = schedule.next_alarm(h, m, s, 15)
                assert not schedule.alarm_missed(h, m, s, ah, am, 16 * 60), (h, m, s)
