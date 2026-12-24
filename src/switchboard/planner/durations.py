"""Lengths of time: "30 min", "half an hour", "1 hour 30 minutes"."""

import re

NUMBER_WORDS = {
    "a couple of": 2, "half an": 0.5, "half a": 0.5, "half": 0.5, "an": 1, "a": 1,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty five": 45, "forty": 40,
}  # fmt: skip
UNIT_SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 24 * 3600, "w": 7 * 24 * 3600}

_NUMBER = r"(?:\b\d{1,4}(?:\.\d+)?|\b(?:" + "|".join(NUMBER_WORDS) + r")\b)"
_SECONDS = r"(?:seconds?|secs?|s)\b"
_MINUTES = r"(?:minutes?|mins?|m)\b"
_HOURS = r"(?:hours?|hrs?|h)\b"
_DAYS = r"(?:days?|weeks?)\b"

# "1 hour and 30 min" is one length (90), so hours may carry extra minutes.
HOURS_OR_MINUTES = (
    rf"(?:{_NUMBER}[\s-]*{_HOURS}(?:\s+and\s+a\s+half\b|\s*(?:and\s+)?\d+\s*{_MINUTES})?"
    rf"|{_NUMBER}[\s-]*{_MINUTES})"
)
DAYS_OR_WEEKS = rf"(?:{_NUMBER}[\s-]*{_DAYS})"
# Only for "in 30 seconds". Lengths and reminders are kept in whole minutes.
FROM_NOW = (
    rf"(?:{HOURS_OR_MINUTES}(?:\s*(?:and\s+)?{_NUMBER}[\s-]*{_SECONDS})?"
    rf"|{_NUMBER}[\s-]*{_SECONDS})"
)
DURATION = rf"(?:{HOURS_OR_MINUTES}|{DAYS_OR_WEEKS})"


def to_seconds(text: str) -> int:
    total = 0.0
    for number, unit in re.findall(
        rf"({_NUMBER})[\s-]*({_SECONDS}|{_MINUTES}|{_HOURS}|{_DAYS})", text, re.IGNORECASE
    ):
        amount = NUMBER_WORDS.get(number.lower()) or float(number)
        total += amount * UNIT_SECONDS[unit[0].lower()]
    if re.search(r"and\s+a\s+half", text, re.IGNORECASE):
        total += 30 * 60
    return round(total)


def to_minutes(text: str) -> int:
    return round(to_seconds(text) / 60)
