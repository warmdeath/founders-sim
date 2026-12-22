"""The two pillars the game teaches, the optional library, and which one everything belongs to.

You practise both pillars at the same time, because real founders do. But each
has its own name, colour and progress bar, so you always know WHICH skill you
are training:

    AGENTS     working with AI: directing and checking agents
    STARTUP    customers, money, investors

    TERMINAL   the library: real bash, for when you need it. It is never a mission, a
               challenge or a tip, and only the short CORE_SHELL gets a pop-up.

This file is the only place that decides who belongs where. Screens ask
`tag()`, `of_term()` or `COMMANDS`; they never decide for themselves.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Subject:
    label: str      # the word shown on screen (never colour alone: some people can't see it)
    style: str      # rich colour
    about: str


SUBJECTS: dict[str, Subject] = {
    "agents": Subject("AGENTS", "dark_orange", "directing and checking AI agents"),
    "startup": Subject("STARTUP", "cyan", "customers, money, investors"),
    "terminal": Subject("TERMINAL", "magenta", "optional library: real bash"),
}
PILLARS = ("agents", "startup")

# What everyone who works with agents needs from the shell: move, look, read, and see or undo what an agent changed.
CORE_SHELL = ("cd", "ls", "cat", "git_status", "git_diff", "git_undo")


def tag(subject: str) -> str:
    """Rich markup for a label, e.g. a magenta 'TERMINAL'. Empty for things without a subject."""
    if not subject:
        return ""
    x = SUBJECTS[subject]
    return f"[bold {x.style}]{x.label}[/bold {x.style}]"


def of_term(term) -> str:
    """Vocabulary is about agents or about startups (bash has lessons, not terms)."""
    return "agents" if term.category == "ai" else "startup"


def of_entry(key: str) -> str:
    """The subject of a notebook key: 'sh_grep' is a shell lesson, 'runway' a term."""
    from .terms import TERMS
    return "terminal" if key.startswith("sh_") else of_term(TERMS[key])


# Every game command: (subject, what you would do in real life instead).
# These commands are NOT Linux programs. Their manual page says so, so nobody
# goes looking for `pitch` on a real computer. "" = a control of the game itself.
COMMANDS: dict[str, tuple[str, str]] = {
    # ------------------------------------------------------------- agents
    "spec": ("agents", "A spec is a text file you write in any editor, for example `nano spec.md`. Nothing scores it for you: "
                       "ask a colleague, or a second agent, what is unclear or missing."),
    "agent": ("agents", "Start a coding agent inside your project folder - for example `claude` (Claude Code) or `codex` "
                        "(OpenAI Codex) - and ask it to read your spec file and carry it out. Tool names change; the "
                        "routine (spec, run, check) stays."),
    "review": ("agents", "`git diff` shows exactly what the agent changed. Read it, and run the project's tests yourself "
                         "(for example `python3 -m pytest`). Teams do this in a pull request."),
    "merge": ("agents", "`git merge <branch>`, or the Merge button of a pull request on GitHub. Customers get it when "
                        "that version is deployed."),
    "fix": ("agents", "Give the agent one bug at a time, with the steps to reproduce it. Ask for a test that fails first, "
                      "then for the fix that makes it pass."),
    "refactor": ("agents", "Ask an agent to improve the structure without changing behaviour, in small commits, running the "
                           "tests after each one."),
    "upgrade": ("agents", "There is no single command: you write a project memory file (AGENTS.md or CLAUDE.md), add tests, "
                          "run them automatically on every change (CI), and limit what the agent may do."),
    # ------------------------------------------------------------ startup
    "status": ("startup", "Founders keep a one-page overview in a spreadsheet or dashboard and look at it every week."),
    "metrics": ("startup", "The numbers come from your payment provider, bank account and analytics, often joined in a spreadsheet."),
    "goals": ("startup", "Write down what success means, with a number and a date, and check it regularly."),
    "dash": ("startup", "Same as `metrics`: a spreadsheet or an analytics dashboard."),
    "map": ("startup", "There is no such command, but the journey it describes is the real one (sources: `map sources`)."),
    "idea": ("startup", "A decision, not a command: write down which problem you chose and the evidence for it."),
    "interview": ("startup", "A real conversation of about half an hour, in person or on a call. Take notes in a file: then "
                             "`grep` works on them exactly as it does here."),
    "growth": ("startup", "Ask new customers where they found you and leaving customers why they go; compare with your analytics."),
    "price": ("startup", "You change it on your website and in your payment provider, and tell existing customers beforehand."),
    "ads": ("startup", "You set a daily or weekly budget in an advertising platform."),
    "content": ("startup", "You write, film or post something useful for your customers, week after week."),
    "launch": ("startup", "You announce the product where your customers already are: communities, launch sites, press, email."),
    "outbound": ("startup", "You research companies and write to the right person yourself. Check the privacy rules first."),
    "sales": ("startup", "Calls, demos and follow-ups, tracked in a CRM or a simple spreadsheet."),
    "deck": ("startup", "You make about ten slides with any presentation tool."),
    "network": ("startup", "You go to events and ask people you know for introductions."),
    "pitch": ("startup", "A meeting with an investor, usually the first of several over weeks or months."),
    "ts": ("startup", "A term sheet arrives as a document. Have a lawyer read it before you negotiate or sign."),
    "captable": ("startup", "A spreadsheet or a cap table tool, kept in line with the official company records."),
    "waterfall": ("startup", "A spreadsheet - and a lawyer, because the exact contract terms decide who gets paid what."),
    "loan": ("startup", "You apply at a bank or lender with your accounts and forecasts; approval takes time."),
    "mna": ("startup", "Conversations with buyers over months, with lawyers and advisors at your side."),
    "hire": ("startup", "Interviews, an offer, and an employment contract that follows labour law."),
    "fire": ("startup", "A serious legal step with notice periods and rules: get advice first."),
    "inbox": ("startup", "Your email program."),
    "reply": ("startup", "Your email program."),
    "rest": ("startup", "Time off that you really take."),
    "crunch": ("startup", "Working nights. It has the same price in real life."),
    # ------------------------------------------------------ the game itself
    "next": ("", "Time passes by itself."),
    "tutor": ("", "It guides you through this game."),
    "notebook": ("", "Keep your own notes as text files: `grep -ri runway notes/` works on any computer."),
    "course": ("", "It leads out of this game: its missions happen in the Claude app and on GitHub."),
    "glossary": ("", "It shows your progress in this game."),
    "lab": ("", "It belongs to the lessons of this game."),
    "videos": ("", "The links it prints are real: open them in any browser."),
    "quiz": ("", "It practises the vocabulary of this game."),
    "challenges": ("", "It lists the puzzles of this game."),
    "answer": ("", "It checks the puzzles of this game."),
    "help": ("", "Real bash has a `help` too, but it only explains bash's own built-in commands (`help cd`). For programs "
                 "use `man <command>` or `<command> --help`."),
    "save": ("", "Real files are saved by your editor (in nano: Ctrl+O)."),
    "quit": ("", "`exit` or Ctrl+D closes a real terminal session."),
}


def manual_section(name: str) -> str:
    """The last section of a game command's manual page."""
    subject, real_life = COMMANDS[name]
    label = f" ({SUBJECTS[subject].label})" if subject else ""
    return (f"GAME COMMAND{label}\n       `{name}` is part of Founder's Sim. It is not a Linux command and will not work in a "
            f"real terminal.\n\nIN REAL LIFE\n       {real_life}")
