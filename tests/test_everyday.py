"""Sentences that used to be misunderstood without a warning."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from switchboard.planner.add_task import parse_add_task

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 1, 7, 10, 0, tzinfo=IST)  # a Wednesday, 10 am
GUESS = 0.95 * 0.7


@pytest.mark.parametrize(
    ("text", "title", "due"),
    [
        ("submit project on 5-2-2026", "submit project", "2026-02-05 00:00"),
        ("submit project on 05.02.2026 at 5 pm", "submit project", "2026-02-05 17:00"),
        ("call dad 10 minutes from now", "call dad", "2026-01-07 10:10"),
        ("call dad an hour from now", "call dad", "2026-01-07 11:00"),
        ("call dad 2 days from now", "call dad", "2026-01-09 00:00"),
        ("call dad within an hour", "call dad", "2026-01-07 11:00"),
        ("watch match at half past 7 pm", "watch match", "2026-01-07 19:30"),
        ("watch match at quarter to 8 pm", "watch match", "2026-01-07 19:45"),
        ("dinner tomorrow at quarter past 8 in the evening", "dinner", "2026-01-08 20:15"),
        ("dentist this coming monday 4 pm", "dentist", "2026-01-12 16:00"),
        ("set a reminder tomorrow 5 pm for dentist", "dentist", "2026-01-08 17:00"),
        ("schedule a meeting tomorrow 4 pm", "meeting", "2026-01-08 16:00"),
        ("sunday's roast at 1 pm", "roast", "2026-01-11 13:00"),
        ("exam 5 may", "exam", "2026-05-05 00:00"),
    ],
)
def test_understood(text, title, due):
    result = parse_add_task(text, NOW)

    assert result.title == title
    assert result.due_at == datetime.fromisoformat(due).replace(tzinfo=IST)
    assert result.confidence == 0.95


def test_may_is_not_always_a_month():
    result = parse_add_task("read chapter 5 may be hard", NOW)

    assert (result.title, result.due_at) == ("read chapter 5 may be hard", None)


@pytest.mark.parametrize(
    ("text", "days"),
    [
        ("gym mon wed fri 7 am", [0, 2, 4]),
        ("gym on mon and wed at 7 am", [0, 2]),
        ("gym at 7 am on monday, wednesday and friday", [0, 2, 4]),
    ],
)
def test_several_days_repeat_but_it_is_a_guess(text, days):
    result = parse_add_task(text, NOW)

    assert (result.title, result.repeat_days) == ("gym", days)
    assert result.confidence == pytest.approx(GUESS, abs=0.01)


@pytest.mark.parametrize(("text", "days"), [("gym mondays at 7 am", [0]), ("gym on mondays and fridays 7 am", [0, 4])])
def test_plural_days_repeat(text, days):
    result = parse_add_task(text, NOW)

    assert (result.title, result.repeat_days, result.confidence) == ("gym", days, 0.95)


@pytest.mark.parametrize("text", ["trip this saturday and sunday", "trip next monday and tuesday"])
def test_days_of_one_week_do_not_repeat(text):
    assert parse_add_task(text, NOW).repeat_days == []
