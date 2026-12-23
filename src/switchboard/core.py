"""The generic part. It knows nothing about tasks, dates or reminders."""

from collections.abc import Callable
from datetime import datetime

from switchboard.models import ActionResult

# A parser gets the text and the current time. It returns None for "not mine".
Parser = Callable[[str, datetime], ActionResult | None]


class Switchboard:
    def __init__(self) -> None:
        self._parsers: dict[str, Parser] = {}

    def register(self, action: str, parser: Parser) -> None:
        if action in self._parsers:
            raise ValueError(f"action already registered: {action}")
        self._parsers[action] = parser

    def handle(self, text: str, now: datetime) -> ActionResult | None:
        """Ask every parser and return the most confident answer.

        `now` must carry the user's timezone, e.g. datetime.now(ZoneInfo("Asia/Kolkata")).
        """
        if now.utcoffset() is None:
            raise ValueError("now needs a timezone")
        results = [parser(text, now) for parser in self._parsers.values()]
        understood = [result for result in results if result is not None]
        return max(understood, key=lambda result: result.confidence, default=None)
