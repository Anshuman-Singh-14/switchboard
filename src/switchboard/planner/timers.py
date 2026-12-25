"""Understands "set a timer for 10 minutes" and "set an alarm for 6 am"."""

import re

from switchboard.planner.durations import FROM_NOW
from switchboard.planner.text import take

# "make a timer app" is a task, so only these words may follow.
TIMER = (
    r"^\W*(?:please\s+)?(?:(?:set|start|create|add|make)\s+(?P<before>(?:[\w-]+\s+){0,5}?)"
    rf"|(?P<only_length>(?:an?\s+)?{FROM_NOW}\s+)|an?\s+)?"
    rf"(?P<what>timer|alarm)\b(?=\W*$|\W*(?:for|of|in|at|to|on|every|called|named)\b|\W*{FROM_NOW})"
)
LENGTH = rf"(?:\b(?:for|of|in)\s+)?({FROM_NOW})(?:\s+from\s+now\b)?(?!\s+(?:before|early|earlier|prior|ahead)\b)"

# In "an hour timer", "an" is the number, so it stays.
ARTICLE = r"^(?:me\s+)?(?:an?|the)\s+(?!hour|minute|second|couple)"


def timer_to_reminder(text: str) -> tuple[str, str]:
    """Say it as a reminder, like "remind me in 10 minutes". Also returns what to call it."""
    timer, after = take(TIMER, text)
    if timer is None:
        return "Reminder", text
    name = re.sub(ARTICLE, "", timer["before"] or timer["only_length"] or "", flags=re.IGNORECASE)
    length, name = take(LENGTH, name)
    if length is None:
        length, after = take(LENGTH, after)
    if length is None and not re.search(r"\w", name + after):
        return "Reminder", text  # just "set a timer", so it's a task until there is a time
    after = re.sub(r"^\s*for\s+(?=\d)", "at ", after, flags=re.IGNORECASE)
    after = re.sub(r"^\s*(?:for|called|named)\s+", "", after, flags=re.IGNORECASE)
    start = f"in {length[1]}" if length else ""
    return timer["what"].capitalize(), f"remind me {start} {name} {after}"
