"""What a course mission is, and how the pasted proof is checked."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class RealMission:
    id: str
    title: str
    why: str
    steps: list[str]                     # what to type in the REAL terminal, or do
    ask: str                             # what to paste back
    check: Callable[[str], str]          # pasted text -> "" if right, else what is wrong
    files: tuple = ()                    # ((path, content), ...) to paste into an editor
    example: str = ""                    # a finished one to look at, not to paste
    tailor: Callable[["RealMission", dict], "RealMission"] | None = None    # rewrites it for the learner's own product


def equals(right: str, help_text: str) -> Callable[[str], str]:
    return lambda text: "" if right in text.lower() else help_text


def matches(pattern: str, help_text: str) -> Callable[[str], str]:
    return lambda text: "" if re.search(pattern, text) else help_text
