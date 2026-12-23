"""Lengths of time: "30 min", "half an hour", "1 hour 30 minutes"."""

import re

NUMBER_WORDS = {
    "a couple of": 2, "half an": 0.5, "half a": 0.5, "half": 0.5, "an": 1, "a": 1,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty five": 45, "forty": 40,
}  # fmt: skip
UNIT_MINUTES = {"m": 1, "h": 60, "d": 24 * 60, "w": 7 * 24 * 60}

_NUMBER = r"(?:\b\d{1,4}(?:\.\d+)?|\b(?:" + "|".join(NUMBER_WORDS) + r")\b)"
_MINUTES = r"(?:minutes?|mins?|m)\b"
_HOURS = r"(?:hours?|hrs?|h)\b"
_DAYS = r"(?:days?|weeks?)\b"

# "1 hour and 30 min" is one length (90), so hours may carry extra minutes.
HOURS_OR_MINUTES = (
    rf"(?:{_NUMBER}[\s-]*{_HOURS}(?:\s+and\s+a\s+half\b|\s*(?:and\s+)?\d+\s*{_MINUTES})?"
    rf"|{_NUMBER}[\s-]*{_MINUTES})"
)
DAYS_OR_WEEKS = rf"(?:{_NUMBER}[\s-]*{_DAYS})"
DURATION = rf"(?:{HOURS_OR_MINUTES}|{DAYS_OR_WEEKS})"


def to_minutes(text: str) -> int:
    total = 0.0
    for number, unit in re.findall(
        rf"({_NUMBER})[\s-]*({_MINUTES}|{_HOURS}|{_DAYS})", text, re.IGNORECASE
    ):
        amount = NUMBER_WORDS.get(number.lower()) or float(number)
        total += amount * UNIT_MINUTES[unit[0].lower()]
    if re.search(r"and\s+a\s+half", text, re.IGNORECASE):
        total += 30
    return round(total)
