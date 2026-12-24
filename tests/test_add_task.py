from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from switchboard import Switchboard, planner

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 1, 7, 10, 0, tzinfo=IST)  # a Wednesday, 10 am
SURE = 0.95


def parse(text, now=NOW):
    board = Switchboard()
    planner.register(board)
    return board.handle(text, now)


# Sentence, title, due time in India, reminders. Every one of these is unambiguous.
CLEAR = [
    ("dbms lab tomorrow 4 pm, remind me 30 min before", "dbms lab", "2026-01-08 16:00", [30]),
    ("dbms lab tomorrow 4 pm, remind me at least half an hour before", "dbms lab", "2026-01-08 16:00", [30]),
    ("remind me 30 min before the dbms lab tomorrow 4 pm", "dbms lab", "2026-01-08 16:00", [30]),
    ("DBMS Lab TOMORROW 4PM, Remind Me 1 hr 15 mins before", "DBMS Lab", "2026-01-08 16:00", [75]),
    ("lab tomorrow 4pm remind me before 15 minutes", "lab", "2026-01-08 16:00", [15]),
    ("dbms lab tomorrow 4 pm, don't remind me", "dbms lab", "2026-01-08 16:00", []),
    ("remind me tomorrow at 5 pm to call mom", "call mom", "2026-01-08 17:00", [0]),
    ("exam on 25 dec at 10 am, remind me 1 day before and 2 hours before", "exam", "2026-12-25 10:00", [1440, 120]),
    ("dentist day after tomorrow 16:30 with a 10 min reminder", "dentist", "2026-01-09 16:30", [10]),
    ("set a reminder for dentist on friday 5 pm, 1 hour early", "dentist", "2026-01-09 17:00", [60]),
    ("remind me in 20 minutes", "Reminder", "2026-01-07 10:20", [0]),
    ("remind me in an hour and a half to check the oven", "check the oven", "2026-01-07 11:30", [0]),
    ("standup at 9 am", "standup", "2026-01-08 09:00", []),
    ("lunch at noon", "lunch", "2026-01-07 12:00", []),
    ("dinner tomorrow at 8 in the evening", "dinner", "2026-01-08 20:00", []),
    ("tonight at 12 submit code", "submit code", "2026-01-08 00:00", []),
    ("meeting wednesday at 9 am", "meeting", "2026-01-14 09:00", []),
    ("project review in 3 days at 11 am", "project review", "2026-01-10 11:00", []),
    ("Exam Dec 25 2026 9.30 am", "Exam", "2026-12-25 09:30", []),
    ("meeting 2026-02-01 16:00", "meeting", "2026-02-01 16:00", []),
    ("tomorrow's lab at 2:15 p.m.", "lab", "2026-01-08 14:15", []),
    ("turn the lights on tomorrow at 7 pm", "turn the lights on", "2026-01-08 19:00", []),
]  # fmt: skip


@pytest.mark.parametrize(("text", "title", "due", "reminders"), CLEAR)
def test_clear_sentences(text, title, due, reminders):
    result = parse(text)

    assert result.title == title
    assert result.due_at == datetime.fromisoformat(due).replace(tzinfo=IST)
    assert result.has_time is True
    assert result.reminder_offsets_min == reminders
    assert result.confidence == SURE
    assert result.raw_text == text


@pytest.mark.parametrize(
    ("text", "title", "day"),
    [
        ("submit assignment by friday", "submit assignment", "2026-01-09"),
        ("SAT exam tomorrow", "SAT exam", "2026-01-08"),
        ("pay fees on the 5th", "pay fees", "2026-02-05"),
        ("exam 5 jan", "exam", "2027-01-05"),  # this year's has passed
        ("in 2 weeks renew passport", "renew passport", "2026-01-21"),
    ],
)
def test_date_without_a_time(text, title, day):
    result = parse(text)

    assert result.title == title
    assert result.due_at == datetime.fromisoformat(day).replace(tzinfo=IST)
    assert result.has_time is False
    assert result.confidence == SURE


@pytest.mark.parametrize(
    ("text", "due"),
    [
        ("gym at 4", "2026-01-07 16:00"),  # 4 am is outside 07:00-22:00
        ("gym at 8", "2026-01-07 20:00"),  # 8 am today has passed
        ("gym tomorrow at 8", "2026-01-08 08:00"),
        ("gym at 9:30", "2026-01-07 21:30"),
        ("gym at 10", "2026-01-07 22:00"),  # 22:00 itself is allowed
        ("gym at 7 tomorrow", "2026-01-08 07:00"),  # and so is 07:00
    ],
)
def test_hour_without_am_or_pm(text, due):
    result = parse(text)

    assert result.title == "gym"
    assert result.due_at == datetime.fromisoformat(due).replace(tzinfo=IST)
    assert result.has_time is True
    assert result.confidence < SURE


@pytest.mark.parametrize(
    "text",
    [
        "submit report tomorrow, remind me 30 min before",  # no time to count back from
        "standup today 9 am",  # already past
        "call dad tomorrow morning",  # no exact time
        "meeting next friday 3 pm",  # which friday?
        "lab 2-4 pm tomorrow",  # ranges are not supported
        "lab from 2 pm to 4 pm tomorrow",
        "gym every month at 7 pm",  # neither is repeating
        "finish 1/2 of assignment",  # not 1 February
        "fees due 31/2",  # no such date
        "hello how are you",
        "dentist the day after tomorrow around half past five",
        "gym every monday wednesday and friday at 6 am",  # the list needs commas
        "pay the bill tomorrow 5 pm, nudge me a day earlier",
        "walk tomorrow 6 pm in the evening",
    ],
)
def test_guesses_lower_the_confidence(text):
    assert parse(text).confidence < SURE


def test_reminder_is_kept_when_there_is_no_time():
    result = parse("submit report tomorrow, remind me 30 min before")

    assert result.has_time is False
    assert result.reminder_offsets_min == [30]


def test_task_without_a_date():
    result = parse("add task: read chapter 4")

    assert (result.title, result.due_at, result.has_time) == ("read chapter 4", None, False)


def test_knows_when_a_reminder_is_not_wanted():
    assert parse("lab tomorrow 4 pm, don't remind me").no_reminder
    assert not parse("lab tomorrow 4 pm").no_reminder


def test_duration():
    result = parse("study os for 2 hours tomorrow at 6 pm")

    assert (result.title, result.duration_min) == ("study os", 120)


def test_due_time_is_returned_in_utc():
    due_at = parse("dbms lab tomorrow 4 pm").due_at

    assert due_at.tzinfo is UTC
    assert due_at.isoformat() == "2026-01-08T10:30:00+00:00"


def test_uses_the_callers_timezone():
    new_york = datetime(2026, 1, 7, 10, 0, tzinfo=ZoneInfo("America/New_York"))

    assert parse("lab tomorrow 4 pm", new_york).due_at.isoformat() == "2026-01-08T21:00:00+00:00"


@pytest.mark.parametrize("text", ["", "   ", "tomorrow 4 pm"])
def test_nothing_to_add(text):
    assert parse(text) is None


@pytest.mark.parametrize(
    ("words", "seconds"),
    [
        ("in 30 seconds", 30),
        ("in 45 secs", 45),
        ("after a second", 1),
        ("in half a minute", 30),
        ("in 1 minute and 30 seconds", 90),
        ("in 2 min 10 sec", 130),
        ("in 1 hour 5 minutes 20 seconds", 3920),
    ],
)
def test_seconds_from_now(words, seconds):
    for text in (f"remind me to do something {words}", f"remind me {words} to do something"):
        result = parse(text)
        assert (result.title, result.reminder_offsets_min) == ("do something", [0])
        assert (result.due_at - NOW).total_seconds() == seconds
        assert (result.has_time, result.confidence) == (True, SURE)


def test_seconds_that_were_not_understood_are_a_doubt():
    assert parse("lab tomorrow 4 pm, remind me 30 seconds before").confidence < SURE
