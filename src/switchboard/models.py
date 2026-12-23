from pydantic import AwareDatetime, BaseModel, Field, NonNegativeInt, PositiveInt


class ActionResult(BaseModel):
    """What switchboard understood from one piece of text."""

    action: str
    title: str
    # AwareDatetime rejects times without a timezone, so "4 pm where?" can't happen.
    due_at: AwareDatetime | None = None
    has_time: bool = False
    reminder_offsets_min: list[NonNegativeInt] = Field(default_factory=list)
    duration_min: PositiveInt | None = None
    confidence: float = Field(ge=0, le=1)
    raw_text: str
