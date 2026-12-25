"""Finds the time of day: "4 pm", "16:30", "at 4", "noon", "half past 7"."""

import re
from dataclasses import dataclass

from switchboard.planner.text import take

DAY_START, DAY_END = 7 * 60, 22 * 60  # 07:00 and 22:00, in minutes after midnight

_AT = r"(?:\b(?:at|by|from|around)\s+|@\s*)"
_HOUR = r"(?P<hour>[01]?\d|2[0-3])"
_MINUTE = r"(?P<minute>[0-5]\d)"
_PART = r"(?:\s+(?:in\s+the\s+|at\s+)?(?P<part>morning|afternoon|evening|night)\b)?"

NAMED = rf"{_AT}?\b(?P<name>noon|midday|midnight)\b"
PAST_OR_TO = (
    rf"{_AT}?\b(?P<size>half|quarter)\s+(?P<way>past|to)\s+{_HOUR}\b(?!:)"
    rf"(?:\s*(?P<half>[ap])\.?m\b\.?)?{_PART}"
)
CLOCK = [
    rf"{_AT}?\b{_HOUR}(?:[:.]{_MINUTE})?\s*(?P<half>[ap])\.?m\b\.?",
    rf"{_AT}?\b{_HOUR}:{_MINUTE}\b{_PART}",
    rf"{_AT}{_HOUR}\.{_MINUTE}\b{_PART}",
    rf"{_AT}?\b{_HOUR}\s*o'?clock\b{_PART}",
    # "at 4", but not "at 4th", "at 4.5" or "at 4 km"
    rf"{_AT}{_HOUR}\b(?![:.]\d|\s*(?:%|km|kg|rs|min|hour|hr|day)){_PART}",
]

# What ranges.py could not read, like "chapter 2 - 4 pm". We only understand the last time, so be unsure.
RANGE_BEFORE = r"\d\s*(?:-|–|to|till|until)\s*$"


@dataclass
class Clock:
    options: list[int]  # minutes after midnight; two when "at 8" could be am or pm
    unsure: bool = False


def take_time(text: str, day_part: str | None) -> tuple[Clock | None, str]:
    match, rest = take(NAMED, text)
    if match:
        if match["name"].lower() == "midnight":
            return Clock([24 * 60], unsure=True), rest  # the end of that day
        return Clock([12 * 60]), rest

    match, rest = take(PAST_OR_TO, text)
    if match:
        part = match["part"] or day_part
        clock = read_clock(match.groupdict(), part and part.lower())
        minutes = 30 if match["size"].lower() == "half" else 15
        ahead = minutes if match["way"].lower() == "past" else -minutes
        return Clock([option + ahead for option in clock.options], clock.unsure), rest

    for pattern in CLOCK:
        match, rest = take(pattern, text)
        if match:
            groups = match.groupdict()
            part = groups.get("part") or day_part
            clock = read_clock(groups, part and part.lower())
            if re.search(RANGE_BEFORE, text[: match.start()], re.IGNORECASE):
                clock.unsure = True
            return clock, rest
    return None, text


def read_clock(groups: dict[str, str | None], part: str | None) -> Clock:
    hour, minute = int(groups["hour"]), int(groups.get("minute") or 0)
    half = (groups.get("half") or "").lower()

    # 16:30 and 09:30 are already 24-hour times.
    if hour > 12 or hour == 0 or (groups["hour"].startswith("0") and not half):
        return Clock([hour * 60 + minute])

    am = hour % 12 * 60 + minute
    pm = am + 12 * 60
    if half:
        return Clock([am if half == "a" else pm])
    if part == "night" and (hour == 12 or hour < 5):
        return Clock([am + 24 * 60])  # "tonight at 1" is after midnight
    if part:
        return Clock([am if part == "morning" else pm])

    # No am or pm: keep whichever fall between 07:00 and 22:00.
    return Clock([t for t in (am, pm) if DAY_START <= t <= DAY_END], unsure=True)
