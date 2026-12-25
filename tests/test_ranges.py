from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from switchboard.planner.add_task import parse_add_task

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 1, 7, 10, 0, tzinfo=IST)  # a Wednesday, 10 am


@pytest.mark.parametrize(
    ("times", "start", "minutes"),
    [
        ("2 to 4 pm", "14:00", 120),
        ("2-4 pm", "14:00", 120),
        ("from 2 pm to 4 pm", "14:00", 120),
        ("between 2 and 4 pm", "14:00", 120),
        ("2 pm to 4", "14:00", 120),
        ("9:30 till 11 am", "09:30", 90),
        ("11 to 1 pm", "11:00", 120),  # the 11 before it
        ("14:00-16:30", "14:00", 150),
        ("10 am to noon", "10:00", 120),
        ("noon to 2 pm", "12:00", 120),
        ("6 to 7 in the morning", "06:00", 60),
        ("10 pm to 2 am", "22:00", 240),  # past midnight
        ("10 pm to midnight", "22:00", 120),
    ],
)
def test_start_and_length(times, start, minutes):
    result = parse_add_task(f"dbms lab {times} tomorrow", NOW)

    assert (result.title, result.duration_min, result.confidence) == ("dbms lab", minutes, 0.95)
    assert result.due_at == datetime.fromisoformat(f"2026-01-08 {start}").replace(tzinfo=IST)


@pytest.mark.parametrize("times", ["from 9 to 11", "between 9 and 11"])
def test_without_am_or_pm_it_is_a_guess(times):
    result = parse_add_task(f"class {times} tomorrow", NOW)

    assert (result.title, result.duration_min) == ("class", 120)
    assert result.confidence < 0.95


def test_evening_belongs_to_both():
    result = parse_add_task("party tonight 9 to 11", NOW)

    assert result.due_at == datetime(2026, 1, 7, 21, 0, tzinfo=IST)
    assert result.duration_min == 120


def test_range_with_a_repeat_and_a_reminder():
    result = parse_add_task("lab every monday 2 to 4 pm, remind me 10 min before", NOW)

    assert (result.title, result.repeat_days, result.duration_min) == ("lab", [0], 120)
    assert result.reminder_offsets_min == [10]


@pytest.mark.parametrize(
    ("text", "title"),
    [
        ("read pages 10-20 at 5 pm", "read pages 10-20"),
        ("buy 2-3 apples at 5 pm", "buy 2-3 apples"),
        ("team of 5 to 7 people at 5 pm", "team of 5 to 7 people"),
        ("call 98765-43210 at 5 pm", "call 98765-43210"),
    ],
)
def test_other_ranges_stay_in_the_title(text, title):
    result = parse_add_task(text, NOW)

    assert (result.title, result.duration_min) == (title, None)
    assert result.due_at == datetime(2026, 1, 7, 17, 0, tzinfo=IST)
