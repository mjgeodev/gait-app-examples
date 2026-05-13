"""
Time Tools — Non-MCP tool functions for the GAIT UAgent.

Provides current time, past/future offsets, date range calculations,
and exact date computation. All use stdlib datetime + zoneinfo.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def _apply_offset(amount: int, unit: str, direction: int = 1) -> datetime:
    """Apply a time offset from now."""
    now = datetime.now(ZoneInfo("UTC"))
    unit = unit.lower().rstrip("s")  # normalize: "days" -> "day"
    if unit == "minute":
        delta = timedelta(minutes=amount)
    elif unit == "hour":
        delta = timedelta(hours=amount)
    elif unit == "day":
        delta = timedelta(days=amount)
    elif unit == "week":
        delta = timedelta(weeks=amount)
    elif unit == "month":
        delta = timedelta(days=amount * 30)
    elif unit == "year":
        delta = timedelta(days=amount * 365)
    else:
        return now
    return now + (delta * direction)


def _format_dt(dt: datetime) -> dict:
    """Format a datetime into a standard response dict."""
    return {
        "iso": dt.isoformat(),
        "epoch": int(dt.timestamp()),
        "human": dt.strftime("%A, %B %d, %Y at %I:%M %p %Z"),
        "date": dt.strftime("%Y-%m-%d"),
        "time": dt.strftime("%H:%M:%S %Z"),
    }


def get_current_time(timezone: str = "UTC") -> dict:
    """Get the current date and time.

    Returns the current date and time in the specified timezone
    with ISO 8601, epoch, and human-readable formats.

    :param timezone: IANA timezone name such as US/Eastern, Europe/London, Asia/Tokyo. Defaults to UTC.
    :return: Dictionary with iso, epoch, human-readable, date, and time fields.
    """
    try:
        tz = ZoneInfo(timezone)
    except (KeyError, Exception):
        tz = ZoneInfo("UTC")
    now = datetime.now(tz)
    result = _format_dt(now)
    result["timezone"] = str(tz)
    return result


def get_past_time(amount: int, unit: str) -> dict:
    """Get a date and time in the past.

    Calculates a point in time a specified amount of time ago from now.
    Useful for questions like 'what was the date 3 weeks ago?'

    :param amount: The number of time units to go back. Must be a positive integer.
    :param unit: The time unit - one of minute, hour, day, week, month, or year.
    :return: Dictionary with the calculated past datetime.
    """
    dt = _apply_offset(abs(amount), unit, direction=-1)
    result = _format_dt(dt)
    result["offset"] = f"{amount} {unit}(s) ago"
    return result


def get_future_time(amount: int, unit: str) -> dict:
    """Get a date and time in the future.

    Calculates a point in time a specified amount of time from now.
    Useful for questions like 'what will the date be in 2 months?'

    :param amount: The number of time units to go forward. Must be a positive integer.
    :param unit: The time unit - one of minute, hour, day, week, month, or year.
    :return: Dictionary with the calculated future datetime.
    """
    dt = _apply_offset(abs(amount), unit, direction=1)
    result = _format_dt(dt)
    result["offset"] = f"{amount} {unit}(s) from now"
    return result


def calculate_date_range(start_offset: int, end_offset: int, unit: str) -> dict:
    """Calculate a date range window relative to now.

    Returns start and end timestamps for a time window. Negative offsets
    mean the past, positive offsets mean the future.

    For example start_offset=-7, end_offset=0, unit='day' gives last 7 days to now.

    :param start_offset: Start of the range as offset from now. Negative means past, positive means future.
    :param end_offset: End of the range as offset from now. Negative means past, positive means future.
    :param unit: The time unit - one of minute, hour, day, week, month, or year.
    :return: Dictionary with start and end datetimes, plus the duration description.
    """
    now = datetime.now(ZoneInfo("UTC"))

    start_direction = 1 if start_offset >= 0 else -1
    end_direction = 1 if end_offset >= 0 else -1

    start_dt = _apply_offset(abs(start_offset), unit, direction=start_direction)
    end_dt = _apply_offset(abs(end_offset), unit, direction=end_direction)

    # Ensure start <= end
    if start_dt > end_dt:
        start_dt, end_dt = end_dt, start_dt

    return {
        "start": _format_dt(start_dt),
        "end": _format_dt(end_dt),
        "duration_description": f"From {start_offset} {unit}(s) to {end_offset} {unit}(s) relative to now",
        "now": _format_dt(now),
    }


def calculate_exact_date(description: str, year: int, month: int, day: int, hour: int = 0, minute: int = 0, timezone: str = "UTC") -> dict:
    """Calculate an exact date and time from specific components.

    Useful for computing specific calendar dates, e.g. 'What day of the week is July 4, 2026?'

    :param description: A brief label for this date, for example Independence Day 2026.
    :param year: The four-digit year such as 2026.
    :param month: The month number from 1 to 12.
    :param day: The day of the month from 1 to 31.
    :param hour: The hour from 0 to 23. Defaults to 0.
    :param minute: The minute from 0 to 59. Defaults to 0.
    :param timezone: IANA timezone name. Defaults to UTC.
    :return: Dictionary with the exact datetime, day of week, and formatted output.
    """
    try:
        tz = ZoneInfo(timezone)
    except (KeyError, Exception):
        tz = ZoneInfo("UTC")
    dt = datetime(year, month, day, hour, minute, tzinfo=tz)
    result = _format_dt(dt)
    result["description"] = description
    result["day_of_week"] = dt.strftime("%A")
    result["timezone"] = str(tz)
    return result
