"""Finds a start and an end: "2 to 4 pm", "from 9 to 11", "14:00-16:00"."""

import re

from switchboard.planner.text import take
from switchboard.planner.times import Clock, read_clock

DAY = 24 * 60  # minutes

_HOUR = r"(?:[01]?\d|2[0-3])(?!\d)"
_TIME = rf"{_HOUR}(?:[:.][0-5]\d(?!\d))?"
_HALF = r"\s*[ap]\.?m\b\.?"
_PART = r"(?:\s+(?:in\s+the\s+|at\s+)?(?P<part>morning|afternoon|evening|night)\b)?"
_NOT_A_TIME = r"(?<![\d.:/])" + "".join(rf"(?<!{word}\s)" for word in ("chapter", "unit", "page", "part", "room"))

RANGE = (
    rf"(?:\b(?P<lead>from|between|at)\s+|@\s*)?{_NOT_A_TIME}\b(?P<start>{_TIME})(?P<start_half>{_HALF})?"
    rf"\s*(?:-|–|—|\b(?:to|till|until|and)\b)\s*"
    rf"(?P<end>{_TIME})(?P<end_half>{_HALF})?(?![\w/%:-]){_PART}"
)
# Without am, pm or a colon, "from 2 to 4" must be the end of what is said, or it may be about pages.
NOTHING_ELSE = r"\s*(?:$|[.,;]|(?:on|in|at|with|for|and)\b)"


def take_range(text: str, day_part: str | None) -> tuple[Clock | None, int | None, str]:
    """Returns the start, the minutes until the end, and the rest."""
    named = re.sub(r"\b(?:12\s+)?(?:noon|midday)\b", "12 pm", text, flags=re.IGNORECASE)
    named = re.sub(r"\b(?:12\s+)?midnight\b", "12 am", named, flags=re.IGNORECASE)
    match, rest = take(RANGE, named)
    if match is None:
        return None, None, text
    lead, part = (match["lead"] or "").lower(), match["part"] or day_part
    is_sure = match["start_half"] or match["end_half"] or ":" in match[0] or part
    if " and " in match[0].lower() and lead != "between":
        return None, None, text  # "at 5 pm and 6 pm" are two times
    if not is_sure and not (lead and re.match(NOTHING_ELSE, named[match.end() :], re.IGNORECASE)):
        return None, None, text

    start = _read(match["start"], match["start_half"], None)
    end = _read(match["end"], match["end_half"], match["part"])
    if start.unsure and not end.unsure:  # "2 to 4 pm": the last 2 o'clock before it
        length = min(filter(None, ((end.options[0] - option) % DAY for option in _both(start))), default=0)
        start = Clock([(end.options[0] - length) % DAY])
    else:
        start = _read(match["start"], match["start_half"], day_part)
        ends = _both(end) if end.unsure else end.options
        length = min(filter(None, ((option - start.options[0]) % DAY for option in ends)), default=0)
    if not length:
        return None, None, text
    if not match["start_half"] and not match["end_half"] and ":" not in match[0] and not part:
        start.unsure = True
    return start, length, rest


def _read(time: str, half: str | None, part: str | None) -> Clock:
    hour, minute = [*re.split("[:.]", time), None][:2]
    letter = half and half.strip()[0]
    return read_clock({"hour": hour, "minute": minute, "half": letter}, part and part.lower())


def _both(clock: Clock) -> list[int]:
    """The time in the morning and in the afternoon."""
    return [clock.options[0] % (DAY // 2), clock.options[0] % (DAY // 2) + DAY // 2]
