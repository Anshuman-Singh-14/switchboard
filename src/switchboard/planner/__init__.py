"""Optional pack that teaches a Switchboard about tasks and reminders."""

from switchboard.core import Switchboard
from switchboard.planner.add_task import parse_add_task

__all__ = ["parse_add_task", "register"]


def register(board: Switchboard) -> None:
    board.register("add_task", parse_add_task)
