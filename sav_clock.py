"""Horloge locale et mode nuit (sans dependance a hosted)."""
import datetime

MIN_VALID_UNIX = 1704067200  # 2024-01-01


def _minutes(hhmm):
    h, m = str(hhmm).split(":")
    h, m = int(h), int(m)
    if not (0 <= h <= 24 and 0 <= m <= 59):
        raise ValueError(hhmm)
    return h * 60 + m


def _is_night(local, opening_hours):
    try:
        day = opening_hours[local.weekday()]
        if day.get("closed"):
            return True
        start = _minutes(day["open"])
        end = _minutes(day["close"])
    except (TypeError, KeyError, IndexError, ValueError, AttributeError):
        return False
    now = local.hour * 60 + local.minute
    return not (start <= now < end)


def compute(now_unix, tz, opening_hours):
    valid = now_unix >= MIN_VALID_UNIX
    local = datetime.datetime.fromtimestamp(now_unix, tz)
    night = valid and _is_night(local, opening_hours)
    return {
        "valid": valid,
        "today": local.strftime("%Y-%m-%d"),
        "hhmm": local.strftime("%H:%M"),
        "night": bool(night),
    }
