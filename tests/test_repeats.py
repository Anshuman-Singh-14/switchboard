from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from switchboard.planner import parse_add_task

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 1, 7, 10, 0, tzinfo=IST)  # a Wednesday, 10 am
ALL = [0, 1, 2, 3, 4, 5, 6]


@pytest.mark.parametrize(
    ("text", "title", "due", "days"),
    [
        ("gym every monday 7 am", "gym", "2026-01-12 07:00", [0]),
        ("every monday gym at 7 am", "gym", "2026-01-12 07:00", [0]),
        ("standup every wednesday 9 am", "standup", "2026-01-14 09:00", [2]),  # past today
        ("chess every wednesday 6 pm", "chess", "2026-01-07 18:00", [2]),
        ("gym every mon, wed and fri at 6 pm", "gym", "2026-01-07 18:00", [0, 2, 4]),
        ("gym every mon wed fri 6 pm", "gym", "2026-01-07 18:00", [0, 2, 4]),
        ("every mon wed and fri gym at 6 pm", "gym", "2026-01-07 18:00", [0, 2, 4]),
        ("gym every monday wednesday friday 6 pm", "gym", "2026-01-07 18:00", [0, 2, 4]),
        ("gym every monday wednesday and friday 6 pm", "gym", "2026-01-07 18:00", [0, 2, 4]),
        ("swim every tuesdays thursdays 6 pm", "swim", "2026-01-08 18:00", [1, 3]),
        ("buy every saturday sun cream 9 am", "buy sun cream", "2026-01-10 09:00", [5]),
        ("yoga each tue & thu 6:30 am", "yoga", "2026-01-08 06:30", [1, 3]),
        ("vitamins daily at 9 pm", "vitamins", "2026-01-07 21:00", ALL),
        ("take vitamins everyday 9 am", "take vitamins", "2026-01-08 09:00", ALL),
        ("run every morning at 6", "run", "2026-01-08 06:00", ALL),
        ("standup on weekdays 9 am", "standup", "2026-01-08 09:00", [0, 1, 2, 3, 4]),
        ("clean room every weekend 11 am", "clean room", "2026-01-10 11:00", [5, 6]),
        ("vitamins every day from tomorrow 9 pm", "vitamins", "2026-01-08 21:00", ALL),
        ("movie every friday night at 1", "movie", "2026-01-10 01:00", [5]),  # Saturday, 1 am
    ],
)
def test_repeats(text, title, due, days):
    result = parse_add_task(text, NOW)

    assert (result.title, result.repeat_days) == (title, days)
    assert result.due_at == datetime.fromisoformat(due).replace(tzinfo=IST)
    assert result.has_time is True
    assert result.confidence == 0.95


def test_reminder_goes_with_a_repeat():
    result = parse_add_task("gym every monday 7 am, remind me 30 min before", NOW)

    assert (result.title, result.repeat_days, result.reminder_offsets_min) == ("gym", [0], [30])


@pytest.mark.parametrize(("text", "day"), [("read every day", "2026-01-07"), ("gym every friday", "2026-01-09")])
def test_without_a_time_it_starts_on_the_first_day(text, day):
    result = parse_add_task(text, NOW)

    assert result.due_at == datetime.fromisoformat(day).replace(tzinfo=IST)
    assert result.has_time is False


@pytest.mark.parametrize(
    "text",
    ["gym every other monday 7 am", "rent every month", "water plants every 2 days", "report weekly 5 pm"],
)
def test_other_repeats_are_not_guessed(text):
    result = parse_add_task(text, NOW)

    assert result.repeat_days == []
    assert result.confidence < 0.95


@pytest.mark.parametrize("text", ["trip this weekend", "gym monday 7 am", "buy weekday planner"])
def test_ordinary_tasks_do_not_repeat(text):
    assert parse_add_task(text, NOW).repeat_days == []
