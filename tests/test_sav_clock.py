import os
import sys
import calendar
import datetime

import pytz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sav_clock  # noqa: E402

PARIS = pytz.timezone("Europe/Paris")
HOURS = [{"closed": False, "open": "08:30", "close": "19:30"}] * 6 + [
    {"closed": True, "open": "08:30", "close": "19:30"}
]


def local_unix(y, mo, d, h, mi):
    dt = PARIS.localize(datetime.datetime(y, mo, d, h, mi))
    return calendar.timegm(dt.utctimetuple())


def test_clock_open():
    r = sav_clock.compute(local_unix(2026, 12, 4, 10, 0), PARIS, HOURS)
    assert r == {"valid": True, "today": "2026-12-04", "hhmm": "10:00", "night": False}


def test_clock_after_close():
    r = sav_clock.compute(local_unix(2026, 12, 4, 19, 30), PARIS, HOURS)
    assert r["night"] is True


def test_clock_closed_day():
    r = sav_clock.compute(local_unix(2026, 12, 6, 12, 0), PARIS, HOURS)
    assert r["night"] is True
    assert r["today"] == "2026-12-06"


def test_clock_dst():
    r = sav_clock.compute(local_unix(2026, 3, 29, 10, 0), PARIS, HOURS)
    assert r["hhmm"] == "10:00"
    assert r["today"] == "2026-03-29"


def test_clock_invalid():
    r = sav_clock.compute(0, PARIS, HOURS)
    assert r["valid"] is False
    assert r["night"] is False


def test_clock_missing_hours_fails_open():
    now = local_unix(2026, 12, 4, 3, 0)
    assert sav_clock.compute(now, PARIS, None)["night"] is False
    assert sav_clock.compute(now, PARIS, [{"open": "x"}] * 7)["night"] is False
