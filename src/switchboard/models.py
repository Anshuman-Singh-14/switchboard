from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, NonNegativeInt, PositiveInt


class ActionResult(BaseModel):
    """What switchboard understood from one piece of text."""

    action: str
    title: str
    # AwareDatetime rejects times without a timezone, so "4 pm where?" can't happen.
    due_at: AwareDatetime | None = None
    has_time: bool = False
    reminder_offsets_min: list[NonNegativeInt] = Field(default_factory=list)
    no_reminder: bool = False  # they asked not to be reminded
    duration_min: PositiveInt | None = None
    # Weekdays it comes back on: 0 is Monday, 6 is Sunday. Empty means it doesn't repeat.
    repeat_days: list[Annotated[int, Field(ge=0, le=6)]] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    raw_text: str
