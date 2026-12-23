"""The Founder's Notebook: unlocking terms and bash lessons, and the
screens that show them (notebook, glossary).

Every entry is ALSO written as a file in ~/company/notebook/, so the
player can `cat`, `grep -ri runway notebook/` and `ls` their knowledge.
"""
from __future__ import annotations

from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .terms import TERMS, TIERS, ORDER, Term
from .bash_lessons import LESSONS, LEVELS, Lesson
from .media import labs_for, media_text
from .subjects import CORE_SHELL, PILLARS, SUBJECTS, of_entry, of_term, tag

STATUS_MARK = {"mastered": "[good]●[/good]", "practiced": "[warn]◐[/warn]", "seen": "○", "unseen": "[dim]·[/dim]"}


class _Safe(dict):
    def __missing__(self, key):
        return "?"


def example_for(s, term: Term) -> str:
    from ..game.engine import example_vars
    try:
        return term.example.format_map(_Safe(example_vars(s.game)))
    except (ValueError, IndexError):
        return term.example


def term_text(s, term: Term) -> str:
    """Plain-text notebook entry (this is what lands in the file)."""
    related = ", ".join(TERMS[r].name for r in term.related if r in TERMS)
    return (f"# {term.name}\n\n"
            f"Subject: {SUBJECTS[of_term(term)].label} | Category: {term.category} | Curriculum stage {term.tier}: {TIERS[term.tier]}\n"
            f"LASTS: {shelf_text(term)}\n\n"
            f"WHAT IT IS\n{term.definition}\n\n"
            f"WHY IT MATTERS\n{term.why}\n\n"
            f"IN YOUR COMPANY (week {s.game.week})\n{example_for(s, term)}\n\n"
            + (f"GO DEEPER\n{term.deeper}\n\n" if term.deeper else "")
            + media_text(term.id)
            + sources_text(term) +
            f"RELATED: {related or '-'}\n")


SHELF_LABEL = {"principle": "principle", "practice": "current practice", "rules": "law & numbers"}


def shelf_text(term: Term) -> str:
    """How long this entry stays true - so the learner knows what is
    bedrock (learn it once) and what is a dated snapshot (re-check it)."""
    if term.shelf == "rules":
        return (f"law and numbers - the idea lasts, but rates, thresholds and deadlines change. Checked "
                f"{term.checked}; check the official source again before acting on it.")
    if term.shelf == "practice":
        return (f"current practice - the problem it solves is permanent; the tools, names and features change "
                f"fast (checked {term.checked or 'recently'}).")
    if term.sources:
        return (f"a principle - true in any year and any country. The numbers under GO DEEPER are a dated "
                f"snapshot (checked {term.checked}).")
    return "a principle - true in any year and any country. Learn it once."


def sources_text(term: Term) -> str:
    """'SOURCES (checked ...)' block for researched entries."""
    if not term.sources:
        return ""
    from .sources import SOURCES
    lines = [f"  - {SOURCES[i].title} [{SOURCES[i].kind}]\n    {SOURCES[i].url}" for i in term.sources]
    return f"SOURCES (checked {term.checked})\n" + "\n".join(lines) + "\n\n"


def lesson_text(lesson: Lesson) -> str:
    examples = "\n".join(f"  $ {cmd:<52} # {text}" for cmd, text in lesson.examples)
    return (f"# {lesson.title}\n\n"
            f"Subject: {SUBJECTS['terminal'].label} | Shell skill | Stage {lesson.level}: {LEVELS[lesson.level]}\n\n"
            f"WHAT IT DOES\n{lesson.what}\n\n"
            f"EXAMPLES\n{examples}\n\n"
            f"WORKING WITH AGENTS\n{lesson.tip}\n\n"
            f"TRY IT\n  $ {lesson.try_it}\n"
            + (f"\n{media_text('sh_' + lesson.id).rstrip()}\n" if media_text("sh_" + lesson.id) else ""))


def _write_entry(s, key: str, text: str) -> None:
    index = len(s.game.notebook)
    s.fs.write(s.path(f"notebook/{index:03d}_{key}.md"), text, force=True)


def learn(s, term_id: str, silent: bool = False) -> bool:
    """Unlock a vocabulary term. Returns True if it was new in this run.
    Prerequisite terms are unlocked quietly first, so the notebook never
    has a term whose building blocks are missing."""
    g = s.game
    if term_id not in TERMS or term_id in g.notebook:
        return False
    term = TERMS[term_id]
    added = []
    for need in term.needs:
        if need not in g.notebook and need in TERMS:
            learn(s, need, silent=True)
            added.append(TERMS[need].name)
    known_before = s.profile.term_status(term_id)
    g.notebook.append(term_id)
    s.profile.see(term_id)
    _write_entry(s, term_id, term_text(s, term))
    if silent or s.quiet_learning:
        return True
    if known_before == "mastered":
        s.show_later(f"{tag(of_term(term))} [dim]📓 {term.name} - you've mastered this. (`nb {term_id}` to reread)[/dim]")
        return True
    s.panels_shown += 1
    if s.panels_shown > 2:          # never a wall of definitions: the rest wait in the notebook
        s.show_later(f"{tag(of_term(term))} [dim]📓 Also new in your notebook: [/dim][term]{term.name}[/term][dim] - read it with `nb {term_id}`[/dim]")
        return True
    body = Text()
    body.append(term.definition + "\n\n")
    body.append("Why it matters: ", style="bold")
    body.append(term.why + "\n\n")
    body.append("Your company: ", style="bold")
    body.append(example_for(s, term))
    if added:
        body.append("\n\nBuilds on: " + ", ".join(added) + " (also added to your notebook)", style="dim")
    related = [TERMS[r].name for r in term.related if r in TERMS][:4]
    if term.deeper:
        body.append(f"\n\nMore depth (benchmarks, common mistakes): nb {term_id}", style="dim")
    if labs_for(term_id):
        body.append(f"\nSee it move: lab {labs_for(term_id)[0].id}", style="dim")
    if related:
        body.append("\nRelated: " + ", ".join(related), style="dim")
    subject = of_term(term)
    title = f"📓 {tag(subject)} · " + (f"New concept: {term.name}" if known_before == "unseen" else f"Again: {term.name}")
    s.show_later(Panel(body, title=title, subtitle=f"saved to notebook · nb {term_id}",
                     border_style=SUBJECTS[subject].style, title_align="left", subtitle_align="right"))
    return True


def learn_bash(s, lesson_id: str) -> bool:
    """File a shell lesson the first time the player uses the command. Only the short core also explains itself."""
    g = s.game
    key = "sh_" + lesson_id
    if lesson_id not in LESSONS or key in g.notebook:
        return False
    lesson = LESSONS[lesson_id]
    known_before = s.profile.bash_status(lesson_id)
    g.notebook.append(key)
    _write_entry(s, key, lesson_text(lesson))
    if s.quiet_learning:
        return True
    if known_before == "mastered" or lesson_id not in CORE_SHELL:
        return True
    body = Text()
    body.append(lesson.what + "\n")
    for cmd, text in lesson.examples[:3]:
        body.append(f"\n  $ {cmd}", style="bold magenta")
        body.append(f"   # {text}", style="dim")
    body.append("\n\nWith agents: ", style="bold")
    body.append(lesson.tip)
    s.show_later(Panel(body, title=f"🖥  {tag('terminal')} · Shell skill: {lesson.title}", subtitle=f"nb {lesson_id}" + (f" · man {lesson_id}" if lesson.man else ""),
                     border_style="magenta", title_align="left", subtitle_align="right"))
    return True


# ------------------------------------------------------------------ screens
def find_entries(s, query: str) -> list[str]:
    """Search unlocked entries by id, name or text."""
    q = query.lower().replace(" ", "_")
    hits = []
    for key in s.game.notebook:
        if key.startswith("sh_"):
            lesson = LESSONS[key[3:]]
            text = (lesson.id + " " + lesson.title + " " + lesson.what + " " + lesson.tip).lower()
        else:
            term = TERMS[key]
            text = (term.id + " " + term.name + " " + term.definition + " " + term.why).lower()
        if q in key.lower() or query.lower() in text:
            hits.append(key)
    return hits


def show_entry(s, key: str) -> None:
    if key.startswith("sh_"):
        s.io.print(Panel(Text(lesson_text(LESSONS[key[3:]])), border_style="magenta"))
    else:
        term = TERMS[key]
        status = s.profile.term_status(key)
        s.io.print(Panel(Text(term_text(s, term)), border_style=SUBJECTS[of_term(term)].style, subtitle=f"status: {status}"))


def notebook_overview(s):
    g = s.game
    table = Table(title=f"Founder's Notebook - {len(g.notebook)} entries this run", title_justify="left",
                  box=None, padding=(0, 2))
    table.add_column("#", style="dim", justify="right")
    table.add_column("entry")
    table.add_column("subject")
    table.add_column("status")
    for i, key in enumerate(g.notebook, 1):
        if key.startswith("sh_"):
            lesson = LESSONS[key[3:]]
            table.add_row(str(i), f"[cmd]{lesson.title}[/cmd]", tag("terminal"), STATUS_MARK[s.profile.bash_status(lesson.id)])
        else:
            term = TERMS[key]
            table.add_row(str(i), f"[term]{term.name}[/term]", tag(of_entry(key)), STATUS_MARK[s.profile.term_status(key)])
    hint = Text("nb <word> opens an entry · nb search <text> searches · files live in ~/company/notebook "
                "(try: grep -ril runway notebook)", style="dim")
    return Group(table, hint)


def subject_bars(p, width: int = 12) -> Text:
    """One progress bar per pillar, so you can see which skill lags behind."""
    out, progress = Text(), p.by_subject()
    for key in PILLARS:
        x = progress[key]
        filled = int(width * x["mastered"] / x["total"])
        out.append(f"{SUBJECTS[key].label:<9}", style=f"bold {SUBJECTS[key].style}")
        out.append("█" * filled + "░" * (width - filled), style=SUBJECTS[key].style)
        out.append(f"  {x['mastered']:>3}/{x['total']:<3} mastered   ")
        out.append(SUBJECTS[key].about + "\n", style="dim")
    return out


def glossary(s, only: str = ""):
    """The curriculum map: every term by stage, coloured by mastery.
    `only` limits it to one subject. The shell skills show up only when asked for."""
    p = s.profile
    parts = []
    counts = p.counts()
    parts.append(Text.from_markup(
        "[title]Curriculum progress[/title]   (one subject only: glossary agents | startup | terminal)"))
    parts.append(subject_bars(p))
    parts.append(Text.from_markup(
        f"Vocabulary: {counts['mastered']}/{counts['terms']} terms mastered, {counts['practiced']} practiced, "
        f"{counts['seen']} seen\n"
        f"[good]●[/good] mastered (used/answered correctly twice)   [warn]◐[/warn] practiced   ○ seen   [dim]· not met yet[/dim]\n"
        f"Unmarked terms are principles that hold in any year.  [dim]~[/dim] current practice (tools change)   "
        f"[dim]§[/dim] law & numbers (re-check before acting)\n"))
    for tier, title in TIERS.items():
        terms = [t for t in TERMS.values() if t.tier == tier and only in ("", of_term(t))]
        if not terms:
            continue
        subject = of_term(terms[0])          # a stage never mixes subjects (a test checks this)
        mastered = sum(p.term_status(t.id) == "mastered" for t in terms)
        cells = []
        for t in terms:
            status = p.term_status(t.id)
            in_run = t.id in s.game.notebook
            name = t.name if status != "unseen" or in_run else f"[dim]{t.name}[/dim]"
            mark = {"rules": " [dim]§[/dim]", "practice": " [dim]~[/dim]"}.get(t.shelf, "")
            cells.append(f"{STATUS_MARK[status]} {name}{mark}")
        grid = Table.grid(padding=(0, 3))
        for _ in range(3):
            grid.add_column()
        for i in range(0, len(cells), 3):
            grid.add_row(*(cells[i:i + 3] + [""] * 3)[:3])
        parts.append(Panel(grid, title=f"{tag(subject)} · Stage {tier}: {title}  ({mastered}/{len(terms)})",
                           title_align="left", border_style=SUBJECTS[subject].style))
    if only != "terminal":
        return Group(*parts)
    grid = Table.grid(padding=(0, 3))
    for _ in range(4):
        grid.add_column()
    cells = [f"{STATUS_MARK[p.bash_status(l.id)]} {l.id}" for l in LESSONS.values()]
    for i in range(0, len(cells), 4):
        grid.add_row(*(cells[i:i + 4] + [""] * 4)[:4])
    parts.append(Panel(grid, title=f"{tag('terminal')} · Shell skills (in teaching order)", title_align="left",
                       border_style=SUBJECTS["terminal"].style))
    return Group(*parts)


def weakest_terms(s, limit: int = 5, subject: str = "") -> list[str]:
    """Terms worth practising next: struggled first, then seen-not-mastered."""
    p = s.profile
    out = p.struggling()
    for term in ORDER:
        if term in s.game.notebook and p.term_status(term) in ("seen", "practiced") and term not in out:
            out.append(term)
    return [t for t in out if subject in ("", of_term(TERMS[t]))][:limit]
