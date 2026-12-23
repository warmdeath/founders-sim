"""What the learner is building in the course: their own product, or the worked example.

The course asks once, just before the first mission that needs it (1.2), and keeps the
three answers in the profile. Missions that hand out files then hand out files about
THAT product. The exam planner is the example: it shows what a finished spec looks
like, and whoever has no idea yet can practise with it and switch later.

The three answers are the only thing about the real product the game ever stores.
"""
from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).parent
SPEC_TEXT = (HERE / "product_spec.md").read_text(encoding="utf-8")            # the example, finished
SPEC_TEMPLATE = (HERE / "spec_template.md").read_text(encoding="utf-8")       # the learner's own, with questions

EXAMPLE = {"name": "The sealed letter", "who": "students with an exam date and trouble keeping going",
           "what": "An exam planner for students: you seal a letter to yourself, do the work, and open it."}

# (field, question, longest answer)
QUESTIONS = [
    ("name", "What is it called? A working title is fine:", 60),
    ("who", "Who is it for? Name people you could go and talk to, not 'everyone':", 120),
    ("what", "What does it do for them? One sentence:", 200),
]


def chosen(profile) -> str:
    """"own", "example", or "" when the course has not asked yet."""
    if profile.product.get("name"):
        return "own"
    # Before the course asked, everybody got the planner in mission t2.5 (then 2.5): whoever did it keeps it.
    return "example" if profile.product.get("example") or "t2.5" in profile.course else ""


def current(profile) -> dict:
    """The product to talk about: {} when nothing is chosen yet."""
    return {"own": profile.product, "example": EXAMPLE, "": {}}[chosen(profile)]


def clean(text: str, longest: int) -> str:
    """One tidy line: the answer lands in files the learner copies."""
    return " ".join(text.split())[:longest].strip()


def use_example(profile) -> None:
    profile.product = {"example": True}


def use_own(profile, answers: dict) -> bool:
    """Store the learner's own product. False (and nothing stored) if an answer is missing."""
    tidy = {field: clean(answers.get(field, ""), longest) for field, _, longest in QUESTIONS}
    if not all(tidy.values()):
        return False
    profile.product = tidy
    return True


def spec_for(own: dict) -> str:
    """The one-page template with the three answers filled in; the other questions stay open."""
    answers = {"# NAME": "# " + own["name"], "WHAT": own["what"], "WHO": own["who"]}
    return "\n".join(answers.get(line, line) for line in SPEC_TEMPLATE.splitlines()) + "\n"
