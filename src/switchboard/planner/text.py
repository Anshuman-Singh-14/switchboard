"""Small helpers shared by the planner's parsing steps."""

import re


def take(pattern: str, text: str) -> tuple[re.Match[str] | None, str]:
    """Find a pattern and cut it out. Returns the match and the remaining text."""
    match = re.search(pattern, text, re.IGNORECASE)
    if match is None:
        return None, text
    return match, f"{text[: match.start()]} {text[match.end() :]}"
