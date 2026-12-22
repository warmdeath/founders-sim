"""What a course mission is, and how the pasted proof is checked."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, NamedTuple


class On(NamedTuple):
    """A step for one kind of computer only."""
    where: str                           # "windows", "mac", "linux", or "ubuntu" (= windows or linux)
    text: str


class Say(str):
    """A step that is a message to send to the agent, word for word. The browser gives it a copy button."""


HELLO = "hello founder\n"               # its git id is the same everywhere: the first proof that a command really ran

MACHINES = {"windows": "Windows with Ubuntu", "mac": "Mac", "linux": "Linux"}
LABELS = {"windows": "On Windows", "mac": "On a Mac", "linux": "On Linux", "ubuntu": "In Ubuntu"}


def machine_of(uname: str) -> str:
    """What `uname -sr` prints -> which machine. Inside Windows the kernel is Microsoft's own build of Linux."""
    text = uname.strip().lower()
    if text.startswith("darwin"):
        return "mac"
    if text.startswith("linux"):
        return "windows" if "microsoft" in text else "linux"
    return ""


def steps_for(steps: list, machine: str) -> list[str]:
    """Only the steps for this machine; if we don't know it yet, all of them, with a label."""
    out = []
    for step in steps:
        if isinstance(step, str):
            out.append(step)
        elif not machine:
            out.append(f"{LABELS[step.where]}:  {step.text}")
        elif step.where == machine or (step.where == "ubuntu" and machine != "mac"):
            out.append(step.text)
    return out


@dataclass(frozen=True)
class RealMission:
    id: str
    title: str
    why: str
    steps: list                          # what to do: text, a terminal line, On(...) or Say(...)
    ask: str                             # what to paste back
    check: Callable[[str], str]          # pasted text -> "" if right, else what is wrong
    files: tuple = ()                    # ((path, content), ...) to paste into an editor
    example: str = ""                    # a finished one to look at, not to paste
    place: str = "terminal"              # "terminal" (their own) or "app" (Claude in the browser, on the phone or desktop)
    tailor: Callable[["RealMission", dict], "RealMission"] | None = None    # rewrites it for the learner's own product


def equals(right: str, help_text: str) -> Callable[[str], str]:
    return lambda text: "" if right in text.lower() else help_text


def matches(pattern: str, help_text: str) -> Callable[[str], str]:
    return lambda text: "" if re.search(pattern, text) else help_text
