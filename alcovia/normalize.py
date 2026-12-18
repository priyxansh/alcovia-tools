"""Turning messy source values into one shape, in one place.

The data holds names with stray whitespace and mixed case, ids with the wrong
case, dates as DD/MM/YYYY, and timestamps in two offsets. Everything that has
to compare or display those values goes through here.
"""

from datetime import date, datetime, timedelta, timezone

from . import errors

IST = timezone(timedelta(hours=5, minutes=30))
DATE_FORMAT = "%Y-%m-%d"


def clean_id(value, field="id"):
    """Ids are compared case-insensitively; one student row is filed as 'st003'."""
    if not isinstance(value, str) or not value.strip():
        raise errors.invalid_request(f"{field} must be a non-empty string.")
    return value.strip().upper()


def name_key(value):
    """A name reduced to what matching cares about: case and spacing removed."""
    if not isinstance(value, str):
        raise errors.invalid_request("name must be a string.")
    return " ".join(value.split()).lower()


def display_name(value):
    """Stored names are shown tidied: no stray spaces, and a fully lower-case
    name is capitalised (' aarav khanna' -> 'Aarav Khanna'). Names that already
    carry their own capitals are left alone, so D'Souza survives."""
    cleaned = " ".join(value.split())
    if cleaned == cleaned.lower():
        cleaned = cleaned.title()
    return cleaned


def parse_date(value, field="date"):
    """Accepts YYYY-MM-DD and the DD/MM/YYYY the progress log uses."""
    if not isinstance(value, str) or not value.strip():
        raise errors.invalid_request(f"{field} must be a date string.")
    text = value.strip()
    try:
        if "/" in text:
            day, month, year = (part.strip() for part in text.split("/"))
            return date(int(year), int(month), int(day))
        return datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        raise errors.invalid_request(
            f"{field} must be a date like 2026-12-21 or 21/12/2026, got {value!r}."
        )


def format_date(value):
    return value.strftime(DATE_FORMAT)


def parse_datetime(value, field="new_datetime"):
    """Accepts an ISO 8601 timestamp with an offset or Z. A timestamp with no
    offset is read as Asia/Kolkata, the timezone of the programme."""
    if not isinstance(value, str) or not value.strip():
        raise errors.invalid_request(f"{field} must be an ISO 8601 timestamp.")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise errors.invalid_request(
            f"{field} must be an ISO 8601 timestamp like 2026-12-28T17:30:00+05:30, "
            f"got {value!r}."
        )
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=IST)
    return parsed


def to_ist(value):
    return value.astimezone(IST)


def format_datetime(value):
    """One representation for every session time: IST with an explicit offset."""
    return to_ist(value).isoformat(timespec="seconds")
