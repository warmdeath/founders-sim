"""The game's own commands (status, interview, agent, pitch, next ...).

Each is a small function `cmd_xxx(ctx)` that parses its arguments and
calls into the game modules. They are registered next to the bash
commands, so they can be piped and redirected too:

    metrics | grep -i runway
    sales > reports/pipeline.txt
"""
from __future__ import annotations

import textwrap

from rich.console import Group
from rich.markup import escape as rich_escape
from rich.table import Table
from rich.text import Text

from ..vfs import COMPANY, VFSError
from ..shell.interpreter import Ctx, Shell
from ..learn import notebook, missions, product, roadmap, situations
from ..learn.terms import TERMS
from ..learn.bash_lessons import LESSONS
from ..learn.roadmap_types import MACHINES, Say
from ..learn.subjects import SUBJECTS, manual_section, tag
from .state import STAGES
from .scenarios import scenario_of, shown_ideas
from .session import Session, money
from . import engine, agents, codebase, customers, funding, events, quiz, files


def S(ctx: Ctx) -> Session:
    return ctx.sh.session


def key_of(arg: str) -> str:
    """'investors/angel_rossi.txt' -> 'angel_rossi' (so paths and bare names both work)."""
    name = arg.rstrip("/").rpartition("/")[2]
    for ext in (".txt", ".md", ".deal"):
        if name.endswith(ext):
            name = name[:-len(ext)]
    return name


def usage(ctx: Ctx, text: str) -> int:
    ctx.err(f"usage: {text}\nTry `man {ctx.name}` for details.")
    return 2


def spark(values: list[float], width: int = 30) -> str:
    """A tiny text chart: ▁▂▃▅▇"""
    values = values[-width:]
    if not values:
        return ""
    lo, hi = min(values), max(values)
    blocks = "▁▂▃▄▅▆▇█"
    return "".join(blocks[int((v - lo) / (hi - lo) * 7) if hi > lo else 0] for v in values)


def learn_some(s: Session, terms: list[str], limit: int = 2) -> None:
    """Teach at most `limit` new terms at once - never a wall of definitions."""
    shown = 0
    for term in terms:
        if term not in s.game.notebook:
            s.learn(term)
            shown += 1
            if shown >= limit:
                break


def maybe_win(s: Session) -> None:
    """After an action that may have fulfilled a win condition."""
    g = s.game
    if not g.flags.pop("new_win", 0) or g.ended:
        return
    s.flush_learning()
    path = g.won_paths[-1]
    text = {"profitable": f"{g.company} is PROFITABLE: eight straight weeks of revenue above costs. You answer to nobody.",
            "raised": f"You closed a priced funding round for {g.company}. Professional investors bet real money on you."}[path]
    s.panel(f"[bold]{text}[/bold]\n\nThis is a win condition. You can end the run here (and see your debrief), "
            "or keep building toward another outcome.", "🏆 Victory", "green")
    if s.io.choose("What now?", ["End the run here and see my debrief", "Keep playing"]) == 0:
        g.ended = path


# ================================================================= overview
def cmd_status(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    m = engine.metrics(g)
    sc = scenario_of(g)
    t = Table.grid(padding=(0, 3))
    t.add_column(); t.add_column(); t.add_column(); t.add_column()
    energy_style = "good" if g.energy > 60 else ("warn" if g.energy > 30 else "bad")
    runway_style = "good" if m["runway"] > 9 else ("warn" if m["runway"] > 4 else "bad")
    t.add_row("Cash", f"[money]{money(g.cash)}[/money]", "Runway", f"[{runway_style}]{engine.fmt_runway(m)}[/{runway_style}]")
    t.add_row("MRR", money(m["mrr"]), "Customers", f"{m['customers']:.0f}")
    t.add_row("Hours left", f"{g.hours:g} of {g.hours_max:g}", "Energy/morale", f"[{energy_style}]{g.energy:.0f}/100[/{energy_style}]")
    t.add_row("Reputation", f"{g.reputation:.0f}/100", "You own", f"{m['founder_pct'] * 100:.1f}%")
    t.add_row("Product fit", f"{m['fit']:.0f}/100", "Quality", f"{m['quality']:.0f}/100")
    todo = []
    pending = [r.id for r in g.runs if not r.merged and not r.discarded]
    if pending:
        todo.append(f"agent runs to review/merge: {', '.join(pending)}")
    open_ts = [x.id for x in funding.open_termsheets(g)]
    if open_ts:
        todo.append(f"term sheets: {', '.join(open_ts)}")
    waiting = [e for e in g.emails if e.kind == "decision" and not e.done and e.ref != "offer"]
    if waiting:
        todo.append(f"{len(waiting)} email(s) need a `reply`")
    if funding.current_offer(g):
        todo.append("an acquisition offer is on the table (`mna`)")
    open_ch = [c for c, v in g.challenges.items() if v == "open"]
    if open_ch:
        todo.append(f"challenges: {', '.join(open_ch)}")
    target = engine.win_targets(g)["profit_mrr"]
    t.add_row("Win target", f"MRR {money(target)}", "Progress", f"{min(100, m['mrr'] / target * 100):.0f}%  (`goals`)")
    body = Group(t, Text("\n" + ("Waiting for you: " + "; ".join(todo) if todo else "Nothing waiting. `tutor` suggests a next step."),
                         style="dim"))
    from rich.panel import Panel
    ctx.show(Panel(body, title=f"{g.company} · {sc.tagline} · week {g.week}/{g.max_weeks}", border_style="cyan",
                   title_align="left"))
    learn_some(s, ["cash", "runway", "burnout"], 1)


def metrics_rows(g) -> list[tuple[str, str, str]]:
    m = engine.metrics(g)
    sc = scenario_of(g)
    pct = lambda x: f"{x * 100:.1f}%"
    rows = [
        ("Cash", money(g.cash), "money in the bank"),
        ("Revenue / month", money(m["revenue_month"]), "what customers pay you"),
        ("Costs / month", money(m["costs_month"]), "gross burn: everything you spend"),
        ("Net burn / month", money(m["burn"]), "costs - revenue"),
        ("Runway", engine.fmt_runway(m), "cash / net burn"),
        ("Profit / month", money(m["profit_month"]), "revenue - costs"),
        ("MRR", money(m["mrr"]), "monthly recurring revenue"),
        ("ARR", money(m["arr"]), "MRR x 12"),
        ("MRR growth (MoM)", f"{m['growth'] * 100:+.1f}%", "vs. four weeks ago"),
        ("Paying customers", f"{m['customers']:.0f}", f"of {sc.som[0]:,} obtainable (SOM)"),
        ("New / churned last week", f"+{g.last_new:.0f} / -{g.last_churned:.0f}", ""),
        ("Churn (monthly)", pct(m["churn"]), "share of customers leaving per month"),
        ("ARPU", f"€{m['arpu']:.2f}", "revenue per customer per month"),
        ("Gross margin", pct(m["margin"]), "(revenue - COGS) / revenue"),
        ("COGS per customer", f"€{m['cogs_pc']:.2f}", "monthly cost to serve one customer"),
        ("CAC", money(m["cac"]) if m["cac"] else "n/a", "marketing spend / new customers (4 weeks)"),
        ("LTV", money(m["ltv"]), "ARPU x margin / churn"),
        ("LTV:CAC", f"{m['ltv_cac']:.1f}" if m["cac"] else "n/a", "3+ is healthy, below 1 loses money"),
        ("CAC payback", f"{m['payback']:.1f} months" if m["payback"] else "n/a", "months to earn back CAC"),
        ("Burn multiple", f"{m['burn_multiple']:.1f}" if m["burn_multiple"] else "n/a", "net burn / net new ARR"),
        ("Product-market fit", f"{m['fit']:.0f}/100", "do shipped features match real needs?"),
        ("Product quality", f"{m['quality']:.0f}/100", f"{g.prod_bugs:.0f} bugs live, debt {g.debt:.0f}/100"),
        ("Moat", f"{m['moat'] * 100:.0f}/100", "how hard you are to copy or leave"),
        ("Competitive pressure", f"{g.competitor * 100:.0f}/100", sc.competitor),
        ("Pipeline (weighted)", money(engine.pipeline_value(g)), "open B2B deals x odds, per month"),
        ("Est. valuation (pre-money)", money(m["valuation"]), f"stage: {engine.stage_name(m)}"),
        ("Founder ownership", pct(m["founder_pct"]), f"raised so far: {money(g.total_raised)}"),
        ("Loans outstanding", money(m["loan_balance"]), f"payments {money(m['loan_weekly'])}/week"),
    ]
    return rows


def cmd_map(ctx: Ctx):
    """`map`: the real-world journey of a solo founder, and where you are on it."""
    from ..learn import founder_map
    from ..learn.sources import SOURCES, CHECKED
    s = S(ctx)
    arg = ctx.args[0] if ctx.args else ""
    if arg == "sources":
        ctx.line(f"Sources behind the curriculum and the map (checked {CHECKED}):")
        for key, src in SOURCES.items():
            ctx.line(f"  {key:<20} [{src.kind}] {src.title}\n  {'':<20} {src.url}")
        return 0
    if arg:
        if not arg.isdigit() or not 1 <= int(arg) <= len(founder_map.PHASES):
            return usage(ctx, f"map [1-{len(founder_map.PHASES)}|sources]")
        for line in founder_map.phase_lines(int(arg) - 1):
            ctx.line(line)
        return 0
    for line in founder_map.overview_lines(s.game):
        ctx.line(line)


def cmd_course(ctx: Ctx):
    """`course`: the two pillars, their missions for your own product, the drills here, and the library."""
    s = S(ctx)
    args = list(ctx.args)
    if not args:
        return course_overview(ctx, s)
    if args[0] == "drill":
        return course_drill(ctx, s, args[1] if len(args) > 1 else "")
    if args[0] == "done":
        return course_done(ctx, s, args[1] if len(args) > 1 else "", " ".join(args[2:]))
    if args[0] == "product" and args[1:] in ([], ["change"]):
        return course_product(ctx, s, change=len(args) > 1)
    if args[0] == "example":
        ctx.out(product.SPEC_TEXT)
        return 0
    if args[0] in roadmap.MISSIONS:
        return course_mission(ctx, s, roadmap.MISSIONS[args[0]])
    if args[0] in roadmap.BY_KEY:
        return course_stage(ctx, s, roadmap.BY_KEY[args[0]])
    if args[0] == "library":
        return course_library(ctx, s)
    if args[0] == "current":
        return course_current(ctx, s)
    return usage(ctx, "course [stage | mission | done <mission> | drill <drill> | product [change] | example | current | library]    "
                      "for example: course 1, course 1.1, course drill d2")


def course_overview(ctx: Ctx, s: Session) -> int:
    p = s.profile
    ctx.line("The course: two pillars, and one small real product you build along the way.")
    if product.chosen(p):
        ctx.line(f"You are building: {product.current(p)['name']}   (course product)")
    for pillar, title in roadmap.PILLARS.items():
        ctx.line(f"\n{title}")
        if pillar == "startup":
            known = p.by_subject()["startup"]
            ctx.line(f"    Learned by playing this game: {known['mastered']} of {known['total']} words mastered   (glossary startup)")
        for st in roadmap.STAGES:
            if st.pillar == pillar:
                ctx.line(f" {st.n}  {st.title:<22}{_counts(p, st)}")
    ctx.line("\nWHAT'S CURRENT: how these things are done today, and when that was checked   (course current)")
    ctx.line("LIBRARY, optional: the terminal, git by hand, Claude Code in a terminal     (course library)")
    ctx.line("\n'planned' means not built yet. Open a stage:  course 1")
    m = roadmap.next_mission(p)
    if m:
        ctx.line(f"Next for your own product:    course {m.id}   {m.title}")
    return 0


def _counts(profile, st) -> str:
    p = roadmap.progress(profile, st)
    if st.state == "planned":
        return "planned"
    return ", ".join(f"{p[k]}/{p[k + '_total']} {k}" for k in ("missions", "drills", "ideas", "lessons") if p[k + "_total"])


def course_library(ctx: Ctx, s: Session) -> int:
    ctx.line("The library: optional. Take a book from it on the day you need it.\n")
    for st in roadmap.LIBRARY:
        ctx.line(f" {st.n}  {st.title:<28}{_counts(s.profile, st)}")
    ctx.line("\nOpen a shelf:  course t1")
    ctx.line("\nThe only commands worth knowing without the library:")
    for cmd, what in (("cd <folder>", "go somewhere"), ("ls", "what is here?"), ("cat <file>", "read a file"), ("Ctrl+C", "stop a program that hangs"),
                      ("git status", "did anything change?"), ("git diff", "what exactly changed?"), ("git restore <file>", "throw an unsaved change away")):
        ctx.line(f"  {cmd:<20} {what}")
    return 0


def course_current(ctx: Ctx, s: Session) -> int:
    from ..learn import current
    from ..learn.sources import SOURCES
    ctx.line("What's current: how working with AI is done today\n")
    ctx.line(textwrap.fill(current.freshness(), 78))
    for x in current.PRACTICES:
        ctx.line(f"\n{x.title.upper()}")
        _para(ctx, "Lasts", x.lasts)
        _para(ctx, "Now", x.now)
        ctx.line("          " + "\n          ".join(SOURCES[i].url for i in x.sources))
    return 0


def _para(ctx: Ctx, label: str, text: str) -> None:
    ctx.line(textwrap.fill(f"{label:<10}{text}", 78, subsequent_indent=" " * 10, break_on_hyphens=False, break_long_words=False))


def course_stage(ctx: Ctx, s: Session, st) -> int:
    from ..learn.sources import SOURCES
    p = s.profile
    ctx.line(f"{'Library' if st.pillar == 'terminal' else 'Stage'} {st.n}: {st.title}\n")
    for label, text in (("Picture", st.picture), ("Goal", st.goal), ("Lasts", st.lasts), ("Tools now", st.tools), ("In game", st.game), ("Yours", st.yours),
                        ("Example", st.example and "the exam planner: " + st.example)):
        if text:
            _para(ctx, label, text)
    if st.state == "planned":
        ctx.line("\nThis stage is planned, not built yet.")
        return 0
    mark = lambda ok: "✔" if ok else "○"
    if st.missions:
        ctx.line("\nMISSIONS in your own terminal" if st.pillar == "terminal" else "\nMISSIONS for your own product, in the Claude app")
        for m in st.missions:
            ctx.line(f"  {mark(m.id in p.course)} {m.title:<52}course {m.id}")
    if st.drills:
        ctx.line("\nDRILLS here: small disasters, safe to fail")
        for d in st.drills:
            ctx.line(f"  {mark(p.mechanics.get('challenge_' + d))} {missions.BY_ID[d].title:<52}course drill {d}")
    if st.ideas:
        ctx.line("\nIDEAS here: learned in the game; open one with  nb <word>")
        for x in st.ideas:
            ctx.line(f"  {mark(p.term_status(x) in ('practiced', 'mastered'))} {TERMS[x].name:<52}nb {x}")
    if st.lessons:
        todo = [x for x in st.lessons if p.bash_status(x) not in ("practiced", "mastered")]
        ctx.line(f"\nTERMINAL ({len(st.lessons) - len(todo)}/{len(st.lessons)}): " + ("read one with  man <command>  or by trying it" if st.pillar == "terminal"
                                                                              else "the few commands worth knowing, explained when you use them"))
        for x in (st.lessons if len(st.lessons) <= 15 else todo[:8]):
            ctx.line(f"  {mark(x not in todo)} {LESSONS[x].title:<46}{LESSONS[x].try_it if x in todo else ''}".rstrip())
    if st.sources:
        ctx.line("\nSources: " + "\n         ".join(SOURCES[x].url for x in st.sources))
    return 0


def course_product(ctx: Ctx, s: Session, change: bool = False) -> int:
    """`course product`: what the learner is building. Asks when it is not known yet."""
    if change or not product.chosen(s.profile):
        return 0 if ask_product(s) else 1
    now = product.current(s.profile)
    for label, field in (("Building", "name"), ("For", "who"), ("It does", "what")):
        _para(ctx, label, now[field])
    if product.chosen(s.profile) == "example":
        ctx.line("\nThis is the course's example. Do you have an idea of your own?  course product change")
    else:
        ctx.line("\nChange it:  course product change")
    return 0


def ask_product(s: Session) -> bool:
    """Ask once what they are building; the missions then talk about that. False = stopped halfway, nothing changed."""
    pick = s.io.choose("What are you building in this course? You can change it later.",
                       ["An idea of my own (three short questions)",
                        "The exam planner, the course's example (also good if you have no idea yet)"])
    if pick == 1:
        product.use_example(s.profile)
    else:
        answers = {}
        for field, question, _ in product.QUESTIONS:
            answers[field] = s.io.ask(question)
            if not answers[field].strip():
                s.note("Nothing saved. When you know more:  `course product change`")
                return False
        product.use_own(s.profile, answers)
    s.profile.save()
    s.good("You are building: " + rich_escape(product.current(s.profile)["name"]))
    done = s.profile.course
    stale = [text for ids, text in ((("1.2", "t2.5"), "SPEC.md (`course 1.2`)"), (("1.3", "t3.2"), "the first lines of CLAUDE.md (`course 1.3`)"))
             if any(x in done for x in ids)]
    if stale:
        s.note("Your finished missions stay finished. In my-product, update " + " and ".join(stale) + ".")
    return True


def course_mission(ctx: Ctx, s: Session, m) -> int:
    if roadmap.must_ask(s.profile, m) and not ask_product(s):
        return 1
    m = roadmap.tailored(s.profile, m)
    done = m.id in s.profile.course
    ctx.line(f"Mission {m.id}: {m.title}{'   ✔ done' if done else ''}")
    if m.place == "app":
        ctx.line("In the Claude app (claude.ai/code), not here. Leave the game open.\n")
    else:
        ctx.line("In your REAL terminal, not here. Leave the game open and use a second window.\n")
        if not s.profile.machine and m.id != "t1.1":
            ctx.line("(On a Mac, do `course t1.1` first: it takes a minute, and lines with a # note fail without it.)\n")
    _para(ctx, "Why", m.why)
    ctx.line()
    for i, step in enumerate(m.steps, 1):
        ctx.line(step_text(f"  {i}. ", step))
    for path, content in m.files:                     # not indented: it must be right when copied
        ctx.line(f"\n----- {path} (copy what is between the lines) -----\n{content}----- end of {path} -----")
    ctx.line()
    _para(ctx, "Proof", m.ask)
    ctx.line(f"          Then type here:  course done {m.id}")
    return 0


def step_text(start: str, step: str) -> str:
    """Prose is wrapped; a command or a message for Claude is left alone, so it can be copied."""
    if isinstance(step, Say):
        return f"{start}Say to Claude:\n\n{step}\n"
    if len(start + step) <= 90 or not step[0].isupper():
        return start + step
    return textwrap.fill(start + step, 78, subsequent_indent=" " * len(start), break_on_hyphens=False, break_long_words=False)


def course_done(ctx: Ctx, s: Session, mid: str, pasted: str) -> int:
    m = roadmap.MISSIONS.get(mid)
    if m is None:
        return ctx.fail(f"{mid or '(nothing)'}: no such mission. `course 1` lists them")
    if not pasted:
        pasted = s.io.ask(f"{m.ask.rstrip('.')} (never paste passwords or keys):")
    problem = roadmap.finish(s.profile, m, pasted)
    if problem:
        s.bad("Not yet. " + problem.replace("[", "\\["))
        return 1
    s.profile.save()
    s.good(f"Mission {m.id} done, for real: {m.title}.")
    if m.id == "t1.1":
        s.note(f"Your computer: {MACHINES[s.profile.machine]}. The missions now show only its steps.")
    following = roadmap.next_mission(s.profile)
    s.note(f"Next: `course {following.id}` - {following.title}" if following else
           "That was the last mission built so far. The next stages are planned.")
    return 0


def course_drill(ctx: Ctx, s: Session, cid: str) -> int:
    ch = missions.BY_ID.get(cid)
    if ch is None:
        return ctx.fail(f"{cid or '(nothing)'}: no such drill. Try: " + ", ".join(d for st in roadmap.STAGES for d in st.drills))
    if not (ch.setup or ch.files or ch.ready(s)):     # these puzzles ask about your own company's files
        return ctx.fail(f"{cid}: your company is too young for this puzzle. Play on, and try again in some weeks.")
    missions.open_challenge(s, ch)
    s.learn(*ch.terms)                                # the ideas you need for it, if you have not met them
    ctx.line(f"Drill {cid}: {ch.title}\n")
    ctx.line(textwrap.fill(ch.text, 78, break_on_hyphens=False, break_long_words=False))
    if "Then: answer" not in ch.text:
        ctx.line(f"\nAnswer with:  answer {cid} <your answer>")
    ctx.line("Stuck? A wrong answer gives a hint. Start over any time: course drill " + cid)
    return 0


def cmd_lab(ctx: Ctx):
    """`lab`: the concept labs. The animations play in the browser UI; the
    guess, the explanation and the challenge work here too."""
    from ..learn import media
    if not ctx.args:
        for group, title in media.GROUPS.items():
            ctx.line(title)
            for lab in media.LABS.values():
                if lab.group == group:
                    ctx.line(f"  {lab.id:<10} {lab.icon} {lab.title}: {lab.metaphor}")
        ctx.line("\nlab <name> asks you to guess first. The animations play in the browser: "
                 "python3 -m founders_sim --web, then Learn > Concept lab.")
        return 0
    name = ctx.args[0].lower()
    found = media.LABS.get(name) or next(iter(media.labs_for(name) + media.labs_for("sh_" + name)), None)
    if not found:
        ctx.err(f"lab: no lab about '{ctx.args[0]}' (type lab to list them, or videos {ctx.args[0]})")
        return 1
    guess = ctx.args[1] if len(ctx.args) > 1 else ""
    if guess and (not guess.isdigit() or not 1 <= int(guess) <= len(found.options)):
        return usage(ctx, f"lab {found.id} [1-{len(found.options)}]")
    ctx.line(f"{found.icon} {found.title}\n{found.metaphor}\n\n{found.predict}")
    for n, option in enumerate(found.options, 1):
        ctx.line(f"  {n}. {option}")
    if not guess:
        ctx.line(f"\nGuess first: lab {found.id} <number>")
        return 0
    right = int(guess) - 1 == found.answer
    ctx.line(f"\n{'Right.' if right else f'Not quite: it is {found.answer + 1}.'} {found.why}\n\nKEEP THIS: {found.takeaway}"
             f"\n\nIN THE BROWSER (--web, Learn > Concept lab) you can move it yourself. Challenge: {found.challenge}")
    return 0


def cmd_videos(ctx: Ctx):
    """`videos`: hand-picked videos and interactive pages, all or about one topic."""
    from ..learn import media
    found = media.find_videos(" ".join(ctx.args)) if ctx.args else list(media.VIDEOS.values())
    if not found:
        ctx.err(f"videos: nothing about '{' '.join(ctx.args)}'")
        return 1
    for v in found:
        ctx.line(f"[{v.kind}] {v.title} - {v.who}{' (in Italian)' if v.lang == 'it' else ''}\n    {v.url}\n    {v.why}")
    ctx.line(f"\n{len(found)} link(s), opened and checked in {media.VIDEOS_CHECKED}.")
    return 0


def cmd_goals(ctx: Ctx):
    for line in engine.goals_lines(S(ctx).game):
        ctx.line(line)


def cmd_metrics(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    table = Table(title=f"{g.company} - metrics, week {g.week}", title_justify="left", box=None, padding=(0, 2))
    table.add_column("metric", style="bold")
    table.add_column("value", justify="right", style="money")
    table.add_column("what it is", style="dim")
    for name, value, what in metrics_rows(g):
        table.add_row(name, value, what)
    ctx.show(table)
    if g.history and not ctx.piped:
        ctx.show(Text.from_markup(f"MRR   {spark([w.mrr for w in g.history])}  {money(g.history[-1].mrr)}\n"
                                  f"Cash  {spark([w.cash for w in g.history])}  {money(g.history[-1].cash)}\n"
                                  "[dim]Raw data: finance/metrics.csv · any term: nb <term> · full screen: dash[/dim]"))
    m = engine.metrics(g)
    order = ["revenue", "costs", "burn_rate", "runway", "profit"]
    if engine.live(g):
        order += ["customer", "subscription", "mrr", "churn", "arpu", "arr", "retention", "growth_rate", "pmf",
                  "cogs", "gross_margin", "ltv"]
    if m["cac"]:
        order += ["cac", "ltv_cac", "payback", "unit_economics"]
    if m["mrr"] > 1000:
        order += ["break_even", "default_alive", "burn_multiple", "revenue_multiple"]
    if not ctx.piped:
        learn_some(s, order, 2)


def cmd_next(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if g.hours > g.hours_max * 0.5 and g.guided and not g.flag("warned_idle"):
        g.flags["warned_idle"] = 1
        s.note(f"(You still had {g.hours:g} unused hours. Unused hours are gone for good - but resting matters too.)")
    lines = engine.advance_week(s)
    s.say("")
    for line in lines:
        s.say(line)
    waiting = [r.id for r in g.runs if not r.merged and not r.discarded]
    if waiting and not g.ended:
        s.note(f"Still waiting for you: agent run(s) {', '.join(waiting)} - unmerged work earns nothing (`review`, `merge`).")
    m = engine.metrics(g)
    s.say(f"[title]── Week {g.week} ──[/title] {g.hours:g}h available · cash {money(g.cash)} · "
          f"runway {engine.fmt_runway(m)} · energy {g.energy:.0f}")
    if not g.ended:
        learn_some(s, ["revenue", "costs", "cash", "burn_rate", "runway", "iteration"], 1)
        situations.weekly_terms(s, 2 - min(2, s.panels_shown))
        s.flush_learning()
        if g.week >= 3 and not g.flags.get("new_win"):
            quiz.question_of_the_week(s)
    maybe_win(s)


def cmd_rest(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if not s.spend_hours(10, "resting"):
        return 1
    g.energy = min(100, g.energy + 14)
    s.good(f"You took real time off. Energy: {g.energy:.0f}/100.")
    s.learn("burnout")


def cmd_crunch(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if g.crunched:
        s.bad("You already crunched this week. There are only so many hours in a night.")
        return 1
    g.crunched = True
    g.hours += 15
    g.energy = max(0, g.energy - 12)
    g.bump("crunches")
    s.say(f"[warn]Crunch:[/warn] +15 hours this week, energy -12 (now {g.energy:.0f}). Useful rarely, ruinous as a habit.")
    s.learn("burnout")
    engine.check_endings(s)


# ================================================================ customers
def cmd_idea(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    sc = scenario_of(g)
    shown = shown_ideas(g)
    if ctx.args[:1] == ["pick"] and len(ctx.args) == 2 and ctx.args[1].isdigit() and 1 <= int(ctx.args[1]) <= len(sc.ideas):
        customers.pick_idea(s, shown[int(ctx.args[1]) - 1][0])
        files.sync(s)
        return 0
    if ctx.args:
        return usage(ctx, "idea [pick <number>]")
    for number, (i, (name, pitch, _)) in enumerate(shown, 1):
        votes = sum(1 for l in g.leads.values() if l.interviewed and l.likes_idea == i)
        mark = "  [good]← you are building this[/good]" if i == g.idea else ""
        if g.level == 1:                   # run 1 counts the evidence for you; later you read your notes
            evidence = f"interviewees who really have this problem: {votes} of {customers.interviews_done(g)}"
        else:
            evidence = f"evidence: count it yourself -  grep -l \"behind '{name}'\" customers/notes/* | wc -l"
        ctx.show(Text.from_markup(f"{number}. [bold]{name}[/bold] - {pitch}{mark}\n   [dim]{evidence}[/dim]"))
    s.learn("problem")


def cmd_interview(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if not ctx.args:
        waiting = [l.key for l in g.leads.values() if not l.interviewed]
        return usage(ctx, "interview customers/leads/<name>.txt\nnot yet interviewed: " + ", ".join(waiting))
    code = 0
    for arg in ctx.args:
        key = key_of(arg)
        if key not in g.leads:
            ctx.err(f"interview: {arg}: no such lead (see `ls customers/leads`)")
            code = 1
        elif not customers.interview(s, key):
            code = 1
    files.sync(s)
    return code


def cmd_price(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    sc = scenario_of(g)
    if not ctx.args:
        ctx.line(f"{g.price:g} ({sc.price_unit})")
        return 0
    value = quiz.parse_number(ctx.args[0])
    if value is None or value <= 0:
        return usage(ctx, "price <amount>")
    customers.set_price(s, value)


def cmd_ads(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if not ctx.args:
        ctx.line(f"{g.ad_budget:g} per week")
        return 0
    value = quiz.parse_number(ctx.args[0])
    if value is None or value < 0:
        return usage(ctx, "ads <weekly budget>     (ads 0 switches them off)")
    customers.set_ads(s, value)


def cmd_content(ctx: Ctx):
    return 0 if customers.content(S(ctx)) else 1


def cmd_launch(ctx: Ctx):
    return 0 if customers.launch(S(ctx)) else 1


def cmd_growth(ctx: Ctx):
    s = S(ctx)
    for line in customers.growth_report(s.game):
        ctx.line(line)
    if not ctx.piped and engine.live(s.game):
        learn_some(s, ["funnel", "conversion", "channel", "churn"], 2)


def cmd_outbound(ctx: Ctx):
    return 0 if customers.outbound(S(ctx)) else 1


def cmd_sales(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if ctx.args:
        key = key_of(ctx.args[0])
        if key not in g.deals:
            return ctx.fail(f"{ctx.args[0]}: no such deal (see `sales`)")
        ok = customers.work_deal(s, key)
        files.sync(s)
        return 0 if ok else 1
    if not g.deals:
        s.say("No deals yet. `outbound` (5h) goes looking for business customers.")
        return 0
    table = Table(title="Sales pipeline", title_justify="left", box=None, padding=(0, 2))
    for col in ("deal", "company", "size", "€/month", "stage", "status"):
        table.add_column(col)
    for d in g.deals.values():
        style = {"won": "green", "lost": "dim"}.get(d.status, "")
        table.add_row(d.key, d.company, d.size, money(d.mrr), STAGES[d.stage], d.status, style=style)
    ctx.show(table)
    if not ctx.piped:
        s.note("Work a deal one stage forward: sales <deal>   ·   stages: " + " → ".join(STAGES))
        learn_some(s, ["b2b", "pipeline", "sales_cycle"], 1)


# ================================================================== product
def company_file(ctx: Ctx, path: str) -> str:
    """Game commands also find files given from ~/company, wherever you stand (the web buttons rely on it)."""
    if not ctx.fs.exists(path, ctx.sh.cwd) and ctx.fs.is_file(path, COMPANY):
        return ctx.fs.normalize(path, COMPANY)
    return path


def cmd_spec(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    args = ctx.args
    if args[:1] == ["new"] and (len(args) == 2 or (len(args) == 4 and args[2] == "--from")):
        key = key_of(args[1])
        feature = g.features.get(key)
        if feature is None or not feature.known:
            known = ", ".join(f.key for f in g.features.values() if f.known and not f.shipped)
            return ctx.fail(f"'{key}' is not on the roadmap. Available: {known}")
        if g.idea < 0:
            return ctx.fail("pick an idea first (`idea pick <n>`): you can't specify a product you haven't chosen.")
        path = f"{COMPANY}/product/specs/{key}.md"
        if ctx.fs.exists(path):
            return ctx.fail(f"product/specs/{key}.md already exists. Edit it: nano product/specs/{key}.md")
        if len(args) == 4:                      # reuse the structure of a spec you already wrote
            source = ctx.fs.read(company_file(ctx, args[3]), ctx.sh.cwd)
            body = source.split("\n## ", 1)[1] if "\n## " in source else ""
            ctx.fs.write(path, f"# Spec: {feature.title}\nfeature: {key}\n\n## {body}")
            s.good(f"Created product/specs/{key}.md from {args[3]}.")
            s.note("It still describes the OTHER feature. Rewrite the goal, context, tasks and tests for this one "
                   f"(`nano product/specs/{key}.md`, or `sed -i 's/old words/new words/' product/specs/{key}.md`).\n"
                   "An agent given a copied spec builds the wrong thing - `spec check` will tell you.")
            s.learn("spec")
            return 0
        ctx.fs.write(path, agents.spec_template(feature))
        s.good(f"Created product/specs/{key}.md - a template with five sections.")
        if g.bump("specs_created") == 1:
            s.note("Replace each TODO line with real content: `nano product/specs/" + key + ".md`, or append lines with\n"
                   "  echo '- imports a 20-page PDF in under 10 seconds' >> product/specs/" + key + ".md\n"
                   "(appended lines land in the LAST section, so nano is easier). Then: spec check product/specs/" + key + ".md")
        else:
            s.note(f"Fill it in (`nano product/specs/{key}.md`), then `spec check product/specs/{key}.md`. "
                   "Tip: `spec new <key> --from <an earlier spec>` reuses a structure you already wrote.")
        s.learn("spec", "prompt")
        return 0
    if args[:1] == ["check"] and len(args) == 2:
        text = ctx.fs.read(company_file(ctx, args[1]), ctx.sh.cwd)
        key = agents.spec_feature(text, args[1])
        info = agents.score_spec(s, text, key)
        s.say(f"[title]Spec review: {args[1]}[/title]  feature: {key}")
        for kind, note in info["notes"]:
            s.good(note) if kind == "good" else s.bad(note)
        style = "good" if info["score"] >= 75 else ("warn" if info["score"] >= 50 else "bad")
        s.say(f"Score: [{style}]{info['score']}/100[/{style}]"
              + ("  - agents will struggle with this." if info["score"] < 50 else ""))
        g.flags["best_spec"] = max(g.flag("best_spec"), info["score"])
        learn_some(s, ["spec", "context", "task_decomposition", "acceptance_criteria"], 2)
        if info["score"] >= 80:
            s.credit("spec")
            for term, ok in (("context", info["context"]), ("task_decomposition", 2 <= info["tasks"] <= 6),
                             ("acceptance_criteria", info["tests"] >= 2)):
                if ok:
                    s.credit(term)
        return 0
    if not args:
        specs = [n.name for n in ctx.fs.listdir(f"{COMPANY}/product/specs")]
        ctx.line("\n".join(specs) if specs else "no specs yet. Start one: spec new <feature key from product/roadmap.md>")
        return 0
    return usage(ctx, "spec new <feature> [--from <existing spec>] | spec check <file>")


def find_run(ctx: Ctx, arg: str):
    key = key_of(arg)
    return next((r for r in S(ctx).game.runs if r.id == key), None)


def default_run(ctx: Ctx, args: list[str]) -> list[str]:
    """`review` / `merge` with no run named: use the one that is waiting.
    With several waiting, list them so the player can choose."""
    if args:
        return args
    waiting = [r for r in S(ctx).game.runs if not r.merged and not r.discarded]
    if len(waiting) == 1:
        return [waiting[0].id]
    if waiting:
        ctx.err(f"{ctx.name}: several runs are waiting: " + ", ".join(
            f"{r.id} ({r.feature}, review: {r.review})" for r in waiting) + f". Name one: {ctx.name} <run>")
    else:
        ctx.err(f"{ctx.name}: no agent run is waiting. Start one: agent run product/specs/<feature>.md")
    return []


def cmd_agent(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    args = list(ctx.args)
    sub = args.pop(0) if args else "status"
    if sub == "run":
        n_agents, model, path = 1, ctx.sh.env.get("AGENT_MODEL", "fast"), None
        while args:
            arg = args.pop(0)
            if arg in ("--agents", "-n") and args:
                value = args.pop(0)
                if not value.isdigit() or not 1 <= int(value) <= 6:
                    return ctx.fail("--agents takes a number from 1 to 6")
                n_agents = int(value)
            elif arg in ("--model", "-m") and args:
                model = args.pop(0)
            elif arg.startswith("-"):
                return usage(ctx, "agent run <spec file> [--agents N] [--model fast|smart]")
            else:
                path = arg
        if path is None:
            return usage(ctx, "agent run <spec file> [--agents N] [--model fast|smart]")
        if model not in agents.MODELS:
            return ctx.fail(f"unknown model '{model}' (choose: fast, smart; default comes from $AGENT_MODEL)")
        path = company_file(ctx, path)
        if not ctx.fs.is_file(path, ctx.sh.cwd):
            return ctx.fail(f"{path}: No such file. Create a spec with `spec new <feature>`")
        run = agents.start_run(s, path, n_agents, model)
        if run is None:
            return 1
        g.flags["best_spec"] = max(g.flag("best_spec"), run.spec_score)
        feature = g.features[run.feature]
        s.say(f"[title]{run.id}[/title]: {n_agents} {model} agent(s) worked on [bold]{feature.title}[/bold] "
              f"(spec score {run.spec_score}/100). Cost: {money(run.cost)} of compute, {g.flag('last_run_hours'):g}h of your time.")
        total = min(1.0, feature.progress + run.work_done)
        s.say(f"  Agent says: \"{'Feature complete' if total >= 0.999 else f'Feature {total * 100:.0f}% complete'}. "
              f"All good. Ready to merge.\"")
        if total < 0.999:
            s.note("  One agent can only do so much in one run. After merging, run the spec again to finish it - "
                   "or use a bigger model / more agents (`man agent`).")
        s.note(f"  Evidence is in agents/runs/{run.id}/ (report.md, tests.log, diff.patch); the code is on branch agent/{run.id} in product/code. "
               f"Next: `review {run.id}` then `merge {run.id}`.")
        if run.spec_score < 50:
            s.note("  The spec was weak, so expect more bugs and less done. `spec check` shows what to add.")
        files.sync(s)
        return 0
    if sub == "discard" and args:
        run = find_run(ctx, args[0])
        if run is None or run.merged:
            return ctx.fail("no such unmerged run")
        run.discarded = True
        branch = codebase.throw_away(s, run)
        if branch:
            s.note(f"(In git: `git branch -D {branch}`. A branch is only a label, so throwing work away takes no time.)")
        s.say(f"{run.id} thrown away. The compute money is gone; the lesson stays.")
        return 0
    if sub == "models":
        for name, (cost, cap, bugs, hall) in agents.MODELS.items():
            ctx.line(f"{name:<6} €{cost} per work point   up to {cap} points per agent per run   "
                     f"{bugs} bugs per 10 points   hallucination risk {hall * 100:.0f}%")
        ctx.line("Feature sizes (work points) are in product/roadmap.md. A good spec raises what a run gets done.")
        learn_some(s, ["model_tier", "compute_budget"], 1)
        return 0
    if sub == "status":
        if not g.runs:
            ctx.line("no agent runs yet. Start one: agent run product/specs/<feature>.md")
            return 0
        table = Table(title=f"Agent runs (compute spent: {money(g.compute_total)})", title_justify="left", box=None, padding=(0, 2))
        for col in ("run", "week", "feature", "agents", "spec", "done", "review", "state"):
            table.add_column(col)
        for r in g.runs:
            state = "merged" if r.merged else ("discarded" if r.discarded else "[warn]waiting[/warn]")
            table.add_row(r.id, str(r.week), r.feature, f"{r.agents}x{r.model}", str(r.spec_score),
                          f"{r.work_done * 100:.0f}%", r.review, state)
        ctx.show(table)
        return 0
    return usage(ctx, "agent run <spec> [--agents N] [--model fast|smart] | agent status | agent models | agent discard <run>")


def cmd_review(ctx: Ctx):
    s = S(ctx)
    args = default_run(ctx, [a for a in ctx.args if a != "--deep"])
    if not args:
        return 1
    run = find_run(ctx, args[0])
    if run is None:
        return ctx.fail(f"{args[0]}: no such run (see `agent status`)")
    if run.merged or run.discarded:
        return ctx.fail(f"{run.id} is already {'merged' if run.merged else 'discarded'}")
    deep = "--deep" in ctx.args
    found = agents.review_run(s, run, deep)
    if found is None:
        return 1
    if found:
        s.good(f"{'Deep' if deep else 'Quick'} review of {run.id}: found and fixed {len(found)} problem(s):")
        for bug in found:
            s.say(f"    ({bug.kind}) {bug.text}", markup=False)
    else:
        s.say(f"{'Deep' if deep else 'Quick'} review of {run.id}: found nothing.")
    s.note("  A quick review mostly catches what the tests already show. `--deep` reads the code (more hours, finds more)."
           if not deep else "  Even a deep review misses things. Tests and good specs prevent what review can't catch.")


def cmd_merge(ctx: Ctx):
    s = S(ctx)
    args = default_run(ctx, list(ctx.args))
    if not args:
        return 1
    run = find_run(ctx, args[0])
    if run is None:
        return ctx.fail(f"{args[0]}: no such run (see `agent status`)")
    if run.merged or run.discarded:
        return ctx.fail(f"{run.id} is already {'merged' if run.merged else 'discarded'}")
    if run.review == "none" and s.game.guided and not s.game.flag("warned_merge"):
        s.game.flags["warned_merge"] = 1
        if s.io.choose(f"You haven't reviewed {run.id}. Merge anyway?",
                       ["No - let me review first", "Yes, ship it unreviewed"]) == 0:
            return 1
    ok = agents.merge_run(s, run)
    files.sync(s)
    return 0 if ok else 1


def cmd_fix(ctx: Ctx):
    return 0 if agents.fix_bugs(S(ctx)) else 1


def cmd_refactor(ctx: Ctx):
    return 0 if agents.refactor(S(ctx)) else 1


def cmd_upgrade(ctx: Ctx):
    s = S(ctx)
    if not ctx.args:
        ctx.out(ctx.fs.read(f"{COMPANY}/agents/upgrades.txt"))
        return 0
    key = ctx.args[-1]
    if key not in agents.UPGRADES:
        return ctx.fail(f"unknown upgrade '{key}'. Options: {', '.join(agents.UPGRADES)}")
    return 0 if agents.buy_upgrade(s, key) else 1


# ================================================================== funding
def cmd_deck(ctx: Ctx):
    return 0 if funding.build_deck(S(ctx)) else 1


def cmd_network(ctx: Ctx):
    return 0 if funding.network(S(ctx)) else 1


def cmd_pitch(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if not ctx.args:
        return usage(ctx, "pitch investors/<name>.txt")
    key = key_of(ctx.args[0])
    inv = g.investors.get(key)
    if inv is None or not inv.known:
        return ctx.fail(f"{ctx.args[0]}: you don't know such an investor (see `ls investors`, or `network`)")
    ok = funding.pitch(s, key)
    files.sync(s)
    return 0 if ok else 1


def find_ts(g, arg: str):
    key = key_of(arg)
    return next((t for t in g.termsheets if t.id == key or t.investor == key), None)


def cmd_ts(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    args = ctx.args
    if not args:
        if not g.termsheets:
            ctx.line("no term sheets yet. They arrive after a successful `pitch`.")
        for ts in g.termsheets:
            what = (f"SAFE {money(ts.amount)} cap {money(ts.cap)}" if ts.kind == "safe"
                    else f"priced {money(ts.amount)} at {money(ts.pre_money)} pre")
            ctx.line(f"{ts.id:<28} {what:<40} {ts.status}" + (f" (expires week {ts.expires})" if ts.status == "open" else ""))
        return 0
    if len(args) != 2 or args[0] not in ("show", "negotiate", "accept", "decline"):
        return usage(ctx, "ts [show|negotiate|accept|decline] <term sheet>")
    ts = find_ts(g, args[1])
    if ts is None:
        return ctx.fail(f"{args[1]}: no such term sheet (see `ts`)")
    if args[0] == "show":
        ctx.out(funding.describe_termsheet(g, ts))
        learn_some(s, ["term_sheet"] + (["safe", "valuation_cap"] if ts.kind == "safe" else ["pre_money", "post_money", "liquidation_preference"]), 2)
        return 0
    if ts.status != "open":
        return ctx.fail(f"{ts.id} is {ts.status}")
    if args[0] == "negotiate":
        funding.negotiate(s, ts)
    elif args[0] == "accept":
        if ts.kind == "priced" and not s.game.flag("confirm_priced"):
            after = funding.founder_after(g, ts)
            if s.io.choose(f"Signing means: {money(ts.amount)} in, and your ownership goes from "
                           f"{funding.founder_pct(g) * 100:.1f}% to about {after * 100:.1f}%. Sign?", ["Sign", "Not yet"]) == 1:
                return 1
        funding.accept(s, ts)
    else:
        funding.decline(s, ts)
    files.sync(s)
    maybe_win(s)


def cmd_captable(ctx: Ctx):
    s = S(ctx)
    ctx.out(ctx.fs.read(f"{COMPANY}/finance/captable.txt"))
    if not ctx.piped:
        learn_some(s, ["equity", "cap_table"] + (["safe", "fully_diluted"] if s.game.safes else []), 2)


def cmd_waterfall(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    price = quiz.parse_number(ctx.args[0]) if ctx.args else None
    if price is None:
        return usage(ctx, "waterfall <sale price>      e.g. waterfall 3m")
    ctx.line(f"If {g.company} were sold for {money(price)}:")
    for name, amount in funding.waterfall(g, price):
        ctx.line(f"  {name:<40} {money(amount):>14}")
    if not ctx.piped:
        learn_some(s, ["exit", "waterfall", "liquidation_preference"], 2)


def cmd_loan(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if ctx.args[:1] == ["apply"] and len(ctx.args) == 2:
        key = key_of(ctx.args[1])
        if key not in g.loan_offers:
            return ctx.fail(f"{ctx.args[1]}: no such offer (see `loan`)")
        ok = funding.apply_loan(s, key)
        files.sync(s)
        return 0 if ok else 1
    if ctx.args:
        return usage(ctx, "loan | loan apply <offer>")
    ctx.out(ctx.fs.read(f"{COMPANY}/finance/loans.txt"))
    open_offers = [o for o in g.loan_offers.values() if o.status == "open"]
    ctx.line("\nOffers on the table:" if open_offers else "\nNo loan offers right now. Banks approach you once you look bankable.")
    for o in open_offers:
        ctx.line(f"  {o.key:<14} {funding.LOAN_NAMES[o.kind]:<26} {money(o.amount):>10}   cat finance/bank/{o.key}.txt")
    if not ctx.piped and (open_offers or g.loans):
        learn_some(s, ["debt", "principal", "interest"], 1)


def cmd_mna(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    sc = scenario_of(g)
    offer = funding.current_offer(g)
    sub = ctx.args[0] if ctx.args else "show"
    if sub == "explore":
        if offer:
            return ctx.fail("there is already an offer on the table")
        if not s.spend_hours(6, "corporate development talks"):
            return 1
        ok, why = funding.acquisition_interest(g)
        s.learn("acquisition")
        if not ok:
            s.say(f"You had coffee with {sc.bigcorp}'s corporate development team. {why}")
            return 0
        offer = funding.make_offer(s)
        why = "your revenue and customers" if offer.kind == "acquisition" else "you and your ability to ship with agents"
        s.good(f"{sc.bigcorp} is interested in {why} and sent a letter of intent: {money(offer.price)} ({offer.kind}).")
        if offer.kind == "acquihire":
            s.note("An acquihire buys the team and usually shuts the product down. It is a soft landing, not a win. "
                   "More revenue turns it into a real acquisition offer.")
        return 0
    if offer is None:
        s.say(f"No acquisition offer on the table. `mna explore` (6h) sounds out {sc.bigcorp}.")
        return 0
    if sub == "show":
        ctx.line(f"{offer.buyer} offers {money(offer.price)} ({offer.kind}) - status: {offer.status}"
                 + (f", closing in week {offer.close_week}" if offer.status == "diligence" else ""))
        ctx.line("Who gets what at this price (the liquidation waterfall):")
        for name, amount in funding.waterfall(g, offer.price):
            ctx.line(f"  {name:<40} {money(amount):>14}")
        if not ctx.piped:
            learn_some(s, ["loi", "waterfall", "earnout"], 2)
        return 0
    if offer.status != "open":
        return ctx.fail("the offer is already in due diligence")
    if sub == "negotiate":
        funding.negotiate_offer(s, offer)
    elif sub == "accept":
        if s.io.choose(f"Sell {g.company} to {offer.buyer} for {money(offer.price)}? This ends the run when it closes.",
                       ["Sign the LOI", "Not yet"]) == 0:
            funding.accept_offer(s, offer)
    elif sub == "decline":
        offer.status = "dead"
        s.say(f"You turned {offer.buyer} down. Your company, your call.")
    else:
        return usage(ctx, "mna [explore|show|negotiate|accept|decline]")


def cmd_hire(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if not ctx.args:
        return usage(ctx, "hire team/candidates/<name>.txt")
    key = key_of(ctx.args[0])
    if key not in g.hires:
        return ctx.fail(f"{ctx.args[0]}: no such candidate (see `ls team/candidates`)")
    ok = funding.hire(s, key) if ctx.name == "hire" else funding.fire(s, key)
    files.sync(s)
    return 0 if ok else 1


# =========================================================== mail & learning
def cmd_inbox(ctx: Ctx):
    g = S(ctx).game
    for e in g.emails[-15:]:
        flag = "!" if e.kind == "decision" and not e.done else ("?" if e.kind == "challenge" and g.challenges.get(e.ref) == "open" else " ")
        ctx.line(f"{flag} wk{e.week:<3} {files.email_path(e):<52} {e.sender}")
    ctx.line("\n! = needs `reply <file>`   ? = open challenge   Read with: cat inbox/<file>")


def cmd_reply(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if not ctx.args:
        return usage(ctx, "reply inbox/<email file>")
    name = key_of(ctx.args[0])
    email = next((e for e in g.emails if name == key_of(files.email_path(e)) or name == f"{e.id:03d}" or name == str(e.id)), None)
    if email is None:
        return ctx.fail(f"{ctx.args[0]}: no such email")
    ok = events.reply(s, email)
    files.sync(s)
    return 0 if ok else 1


def cmd_notebook(ctx: Ctx):
    s = S(ctx)
    args = ctx.args
    if not args:
        ctx.show(notebook.notebook_overview(s))
        return 0
    query = " ".join(args[1:] if args[0] in ("search", "-s") else args)
    hits = notebook.find_entries(s, query)
    exact = [h for h in hits if h == query or h == "sh_" + query]
    if exact or len(hits) == 1:
        notebook.show_entry(s, (exact or hits)[0])
        return 0
    if not hits:
        locked = [t for t in TERMS.values() if query.lower() in t.name.lower() or query == t.id]
        if locked:
            ctx.line(f"'{locked[0].name}' is in the curriculum but you haven't met it yet in this run. "
                     "It unlocks when the situation arises.")
        else:
            ctx.line(f"nothing in your notebook matches '{query}'.")
        return 1
    for key in hits:
        name = LESSONS[key[3:]].title if key.startswith("sh_") else TERMS[key].name
        ctx.line(f"{key.replace('sh_', ''):<24} {name}")
    ctx.line("\nopen one with: nb <name>")


def cmd_glossary(ctx: Ctx):
    only = ctx.args[0].lower() if ctx.args else ""
    if only and only not in SUBJECTS:
        return usage(ctx, f"glossary [{'|'.join(SUBJECTS)}]")
    ctx.show(notebook.glossary(S(ctx), only))


def cmd_tutor(ctx: Ctx):
    ctx.show(missions.tutor(S(ctx)))


def cmd_quiz(ctx: Ctx):
    s, g = S(ctx), S(ctx).game
    if len([t for t in g.notebook if not t.startswith("sh_")]) < 3:
        s.say("Your notebook is still nearly empty. Play a little first - the quiz uses terms you've met.")
        return 0
    if not s.spend_hours(1, "office hours with your advisor"):
        return 1
    right = quiz.office_hours(s, 3)
    g.energy = min(100, g.energy + right)
    s.note(f"{right}/3. Mastery is tracked in `glossary` - terms answered correctly twice count as mastered.")


def cmd_challenges(ctx: Ctx):
    ctx.show(missions.challenge_list(S(ctx)))


def cmd_answer(ctx: Ctx):
    if not ctx.args:
        return usage(ctx, "answer <challenge id> <your answer>")
    return 0 if missions.answer(S(ctx), ctx.args[0], " ".join(ctx.args[1:])) else 1


def cmd_help(ctx: Ctx):
    sh = ctx.sh
    if ctx.args:
        ctx.args = ctx.args[:1]
        return sh.commands["man"].fn(ctx)
    groups = [
        ("Overview", "startup", ["status", "goals", "map", "metrics", "dash", "next", "rest", "crunch", "inbox", "reply"]),
        ("Customers", "startup", ["idea", "interview", "growth", "price", "ads", "content", "launch", "outbound", "sales"]),
        ("Product & agents", "agents", ["spec", "agent", "review", "merge", "fix", "refactor", "upgrade"]),
        ("Money & people", "startup", ["deck", "network", "pitch", "ts", "captable", "waterfall", "loan", "mna", "hire", "fire"]),
        ("Learning", "", ["tutor", "course", "notebook", "glossary", "lab", "videos", "quiz", "challenges", "answer", "help"]),
        ("Game", "", ["save", "quit"]),
    ]
    t = Table.grid(padding=(0, 2))
    t.add_column(style="bold"); t.add_column()
    for title, subject, names in groups:
        t.add_row(f"[title]{title}[/title]", tag(subject))
        for name in names:
            if name in sh.commands:
                t.add_row(f"  [cmd]{name}[/cmd]", sh.commands[name].summary)
    ctx.show(Text("Game commands - they exist only in Founder's Sim. `man <command>` says what you would do in real life.\n", style="dim"))
    ctx.show(t)
    ctx.show(Text.from_markup(f"\n[title]Real shell commands[/title] {tag('terminal')}"))
    bash = sorted({c.name for c in sh.commands.values() if c.kind == "bash" and len(c.name) > 1})
    ctx.show(Text("  These work the same in any Linux terminal:\n  " + " ".join(bash)
                  + "\n\nDetails for any command: man <command>   ·   What to learn next: tutor"
                    "\nAliases: st=status m=metrics nb=notebook gl=glossary cap=captable todo=tutor", style="dim"))


GAME_MAN = {
    "status": ("status - one-screen summary of the company", "status   (alias: st)",
               "Shows cash, runway, MRR, hours left this week, energy, and anything waiting for a decision."),
    "map": ("map - the real journey of a solo founder, and where you are on it", "map | map <phase number> | map sources",
            "The Founder's map: seven phases from finding a problem to the outcome, as they really work for a solo "
            "founder in Italy/EU in 2026 - the work, typical times and numbers, the paperwork, how startup, agents "
            "and terminal meet in each phase, the classic mistake, and which game commands practise it. "
            "`map sources` lists every source behind the curriculum."),
    "goals": ("goals - the win conditions and your progress", "goals   (alias: win)",
              "Shows the three ways to win this run (profitability, a priced round, an acquisition) with this run's "
              "exact targets, and how far you are from each."),
    "metrics": ("metrics - the founder's dashboard", "metrics   (alias: m)",
                "Every number you should know by heart before an investor meeting. Pipe it: `metrics | grep -i churn`. "
                "The weekly history is in finance/metrics.csv."),
    "next": ("next - end the week", "next   (alias: week)",
             "Lets one week pass: customers sign up and churn, revenue arrives, costs are paid, events happen. "
             "Your hours reset. Unused hours are lost."),
    "rest": ("rest - recover energy", "rest", "Costs 10 hours, restores 14 energy. Energy at 0 = burnout = game over."),
    "crunch": ("crunch - work nights", "crunch", "+15 hours this week, -12 energy. Once per week."),
    "idea": ("idea - list ideas / choose one", "idea | idea pick <number>",
             "`idea` shows the candidate ideas and how many interviewees really have each problem. "
             "`idea pick N` commits. Picking again later is a pivot (costly)."),
    "interview": ("interview - talk to a potential customer", "interview customers/leads/<name>.txt ...",
                  "Costs 3 hours. Writes notes to customers/notes/<name>.md, may reveal hidden needs (new roadmap features) "
                  "and hints at willingness to pay."),
    "price": ("price - show or set your price", "price [amount]",
              "Without argument prints the price. Price too far above willingness to pay kills signups and raises churn."),
    "ads": ("ads - weekly paid advertising budget", "ads [weekly budget]",
            "Buys customers at your current CAC. `ads 0` stops. Compare CAC with LTV in `metrics` before scaling."),
    "growth": ("growth - where customers come from and why they leave", "growth   (alias: funnel)",
               "Shows expected weekly signups by source (organic, word of mouth, paid), how your price compares with what "
               "customers think the product is worth, the reasons behind your churn, and the biggest lever right now. Free."),
    "content": ("content - content marketing", "content",
                "5 hours. Builds an audience that keeps sending signups for weeks. Costs hours, not cash."),
    "launch": ("launch - public launch", "launch",
               "8 hours, needs a live product, at most every 10 weeks. A one-time wave of signups scaled by fit and reputation."),
    "outbound": ("outbound - prospect for business customers", "outbound",
                 "5 hours. Adds B2B deals to customers/pipeline/."),
    "sales": ("sales - the B2B pipeline", "sales | sales <deal>",
              "`sales` lists deals. `sales <deal>` spends hours to move one deal a stage forward "
              "(lead → discovery → demo → pilot → procurement → won). Bigger customers need more weeks between steps."),
    "spec": ("spec - write specifications for agents", "spec | spec new <feature> [--from <existing spec>] | spec check <file>",
             "`spec new` creates a template in product/specs/ (`--from` copies the structure of a spec you already wrote - then adapt it). Fill in the five sections (Goal, Context, Tasks, "
             "Acceptance tests, Out of scope) with nano or echo >>. `spec check` scores it 0-100 and says what is missing. "
             "Spec quality drives how much agents get done and how many bugs they create."),
    "agent": ("agent - direct your AI coding agents", "agent run <spec> [--agents N] [--model fast|smart] | agent status | agent models | agent discard <run>",
              "`agent run` starts agents on a spec: costs compute money (euro) and hours, writes agents/runs/<run>/. "
              "More agents = more done per run, but conflicts unless the spec has at least as many separate tasks. "
              "Default model: $AGENT_MODEL."),
    "review": ("review - check an agent run before merging", "review [<run>] [--deep]",
               "Without a run name, reviews the run that is waiting. Quick review: 2h, catches most failures visible in tests.log. Deep review: 5h, reads the code, "
               "catches most hidden bugs and hallucinations. Found problems are fixed."),
    "merge": ("merge - ship an agent run to customers", "merge [<run>]",
              "Without a run name, merges the run that is waiting. Adds the run's work to the product. Undiscovered bugs go live with it and become incidents and churn."),
    "fix": ("fix - bug-fixing sweep", "fix", "4 hours + €60 compute. Removes most known production bugs."),
    "refactor": ("refactor - pay down technical debt", "refactor", "6 hours + €140 compute. Risky without tests."),
    "upgrade": ("upgrade - improve your agent workflow", "upgrade [name]",
                "Lists (no argument) or installs a workflow upgrade: planning, memory, sandbox, tests, ci, reviewer, subagents, evals."),
    "deck": ("deck - build your pitch deck", "deck", "4 hours. Writes investors/deck.md from the evidence you really have."),
    "network": ("network - meet investors", "network", "6 hours + €60. Finds new investors and warm introductions."),
    "pitch": ("pitch - pitch an investor", "pitch investors/<name>.txt",
              "5 hours. Needs a deck. The investor asks questions about your numbers and about concepts - "
              "you cannot look anything up during the meeting. Outcome: term sheet, 'keep me posted', or a pass."),
    "ts": ("ts - term sheets", "ts | ts show|negotiate|accept|decline <id>   (alias: termsheet)",
           "Term sheets live in investors/termsheets/. Negotiating works better with competing offers and long runway."),
    "captable": ("captable - who owns the company", "captable   (alias: cap)", "Prints finance/captable.txt."),
    "waterfall": ("waterfall - simulate a sale", "waterfall <price>",
                  "Shows who would receive what if the company were sold for <price>: loans, then liquidation preferences, then shares."),
    "loan": ("loan - debt financing", "loan | loan apply <offer>",
             "Lists your loans and open offers (finance/bank/). `loan apply` is a meeting with the loan officer."),
    "mna": ("mna - mergers and acquisitions", "mna [explore|show|negotiate|accept|decline]",
            "`mna explore` (6h) sounds out the big corporation. An accepted offer goes through 3 weeks of due diligence."),
    "hire": ("hire - add someone to the team", "hire team/candidates/<name>.txt", "Adds their weekly cost; may grant equity with vesting."),
    "fire": ("fire - let someone go", "fire <name>", "Stops the cost. Unvested equity returns to the company."),
    "inbox": ("inbox - list recent email", "inbox   (alias: mail)", "Lists recent emails; ! marks emails needing `reply`."),
    "reply": ("reply - answer a decision email", "reply inbox/<file>", "Opens the choices for an email that needs a decision."),
    "notebook": ("notebook - the Founder's Notebook", "notebook | notebook <term> | notebook search <text>   (alias: nb)",
                 "Everything you've been taught in this run. Entries are also files in ~/company/notebook."),
    "course": ("course - two pillars, practised on your own real product",
               "course | course <stage> | course <mission> | course done <mission> | course drill <drill> | course product [change] | course example | "
               "course current | course library   (alias: roadmap)",
               "Working with AI, and startup know-how. Drills happen here: `course drill d2` sets up a small disaster to practise on. Missions "
               "happen in the Claude app, on your own product: `course 1.1` shows one, and when it is done `course done 1.1` asks you to paste one "
               "line as proof. The game cannot see your computer and does not keep what you paste. Never paste passwords or keys. "
               "`course current` says how things are done today and when that was checked. `course library` has everything about the terminal; "
               "it is optional. `course product` says what you are building, `course example` prints the example's one-page spec."),
    "glossary": ("glossary - curriculum map", "glossary [agents|startup|terminal]   (alias: gl)",
                 "Your progress in each subject, then every term by stage, coloured by mastery across all your "
                 "runs. Name a subject to see only that one."),
    "lab": ("lab - concept labs: guess, then see the idea move", "lab | lab <name or term> [your guess]",
            "18 small animations for ideas that are easier to see than to read: the leaky bucket (churn), the runway, "
            "dilution, the exit waterfall, the agentic loop, prompt injection, pipes, chmod... `lab churn` finds the lab "
            "about a term. Guess before you play: that is what makes it stick. The animations need the browser "
            "(python3 -m founders_sim --web). Free, costs no hours."),
    "videos": ("videos - hand-picked videos and interactive pages", "videos | videos <term or word>",
               "Links to people who explain an idea better than text can, sorted by topic: `videos safe`, `videos pipe`, "
               "`videos interactive`. Pipe it: `videos | grep -i git`."),
    "tutor": ("tutor - what to learn next", "tutor   (alias: todo)", "What to do next in each pillar: your agents (AGENTS) and the company (STARTUP), "
              "with vocabulary to practise."),
    "quiz": ("quiz - practise vocabulary", "quiz", "1 hour of office hours with your advisor: three questions on terms you haven't mastered."),
    "challenges": ("challenges - puzzles from your mentor", "challenges",
                   "Lists your open challenges. Your mentor sends the ones about working with agents (a1, d1...). The shell puzzles (c1...) are in the library: `course t1`."),
    "answer": ("answer - answer a challenge", "answer <id> <answer>", "Example: answer c1 7"),
    "help": ("help - list all commands", "help [command]", "Lists game commands by group and subject, and the real shell commands available. `help <command>` is the same as `man <command>`."),
    "dash": ("dash - full-screen dashboard", "dash", "Live company dashboard. Press q to return to the shell."),
    "save": ("save - save the game", "save", "Writes the run to ~/.founders_sim/save.json on your real disk. The game also autosaves every week. "
             "If sync is set up (README: 'Playing on two computers'), it is also pushed to your other computer."),
    "quit": ("quit - save and leave", "quit   (also: exit, Ctrl+D)", "Saves and exits (and pushes the save if sync is set up). Continue later by starting the game again."),
}


def _man_text(name: str) -> str:
    title, synopsis, description = GAME_MAN[name]
    page = f"NAME\n       {title}\n\nSYNOPSIS\n       {synopsis}\n\nDESCRIPTION\n       {description}\n\n{manual_section(name)}"
    # long paragraphs are wrapped at 78 columns, as the real man does
    return "\n".join(textwrap.fill(line, 78, subsequent_indent=" " * 7, break_on_hyphens=False) if len(line) > 78 else line
                     for line in page.splitlines())


# ----------------------------------------------------------- tab completion
def _git_words(s: Session) -> list[str]:
    """Tab after `git`: subcommands and the branches of the repository you stand in."""
    from ..shell import gitcmd, gitcore
    try:
        branches = gitcore.Repo.find(s.fs, s.shell.cwd).branches()
    except gitcore.GitError:
        branches = []
    return gitcmd.subcommands() + branches


def _complete_table(s: Session) -> dict:
    from ..learn.media import LABS, VIDEOS
    g = s.game
    runs = lambda: [r.id for r in g.runs if not r.merged and not r.discarded]
    return {
        "pitch": lambda: [f"investors/{i.key}.txt" for i in g.investors.values() if i.known],
        "interview": lambda: [f"customers/leads/{l.key}.txt" for l in g.leads.values() if not l.interviewed],
        "review": runs, "merge": runs,
        "sales": lambda: [d.key for d in g.deals.values() if d.status == "open"],
        "hire": lambda: [f"team/candidates/{h.key}.txt" for h in g.hires.values() if not h.active],
        "fire": lambda: [h.key for h in g.hires.values() if h.active],
        "upgrade": lambda: [u for u in agents.UPGRADES if not g.has(u)],
        "notebook": lambda: ["search"] + [k.replace("sh_", "") for k in g.notebook],
        "ts": lambda: ["show", "negotiate", "accept", "decline"] + [t.id for t in g.termsheets if t.status == "open"],
        "loan": lambda: ["apply"] + [o.key for o in g.loan_offers.values() if o.status == "open"],
        "mna": lambda: ["explore", "show", "negotiate", "accept", "decline"],
        "map": lambda: ["1", "2", "3", "4", "5", "6", "7", "sources"],
        "glossary": lambda: list(SUBJECTS),
        "course": lambda: ["done", "drill", "product", "change", "example", "current", "library", *roadmap.BY_KEY, *roadmap.MISSIONS,
                           *(d for st in roadmap.BY_KEY.values() for d in st.drills)],
        "git": lambda: _git_words(s),
        "lab": lambda: list(LABS), "videos": lambda: sorted({t for v in VIDEOS.values() for t in v.terms + v.lessons}),
        "idea": lambda: ["pick"],
        "spec": lambda: ["new", "check"] + [f.key for f in g.features.values() if f.known and not f.shipped],
        "agent": lambda: ["run", "status", "models", "discard", "--agents", "--model", "fast", "smart"],
        "answer": lambda: [c for c, v in g.challenges.items() if v == "open"],
        "man": lambda: sorted(s.shell.manpages), "help": lambda: sorted(s.shell.manpages),
        "reply": lambda: [files.email_path(e) for e in g.emails if e.kind == "decision" and not e.done],
    }


def register_game_commands(sh: Shell, s: Session) -> None:
    from ..learn.bash_lessons import EXTRA_MAN
    sh.session = s
    table = [
        ("status", cmd_status, ("st",)), ("goals", cmd_goals, ("win",)), ("map", cmd_map, ("journey",)), ("lab", cmd_lab, ("labs",)), ("videos", cmd_videos, ("video",)), ("metrics", cmd_metrics, ("m",)), ("next", cmd_next, ("week",)),
        ("rest", cmd_rest, ()), ("crunch", cmd_crunch, ()), ("idea", cmd_idea, ("ideas",)),
        ("interview", cmd_interview, ()), ("price", cmd_price, ()), ("ads", cmd_ads, ()),
        ("content", cmd_content, ()), ("growth", cmd_growth, ("funnel",)), ("launch", cmd_launch, ()), ("outbound", cmd_outbound, ()),
        ("sales", cmd_sales, ()), ("spec", cmd_spec, ()), ("agent", cmd_agent, ("agents",)),
        ("review", cmd_review, ()), ("merge", cmd_merge, ()), ("fix", cmd_fix, ()),
        ("refactor", cmd_refactor, ()), ("upgrade", cmd_upgrade, ()), ("deck", cmd_deck, ()),
        ("network", cmd_network, ()), ("pitch", cmd_pitch, ()), ("ts", cmd_ts, ("termsheet",)),
        ("captable", cmd_captable, ("cap",)), ("waterfall", cmd_waterfall, ()), ("loan", cmd_loan, ("loans",)),
        ("mna", cmd_mna, ()), ("hire", cmd_hire, ()), ("fire", cmd_hire, ()), ("inbox", cmd_inbox, ("mail",)),
        ("reply", cmd_reply, ()), ("notebook", cmd_notebook, ("nb",)), ("glossary", cmd_glossary, ("gl",)),
        ("course", cmd_course, ("roadmap",)), ("tutor", cmd_tutor, ("todo", "mission")), ("quiz", cmd_quiz, ()), ("challenges", cmd_challenges, ()),
        ("answer", cmd_answer, ()), ("help", cmd_help, ()),
    ]
    for name, fn, aliases in table:
        sh.register(name, fn, "game", GAME_MAN[name][0].split(" - ", 1)[1], aliases=aliases)
    sh.manpages = {name: _man_text(name) for name in GAME_MAN}
    sh.manpages.update({lesson.id: lesson.man for lesson in LESSONS.values() if lesson.man})
    sh.manpages.update(EXTRA_MAN)
    sh.manpages["sh"] = sh.manpages["source"] = sh.manpages["bash"] = LESSONS["script"].man
    sh.manpages["printenv"] = sh.manpages["env"]
    sh.manpages["export"] = LESSONS["variables"].man
    sh.manpages["unset"] = sh.manpages["export"]
    sh.manpages["more"] = sh.manpages["less"]
    sh.manpages["type"] = sh.manpages["which"]
    sh.manpages["["] = sh.manpages["test"]
    sh.entity_completers = _complete_table(s)
