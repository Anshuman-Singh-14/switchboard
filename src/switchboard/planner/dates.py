"""Finds the day: "tomorrow", "next friday", "25 dec", "in 3 days"."""

import re
from dataclasses import dataclass
from datetime import date, timedelta

from switchboard.planner.durations import DAYS_OR_WEEKS, to_minutes
from switchboard.planner.text import take

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

_PART = r"(?:\s+(?P<part>morning|afternoon|evening|night)\b)?"
_FULL_DAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
_SHORT_DAY = r"(?:mon|tues?|wed|thu(?:rs?)?|fri|sat|sun)"
_MONTH = (
    r"(?P<month>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may(?!\s+(?:be|not|need|have|take)\b)|june?|july?"
    r"|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b"
)
_DAY = r"\b(?P<day>\d{1,2})(?:st|nd|rd|th)?"
_YEAR = r"(?:,?\s+(?P<year>20\d\d)\b)?"
_ON = r"(?:\b(?:due|by|on|for)\s+)*(?:the\s+)?"

RELATIVE = (
    r"(?:\b(?:due|by|for)\s+)*\b(?:(?P<after>(?:the\s+)?day\s+after\s+tomorrow)"
    r"|(?P<tomorrow>tomorrow|tmrw|tmr|tomo)|(?P<today>today)|(?P<tonight>tonight)"
    rf"|this\s+(?=morning|afternoon|evening|night))\b(?:'s\b)?{_PART}"
    r"|\bthis\s+(?P<this_part>morning|afternoon|evening)\b"
)
IN_DAYS = (
    rf"\b(?:in|within)\s+(?P<length>{DAYS_OR_WEEKS})|\b(?P<from_now>{DAYS_OR_WEEKS})\s+from\s+now\b"
    r"|\b(?P<next_week>next\s+week)\b"
)
# Short names clash with real words ("sat exam", "sun cream"), so they need a
# word like "on" before them, or a comma, a time or the end after them.
WEEKDAY = (
    rf"{_ON}\b(?:(?P<which>this(?:\s+coming)?|next|coming)\s+)?(?P<full>{_FULL_DAY})\b{_PART}"
    rf"|\b(?:(?:due|by|on)\s+)*(?P<which2>on|by|this|next|coming)\s+(?P<short>{_SHORT_DAY})\b"
    rf"|\b(?P<short2>{_SHORT_DAY})\b(?=\s*(?:,|$|@|at\b|\d))"
)
CALENDAR = [
    r"(?:\b(?:due|by|on)\s+)*\b(?P<year>20\d\d)-(?P<month>\d\d)-(?P<day>\d\d)\b",
    rf"{_ON}{_DAY}\s+(?:of\s+)?{_MONTH}{_YEAR}",
    rf"{_ON}\b{_MONTH}\s+{_DAY}\b{_YEAR}",
    r"(?:\b(?:due|by|on)\s+)*\b(?P<day>\d{1,2})/(?P<month>\d{1,2})(?:/(?P<year>20\d\d))?\b(?!/)",
    r"(?:\b(?:due|by|on)\s+)*\b(?P<day>\d{1,2})[-.](?P<month>\d{1,2})[-.](?P<year>20\d\d)\b",
    r"\b(?:due|by|on)\s+(?:the\s+)?(?P<day>\d{1,2})(?:st|nd|rd|th)\b",
]


@dataclass
class Day:
    options: list[date]  # more than one when "friday" could be today or next week
    part: str | None = None  # "morning", "night"...
    unsure: bool = False


def take_day(text: str, today: date) -> tuple[Day | None, str]:
    match, rest = take(RELATIVE, text)
    if match:
        ahead = 2 if match["after"] else 1 if match["tomorrow"] else 0
        part = "night" if match["tonight"] else match["part"] or match["this_part"]
        return Day([today + timedelta(ahead)], part and part.lower()), rest

    for pattern in CALENDAR:
        match, rest = take(pattern, text)
        found = match and _calendar_date(match.groupdict(), today)
        if found:
            # "1/2" could be 1 February, January 2 or a half.
            unsure = "/" in match[0] and found.day <= 12 and not match["year"]
            return Day([found], unsure=unsure), rest

    match, rest = take(IN_DAYS, text)
    if match:
        days = 7 if match["next_week"] else to_minutes(match["length"] or match["from_now"]) // (24 * 60)
        return Day([today + timedelta(days)], unsure=bool(match["next_week"])), rest

    match, rest = take(WEEKDAY, text)
    if match:
        name = match["full"] or match["short"] or match["short2"]
        which = (match["which"] or match["which2"] or "").lower()
        return _weekday(name, which, match["part"], today), rest

    return None, text


def _weekday(name: str, which: str, part: str | None, today: date) -> Day:
    ahead = (WEEKDAYS.index(name[:3].lower()) - today.weekday()) % 7
    part = part and part.lower()
    if which == "next":
        # People disagree about "next friday". We use the Friday of next week.
        monday = today + timedelta(7 - today.weekday())
        return Day([monday + timedelta(WEEKDAYS.index(name[:3].lower()))], part, unsure=True)
    day = today + timedelta(ahead)
    if ahead == 0 and which != "this":
        return Day([day, day + timedelta(7)], part)
    return Day([day], part)


def _calendar_date(parts: dict[str, str | None], today: date) -> date | None:
    """Returns None for impossible dates such as 31/2."""
    day = int(parts["day"])
    if "month" not in parts:  # "on the 5th": the next 5th
        upcoming = (today + timedelta(n) for n in range(62))
        return next((d for d in upcoming if d.day == day), None)

    name = parts["month"]
    month = int(name) if name.isdigit() else MONTHS.index(name[:3].lower()) + 1
    # Without a year, use the next time that date comes round (8 covers 29 Feb).
    years = [int(parts["year"])] if parts["year"] else range(today.year, today.year + 9)
    for year in years:
        try:
            found = date(year, month, day)
        except ValueError:
            continue
        if parts["year"] or found >= today:
            return found
    return None
