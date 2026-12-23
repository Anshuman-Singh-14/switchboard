from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from switchboard import ActionResult

VALID = {
    "action": "add_task",
    "title": "dbms lab",
    "due_at": "2026-01-02T10:30:00Z",
    "has_time": True,
    "reminder_offsets_min": [30],
    "duration_min": None,
    "confidence": 0.9,
    "raw_text": "dbms lab tomorrow 4 pm, remind me 30 min before",
}


def test_accepts_a_valid_result():
    result = ActionResult.model_validate(VALID)

    assert result.due_at == datetime(2026, 1, 2, 10, 30, tzinfo=UTC)
    assert result.reminder_offsets_min == [30]


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [("confidence", 1.5), ("due_at", "2026-01-02T10:30:00")],
)
def test_rejects_bad_values(field, bad_value):
    with pytest.raises(ValidationError):
        ActionResult.model_validate(VALID | {field: bad_value})
