"""Finds repeating days: "every monday", "daily", "on weekdays", "mon wed fri"."""

import re
from datetime import date, timedelta

from switchboard.planner.dates import WEEKDAYS, Day
from switchboard.planner.text import take

_NAME = r"(?:mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:rs?(?:day)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)s?\b"
_PLURAL = r"(?:mon|tues|wednes|thurs|fri|satur|sun)days\b"

# Between two days: "mon, wed and fri". A space is enough if both are short or both are written
# out, so "every saturday sun cream" is only about Saturday.
_BETWEEN = (
    r"(?:(?:\s*(?:,|&|/|\band\b))+\s*"
    r"|(?:(?<=day)|(?<=days))\s+(?=\w+day)"
    r"|(?<!day)(?<!days)\s+(?!\w+day))"
)

REPEAT = (
    rf"(?:\b(?:every|each)\s+(?P<names>{_NAME}(?:{_BETWEEN}{_NAME})*)"
    r"|(?:\bon\s+)?\b(?:(?:every|each)\s+)?(?:(?P<weekday>weekdays?)|(?P<weekend>weekends?))\b"
    r"|\b(?:(?:every|each)\s*day|daily)\b"
    r")(?:\s+(?P<part>morning|afternoon|evening|night)\b)?"
    r"|\b(?:every|each)\s+(?P<part_only>morning|afternoon|evening|night)\b"
    # Without "every": "mondays", or more than one day. "This monday and friday" doesn't repeat.
    rf"|(?:\bon\s+)?(?<!this\s)(?<!next\s)\b(?P<listed>{_NAME}(?:{_BETWEEN}{_NAME})+|{_PLURAL})"
)
STARTING = r"\b(?:starting|from)\s+(?=(?:from\s+)?(?:today|tomorrow|next)\b)"


def take_repeat(text: str) -> tuple[list[int], str | None, str, bool]:
    """Returns the days (0 is Monday), the part of the day if given, the rest, and if it was a guess."""
    match, rest = take(REPEAT, text)
    # "this weekend" and "weekday clothes" are not repeats, but "weekends" is.
    single = match and re.match(r"(?:on\s+)?week(?:day|end)\b", match[0], re.IGNORECASE)
    if not match or single:
        return [], None, text, False

    if listed := match["names"] or match["listed"]:
        names = re.findall(_NAME, listed, re.IGNORECASE)
        days = sorted({WEEKDAYS.index(name[:3].lower()) for name in names})
    elif match["weekday"]:
        days = [0, 1, 2, 3, 4]
    elif match["weekend"]:
        days = [5, 6]
    else:
        days = [0, 1, 2, 3, 4, 5, 6]
    part = match["part"] or match["part_only"]
    # "monday and friday" could also mean only this week.
    guess = bool(match["listed"]) and not re.search(_PLURAL, match["listed"], re.IGNORECASE)
    return days, part and part.lower(), take(STARTING, rest)[1], guess


def first_days(repeat: list[int], start: date) -> list[date]:
    """The repeating days in the week from start, and the same day a week later."""
    week = (start + timedelta(n) for n in range(8))
    return [day for day in week if day.weekday() in repeat]


def repeating_day(repeat: list[int], part: str | None, start: Day | None, today: date) -> Day:
    first = start.options[0] if start else today
    return Day(first_days(repeat, first), part or (start and start.part), bool(start and start.unsure))
