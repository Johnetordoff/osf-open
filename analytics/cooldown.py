"""Only UTC deadlines leave the one-shot reviewer. Never persist raw headers."""
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import math


def utc_deadline(value):
    """Convert HTTP-date or seconds to a safe UTC instant, rounding delays up."""
    now = datetime.now(timezone.utc)
    try:
        if isinstance(value, str):
            if len(value) > 80 or not value.isascii():
                return None
            value = value.strip()
            if value.isdecimal():
                value = int(value)
            else:
                when = parsedate_to_datetime(value)
                if when.tzinfo is None:
                    return None
                return max(now, when.astimezone(timezone.utc)).isoformat()
        if type(value) in (int, float) and math.isfinite(value) and value >= 0:
            return (now + timedelta(seconds=math.ceil(value))).isoformat()
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def parse_utc(text):
    when = datetime.fromisoformat(text)
    if when.utcoffset() != timedelta(0):
        raise ValueError("Expected an explicit UTC deadline")
    return when
