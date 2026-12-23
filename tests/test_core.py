from datetime import UTC, datetime

import pytest

from switchboard import ActionResult, Switchboard

NOW = datetime(2026, 1, 7, tzinfo=UTC)


def parser_with(confidence):
    def parse(text, now):
        return ActionResult(action="demo", title=text, confidence=confidence, raw_text=text)

    return parse


def test_most_confident_parser_wins():
    board = Switchboard()
    board.register("unsure", parser_with(0.2))
    board.register("sure", parser_with(0.9))
    board.register("not mine", lambda text, now: None)

    assert board.handle("hi", NOW).confidence == 0.9


def test_returns_none_when_nobody_understands():
    assert Switchboard().handle("hi", NOW) is None


def test_rejects_duplicate_actions():
    board = Switchboard()
    board.register("demo", parser_with(0.5))

    with pytest.raises(ValueError, match="already registered"):
        board.register("demo", parser_with(0.5))


def test_rejects_a_time_without_a_timezone():
    with pytest.raises(ValueError, match="timezone"):
        Switchboard().handle("hi", datetime(2026, 1, 7))
