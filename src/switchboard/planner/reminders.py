"""Finds "remind me 30 min before" and turns it into [30]."""

import re

from switchboard.planner.durations import DURATION, to_minutes
from switchboard.planner.text import take

_ROUGHLY = r"(?:(?:at\s*least|about|around)\s+)?"
_BEFORE = r"(?:before(?:hand)?|prior|earlier|early|in\s+advance|ahead)\b"

NO_REMINDER = r"\b(?:(?:don'?t|do\s+not|no\s+need\s+to)\s+remind\s+me|(?:no|without\s+a?)\s*reminders?)\b"
# "with a 10 min reminder"
SHORT_FORM = rf"(?:\b(?:with|set|add)\s+)?(?:\ban?\s+)?({DURATION})\s+reminder\b"
# "remind me to", "and set a reminder for"
CUE = (
    r"(?:\b(?:and|also|please)\s+)*"
    r"(?:\b(?:remind|alert|notify)\s+me\b"
    r"|\b(?:set|add|with)\s+(?:an?\s+)?reminder\b"
    rf"|^\s*reminder\b|\breminder(?=\s+{_ROUGHLY}{DURATION}))"
    r"(?:\s*:|\s+(?:to|about|of|that|for)\b)?"
)
# "1 day before and at least 1 hour before", or "before 30 minutes"
OFFSETS = (
    rf"{_ROUGHLY}{DURATION}"
    rf"(?:(?:\s+{_BEFORE})?(?:\s*,\s*(?:and\s+)?|\s+and\s+){_ROUGHLY}{DURATION})*\s+{_BEFORE}"
    rf"|\bbefore\s+{DURATION}"
)


def take_reminders(text: str) -> tuple[list[int], str]:
    """Returns the minutes before the due time, longest first, and the remaining text."""
    refused, text = take(NO_REMINDER, text)
    if refused:
        return [], text

    short, text = take(SHORT_FORM, text)
    if short:
        return [to_minutes(short[1])], text

    cue, text = take(CUE, text)
    if cue is None:
        return [], text
    offsets, text = take(OFFSETS, text)
    if offsets is None:
        return [0], text  # "remind me to call mom at 5" means at 5
    minutes = {to_minutes(part) for part in re.findall(DURATION, offsets[0], re.IGNORECASE)}
    return sorted(minutes, reverse=True), text
