from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from switchboard.planner.add_task import parse_add_task

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 1, 7, 10, 0, tzinfo=IST)  # a Wednesday, 10 am


@pytest.mark.parametrize(
    ("text", "title", "due"),
    [
        ("set a timer for 10 minutes", "Timer", "10:10:00"),
        ("Set a timer for ten minutes.", "Timer", "10:10:00"),
        ("timer 10 minutes", "Timer", "10:10:00"),
        ("set a 10 minute timer", "Timer", "10:10:00"),
        ("set a timer for an hour and a half", "Timer", "11:30:00"),
        ("set a half an hour timer", "Timer", "10:30:00"),
        ("set an hour timer", "Timer", "11:00:00"),
        ("timer for 30 seconds", "Timer", "10:00:30"),
        ("set a 5 min timer for pasta", "pasta", "10:05:00"),
        ("5 min timer for pasta", "pasta", "10:05:00"),
        ("a 5 minute timer", "Timer", "10:05:00"),
        ("set a pasta timer for 5 min", "pasta", "10:05:00"),
        ("set a timer for 10 minutes for the eggs", "eggs", "10:10:00"),
        ("set a timer for the eggs for 10 minutes", "eggs", "10:10:00"),
        ("start a timer for 1 hour called laundry", "laundry", "11:00:00"),
        ("set a timer for 10 minutes to check the oven", "check the oven", "10:10:00"),
        ("set an alarm in 10 minutes", "Alarm", "10:10:00"),
        ("set an alarm for 6 pm", "Alarm", "18:00:00"),
        ("set a 6 pm alarm", "Alarm", "18:00:00"),
        ("set an alarm at 6 pm to call mom", "call mom", "18:00:00"),
    ],
)
def test_timers_ring_when_they_end(text, title, due):
    result = parse_add_task(text, NOW)

    assert result.title == title
    assert result.due_at == datetime.fromisoformat(f"2026-01-07 {due}").replace(tzinfo=IST).astimezone(UTC)
    assert result.reminder_offsets_min == [0]
    assert result.duration_min is None
    assert result.confidence == 0.95


def test_alarm_can_repeat():
    result = parse_add_task("set an alarm for 6 am on weekdays", NOW)

    assert (result.title, result.repeat_days) == ("Alarm", [0, 1, 2, 3, 4])


def test_alarm_before_something():
    result = parse_add_task("set an alarm 10 minutes before the lab tomorrow 4 pm", NOW)

    assert (result.title, result.reminder_offsets_min) == ("lab", [10])


def test_timer_without_a_length_is_a_task():
    result = parse_add_task("set a timer", NOW)

    assert (result.title, result.due_at, result.reminder_offsets_min) == ("set a timer", None, [])


@pytest.mark.parametrize(
    "text", ["buy a kitchen timer", "make a timer app for 2 hours", "fix timer bug", "timer project report"]
)
def test_tasks_about_a_timer(text):
    result = parse_add_task(text, NOW)

    assert result.due_at is None
    assert result.reminder_offsets_min == []
