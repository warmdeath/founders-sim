"""What's current: the part of working with AI that changes fast, on one page.

The notebook teaches what lasts. Tools, names and buttons change every few months, so they
live here, together: per row the problem that stays, how it is solved now, and the month
somebody last checked it against the source. After STALE_MONTHS the page says so itself.

To refresh it: open every source, correct the `now` texts, then set CHECKED.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from .sources import SOURCES

CHECKED = "December 2026"
STALE_MONTHS = 3
REFRESH = "Check founders_sim/learn/current.py against its sources, correct what changed, and tell me what changed for me."


@dataclass(frozen=True)
class Practice:
    title: str
    lasts: str                           # the problem, which stays
    now: str                             # how it is solved today
    sources: tuple[str, ...]
    terms: tuple[str, ...] = ()          # notebook entries that belong to it


PRACTICES = [
    Practice("Where the agent works", "An agent needs a place with the files and tools of the job, and no more than that.",
             "Claude Code runs in the cloud (claude.ai/code, the phone or desktop app) or on your own computer (desktop app, editor, terminal). "
             "A cloud session starts from your repository on GitHub, on its own computer and its own branch.", ("cc_web_start", "cc_web")),
    Practice("How much it may do alone", "Decide before the work starts what needs your yes.",
             "Permission modes. In the cloud: Plan (waits for your approval), Accept edits, and Auto (a second model checks each action).",
             ("cc_modes", "cc_web_start"), ("plan_mode",)),
    Practice("Rules it can't argue with", "A wish can be ignored; a rule is checked by the program.",
             "Deny rules and hooks in .claude/settings.json. A cloud session follows the deny and ask rules in your repository, but not its "
             "allow rules.", ("cc_permissions", "cc_cloud_env", "cc_hooks"), ("hooks",)),
    Practice("What it knows at the start", "Every session starts empty. Write down what a newcomer would get wrong.",
             "CLAUDE.md for Claude Code, AGENTS.md for many other tools. The docs advise staying under 200 lines.", ("cc_memory", "aaif"), ("agents_md",)),
    Practice("What it has in mind", "Too much text makes answers worse and dearer. New subject, new conversation.",
             "/context shows what is loaded, /compact summarises, /clear starts fresh. All three work in cloud sessions too.",
             ("cc_web", "anthropic_context"), ("context_engineering",)),
    Practice("Saying what you want", "An agent builds what the words say. Written down, you can both check the result against it.",
             "A one-page spec in the repository; GitHub's Spec Kit is one of the tools that turn this into a fixed routine.", ("spec_kit",), ("spec_driven",)),
    Practice("Know-how you use often", "Explain a routine once, well, and reuse it.",
             "Skills: a folder with a SKILL.md, loaded only when a task needs it. Plugins bundle skills, hooks and connections.",
             ("cc_skills", "claude_code_features"), ("skills",)),
    Practice("Several agents at once", "Split the work so that nobody waits for or overwrites another. Reading the results stays your job.",
             "In the cloud every session has its own branch. On your own computer each agent gets a git worktree. Subagents do side jobs with a "
             "context of their own and hand back only the result.", ("cc_web_start", "cc_worktrees", "claude_code_features"),
             ("parallel_agents", "worktrees", "subagents")),
    Practice("Connecting it to your tools", "Every connection widens what it can do, and what can go wrong.",
             "MCP servers, called connectors in the Claude app. Connect only what the task needs, from makers you trust.", ("aaif", "owasp_agentic"), ("mcp",)),
    Practice("Work that starts by itself", "Automate only what you already understand by hand.",
             "Scheduled tasks in the cloud (formerly 'routines'): on a schedule, on a call from another program, or on a GitHub event. Research preview.",
             ("cc_routines",)),
    Practice("The law on AI", "Know which rules your product falls under before you build it.",
             "EU AI Act: since August 2026 people must be told when they deal with an AI. The high-risk rules were moved to December 2027 and August 2028.",
             ("ai_act_omnibus", "ai_act_gd"), ("eu_ai_act",)),
]


def age_in_months(today: date | None = None) -> int:
    then, now = datetime.strptime(CHECKED, "%B %Y"), today or date.today()
    return (now.year - then.year) * 12 + now.month - then.month


def freshness(today: date | None = None) -> str:
    """One honest line about how much to trust this page today."""
    age = age_in_months(today)
    if age < STALE_MONTHS:
        return f"Checked {CHECKED}. It asks to be checked again after {STALE_MONTHS} months."
    return f"Checked {CHECKED}, {age} months ago: treat the 'now' lines as old. In a founders-sim session, ask Claude: {REFRESH}"


def as_data() -> dict:
    """For the browser."""
    return {"note": freshness(), "stale": age_in_months() >= STALE_MONTHS,
            "rows": [{"title": p.title, "lasts": p.lasts, "now": p.now, "terms": list(p.terms),
                      "sources": [{"title": SOURCES[x].title, "url": SOURCES[x].url} for x in p.sources]} for p in PRACTICES]}
