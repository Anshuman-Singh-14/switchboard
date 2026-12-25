"""Turns a sentence into an add_task result.

Each step cuts the part it understands out of the text. What is left is the title.
"""

import re
from datetime import UTC, date, datetime, time, timedelta

from switchboard.models import ActionResult
from switchboard.planner.dates import Day, take_day
from switchboard.planner.durations import FROM_NOW, HOURS_OR_MINUTES, to_minutes, to_seconds
from switchboard.planner.ranges import take_range
from switchboard.planner.reminders import NO_REMINDER, take_reminders
from switchboard.planner.repeats import repeating_day, take_repeat
from switchboard.planner.text import take
from switchboard.planner.timers import timer_to_reminder
from switchboard.planner.times import Clock, take_time

SURE = 0.95
DOUBT = 0.7  # confidence is multiplied by this for every guess we make

COMMAND = (
    r"^\W*(?:please\s+)?(?:(?:add|create|new)\s+(?:an?\s+)?task\b(?:\s*:|\s+to\b)?"
    r"|(?:don'?t\s+forget|i\s+(?:have|need))\s+to\b|i\s+have\s+(?:an?\b)?|schedule\s+(?:an?\b)?)"
)
# Signs that the title still holds something we failed to understand.
LEFTOVER = (
    r"\b(?:every|daily|weekly|monthly)\b|\b(?:at|to|till|until|from|by)\s+\d"
    r"|\b(?:today|tomorrow|noon)\b|\d\s*[ap]m\b|(?:^|\s)-\s*\d"
    r"|\b(?:half|quarter)\s+(?:past|to)\b|\bo'?clock\b"
    r"|\b(?:mon|tues|wednes|thurs|fri|satur|sun)days?\b"
    r"|\b(?:in\s+the|at)\s+(?:morning|afternoon|evening|night)\b"
    r"|\b(?:this|next)\s+(?:week|weekend|month)\b"
    r"|\d\s*(?:seconds?|secs?)\b"
    r"|\bremind(?:er)?\b|\b(?:nudge|alert|notify|ping)\s+me\b"
)


def parse_add_task(text: str, now: datetime) -> ActionResult | None:
    doubts = 0
    repeat: list[int] = []
    until_end = None
    usual_title, rest = timer_to_reminder(text)
    reminders, rest = take_reminders(rest)

    length, rest = take(rf"\bfor\s+({HOURS_OR_MINUTES})", rest)
    from_now, rest = take(
        rf"\b(?:in|after|within)\s+({FROM_NOW})|\b({FROM_NOW})\s+from\s+now\b", rest
    )
    if from_now:  # "in 20 minutes" gives an exact moment, no date needed
        due_at = now.astimezone(UTC) + timedelta(seconds=to_seconds(from_now[1] or from_now[2]))
        has_time = True
    else:
        repeat, part, rest, guess = take_repeat(rest)
        day, rest = take_day(rest, now.date())
        if repeat:
            day = repeating_day(repeat, part, day, now.date())
        clock, until_end, rest = take_range(rest, day.part if day else None)
        if clock is None:
            clock, rest = take_time(rest, day.part if day else None)
        due_at, doubts = _resolve(day, clock, now)
        doubts += guess
        if repeat and clock is None:  # "gym every day" starts today
            due_at = _to_utc(day.options[0], 0, now)
        elif repeat and due_at.astimezone(now.tzinfo).weekday() not in repeat:
            repeat = sorted((n + 1) % 7 for n in repeat)  # "friday night at 1" is on Saturday
        has_time = clock is not None

    command, rest = take(COMMAND, rest)
    title = _tidy(rest)
    if reminders:  # "set a reminder tomorrow 5 pm for dentist"
        title = re.sub(r"^(?:for|about)\s+", "", title, flags=re.IGNORECASE)
    doubts += bool(re.search(LEFTOVER, title, re.IGNORECASE))
    if not title:
        if not reminders:
            return None
        title = usual_title

    doubts += bool(reminders) and not has_time  # nothing to count back from
    doubts += due_at is None and not (command or reminders)  # may not be a task at all
    return ActionResult(
        action="add_task",
        title=title,
        due_at=due_at,
        has_time=has_time,
        reminder_offsets_min=reminders,
        no_reminder=bool(re.search(NO_REMINDER, text, re.IGNORECASE)),
        duration_min=(to_minutes(length[1]) or None) if length else until_end,
        repeat_days=repeat,
        confidence=round(SURE * DOUBT**doubts, 2),
        raw_text=text,
    )


def _resolve(day: Day | None, clock: Clock | None, now: datetime) -> tuple[datetime | None, int]:
    """Pick the first day and time that is still ahead. Also counts the guesses made."""
    if day is None and clock is None:
        return None, 0
    doubts = bool(day and day.unsure) + bool(clock and clock.unsure)

    if clock is None:
        chosen = day.options[-1]
        doubts += day.part is not None  # "tomorrow morning" has no exact time
        doubts += chosen < now.date()
        return _to_utc(chosen, 0, now), doubts

    days = day.options if day else [now.date(), now.date() + timedelta(1)]
    moments = [_to_utc(d, minutes, now) for d in days for minutes in clock.options]
    for moment in moments:
        if moment > now:
            return moment, doubts
    return moments[-1], doubts + 1  # "today 9 am", said at 10 am


def _to_utc(day: date, minutes: int, now: datetime) -> datetime:
    midnight = datetime.combine(day, time(), now.tzinfo)
    return (midnight + timedelta(minutes=minutes)).astimezone(UTC)


def _tidy(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.!?])", r"\1", text)
    text = re.sub(r"^(?:[\s,.;:-]|'s\b|(?:to|the|and|that)\b)+", "", text, flags=re.IGNORECASE)
    return re.sub(r"(?:[\s,.;:-]|\b(?:and|at|due|by)\b)+$", "", text, flags=re.IGNORECASE)
