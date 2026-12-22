"""Game state -> one JSON-friendly dict for the web UI.

The browser never computes game rules: everything it shows comes from
here, using the same functions as the terminal screens (metrics,
goals, growth report, tutor tips)."""
from __future__ import annotations

from ..vfs import COMPANY
from ..game import engine, funding, customers, files
from ..game.agents import UPGRADES, MODELS
from ..game.commands import metrics_rows
from ..game.scenarios import SCENARIOS, scenario_of, shown_ideas
from ..game.session import money
from ..game.state import STAGES
from ..learn import missions
from ..learn.bash_lessons import LESSONS, LEVELS
from ..learn.terms import TERMS, TIERS
from ..learn.subjects import COMMANDS, PILLARS, SUBJECTS, of_entry, of_term


def _spec_path(s, key: str) -> str | None:
    path = f"product/specs/{key}.md"
    return path if s.fs.exists(f"{COMPANY}/{path}") else None


def snapshot(s, runner) -> dict:
    g = s.game
    sc = scenario_of(g)
    m = engine.metrics(g)
    targets = engine.win_targets(g)
    p = s.profile
    out: dict = {}

    out["game"] = {
        "company": g.company, "tagline": sc.tagline, "model": sc.model, "week": g.week, "max_weeks": g.max_weeks,
        "level": g.level, "run": g.run_number, "guided": g.guided, "hours": g.hours, "hours_max": g.hours_max,
        "energy": round(g.energy), "reputation": round(g.reputation), "cash": round(g.cash), "price": g.price,
        "price_unit": sc.price_unit, "ad_budget": g.ad_budget, "ended": g.ended, "won": g.won_paths,
        "idea": sc.ideas[g.idea][0] if g.idea >= 0 else None, "live": engine.live(g),
        "cwd": s.shell.prompt_path() if s.shell else "~/company", "debt": round(g.debt),
        "prod_bugs": round(g.prod_bugs, 1), "compute_total": round(g.compute_total),
        "deck": g.flag("deck"), "audience": round(g.audience), "launch_ready": g.week - g.flag("launch_week", -99) >= 10,
        "just_ended": runner.ended,
    }
    out["kpi"] = {
        "mrr": round(m["mrr"]), "arr": round(m["arr"]), "customers": round(m["customers"]), "churn": m["churn"],
        "runway": None if m["runway"] == float("inf") else round(m["runway"], 1), "runway_text": engine.fmt_runway(m),
        "burn": round(m["burn"]), "fit": round(m["fit"]), "quality": round(m["quality"]), "moat": round(m["moat"] * 100),
        "margin": m["margin"], "cac": round(m["cac"]), "ltv": round(m["ltv"]), "ltv_cac": round(m["ltv_cac"], 1),
        "growth": m["growth"], "founder_pct": m["founder_pct"], "valuation": round(m["valuation"]),
        "profit_target": round(targets["profit_mrr"]), "raise_target": round(targets["raise"]),
        "exit_target": round(targets["exit_payout"]), "profitable_weeks": g.profitable_weeks,
    }
    out["metrics_rows"] = metrics_rows(g)
    out["goals"] = engine.goals_lines(g)
    out["growth"] = customers.growth_report(g)
    out["history"] = [{"week": w.week, "cash": w.cash, "mrr": w.mrr, "customers": w.customers, "new": w.new,
                       "churned": w.churned} for w in g.history]

    # ---------------------------------------------------------- guidance
    mission = None
    if g.guided and g.mission < len(missions.MISSIONS):
        ms = missions.MISSIONS[g.mission]
        mission = {"n": g.mission + 1, "of": len(missions.MISSIONS), "title": ms.title, "why": ms.why, "how": ms.how, "click": ms.click,
                   "subject": ms.subject}
    out["guide"] = {"mission": mission, "tips": [{"subject": k, "text": tip} for k, tip in missions.strategy_tips(s)[:4]]}

    # ---------------------------------------------------------- customers
    level1 = g.level == 1
    out["ideas"] = [{"n": n, "name": name, "pitch": pitch, "chosen": i == g.idea,
                     "votes": sum(1 for l in g.leads.values() if l.interviewed and l.likes_idea == i) if level1 else None}
                    for n, (i, (name, pitch, _)) in enumerate(shown_ideas(g), 1)]
    out["leads"] = [{"key": l.key, "name": l.name, "role": l.role, "interviewed": l.interviewed} for l in g.leads.values()]
    out["deals"] = [{"key": d.key, "company": d.company, "size": d.size, "mrr": d.mrr, "stage": STAGES[d.stage],
                     "stage_i": d.stage, "status": d.status,
                     "needs": g.features[d.needs].title if d.needs and STAGES[d.stage] in ("procurement", "won") else ""}
                    for d in g.deals.values()]
    out["stages"] = STAGES

    # ---------------------------------------------------------- product & agents
    out["features"] = [{"key": f.key, "title": f.title, "size": f.complexity, "kind": f.kind, "asked": f.revealed,
                        "progress": f.progress, "quality": f.quality, "shipped": f.shipped, "spec": _spec_path(s, f.key)}
                       for f in g.features.values() if f.known]
    out["runs"] = [{"id": r.id, "feature": r.feature, "title": g.features[r.feature].title, "agents": r.agents,
                    "model": r.model, "week": r.week, "cost": r.cost, "spec_score": r.spec_score,
                    "work": r.work_done, "review": r.review, "merged": r.merged, "discarded": r.discarded,
                    "files": [n.name for n in s.fs.listdir(f"{COMPANY}/agents/runs/{r.id}")]
                    if s.fs.exists(f"{COMPANY}/agents/runs/{r.id}") else []}
                   for r in g.runs]
    out["upgrades"] = [{"key": k, "title": t, "hours": h, "cash": c, "requires": req, "what": what,
                        "installed": g.has(k), "available": not req or g.has(req)}
                       for k, (t, h, c, req, _term, what) in UPGRADES.items()]
    out["models"] = {k: {"cost_per_point": v[0], "points_per_agent": v[1]} for k, v in MODELS.items()}
    out["default_model"] = s.shell.env.get("AGENT_MODEL", "fast") if s.shell else "fast"

    # ---------------------------------------------------------- money
    out["investors"] = [{"key": i.key, "name": i.name, "kind": i.kind, "firm": i.firm,
                         "check": f"{money(i.check_min)} - {money(i.check_max)}",
                         "min_mrr": round(i.min_mrr), "cares": i.cares, "warm": i.warm, "status": i.status,
                         "can_pitch": g.week - i.last_pitch >= 6 and i.status not in ("invested", "termsheet")}
                        for i in g.investors.values() if i.known]
    out["termsheets"] = [{"id": t.id, "investor": g.investors[t.investor].name, "kind": t.kind, "amount": t.amount,
                          "cap": t.cap, "discount": t.discount, "pre_money": t.pre_money, "liq_pref": t.liq_pref,
                          "participating": t.participating, "pool_pct": t.pool_pct, "board_seat": t.board_seat,
                          "expires": t.expires, "status": t.status,
                          "founder_after": funding.founder_after(g, t) if t.kind == "priced" and t.status == "open" else None}
                         for t in g.termsheets]
    out["captable"] = [{"name": h.name, "kind": h.kind, "shares": round(h.shares), "pct": pct, "invested": h.invested}
                       for h, pct in funding.ownership(g)]
    out["safes"] = [{"investor": x.investor, "amount": x.amount, "cap": x.cap, "discount": x.discount} for x in g.safes]
    out["loans"] = [{"lender": l.lender, "kind": funding.LOAN_NAMES[l.kind], "balance": round(l.balance),
                     "payment": round(engine.loan_payment(g, l)[0]), "guarantee": l.guarantee} for l in g.loans]
    out["loan_offers"] = [{"key": o.key, "lender": o.lender, "kind": funding.LOAN_NAMES[o.kind], "amount": o.amount,
                           "text": funding.describe_loan(o)} for o in g.loan_offers.values() if o.status == "open"]
    offer = funding.current_offer(g)
    out["offer"] = ({"buyer": offer.buyer, "price": offer.price, "kind": offer.kind, "status": offer.status,
                     "close_week": offer.close_week} if offer else None)
    out["hires"] = [{"key": h.key, "name": h.name, "role": h.role, "cost": h.weekly_cost, "equity": h.equity,
                     "blurb": h.blurb, "active": h.active} for h in g.hires.values()]

    # ---------------------------------------------------------- inbox & learning
    out["emails"] = [{"id": e.id, "sender": e.sender, "subject": e.subject, "week": e.week, "kind": e.kind,
                      "done": e.done, "path": files.email_path(e),
                      "exists": s.fs.exists(f"{COMPANY}/{files.email_path(e)}"),
                      "open": (e.kind == "decision" and not e.done and e.ref != "offer")
                      or (e.kind == "challenge" and g.challenges.get(e.ref) == "open")}
                     for e in reversed(g.emails)]
    out["challenges"] = [{"id": cid, "subject": ch.subject, "title": ch.title, "text": ch.text, "state": st,
                          "needs_value": "Then: answer" not in ch.text, "files": missions.practice_files(s, ch) if st == "open" else [],
                          "terminal": ch.subject == "terminal" or cid == "d5"}      # these are solved by typing commands
                         for cid, st, ch in ((cid, st, missions.BY_ID[cid]) for cid, st in g.challenges.items())]
    out["notebook"] = [{"key": k, "name": LESSONS[k[3:]].title if k.startswith("sh_") else TERMS[k].name,
                        "subject": of_entry(k),
                        "status": p.bash_status(k[3:]) if k.startswith("sh_") else p.term_status(k)}
                       for k in g.notebook]
    out["profile"] = p.counts()
    out["subjects"] = {k: {"label": x.label, "about": x.about} for k, x in SUBJECTS.items()}
    # which commands belong to the game (name or alias -> subject); every other command is real bash
    out["game_commands"] = {n: COMMANDS[c.name][0] for n, c in s.shell.commands.items() if c.kind == "game"} if s.shell else {}
    from ..learn import founder_map
    from ..learn.sources import SOURCES, CHECKED
    out["map"] = {"here": founder_map.current_phase(g), "checked": CHECKED,
                  "phases": [{"title": ph.title, "goal": ph.goal, "work": ph.work, "time": ph.time, "italy": ph.italy,
                              "crossing": {k: ph.crossing[k] for k in PILLARS}, "done_when": ph.done_when, "trap": ph.trap, "game": ph.game,
                              "terms": [t for t in ph.terms],
                              "sources": [{"title": SOURCES[x].title, "url": SOURCES[x].url, "kind": SOURCES[x].kind}
                                          for x in ph.sources]} for ph in founder_map.PHASES]}
    out["course"] = course(s)
    return out


def course(s) -> dict:
    """The stages, the library and What's current; the browser shows this and sends `course ...` commands."""
    from ..learn import current, product, roadmap
    from ..learn.missions import BY_ID
    from ..learn.roadmap_types import Say
    from ..learn.sources import SOURCES
    p, nxt = s.profile, roadmap.next_mission(s.profile)

    def mission(m) -> dict:
        m = roadmap.tailored(p, m)
        return {"id": m.id, "title": m.title, "why": m.why, "place": m.place, "steps": [{"text": x, "say": isinstance(x, Say)} for x in m.steps], "files": [{"path": f, "content": c} for f, c in m.files],
                "example": m.example, "ask": m.ask, "done": m.id in p.course, "asks_product": roadmap.must_ask(p, m)}

    def stage(st) -> dict:
        return {
         "n": st.n, "pillar": st.pillar, "title": st.title, "picture": st.picture, "goal": st.goal, "lasts": st.lasts, "tools": st.tools, "game": st.game, "yours": st.yours, "example": st.example,
         "state": st.state, "progress": roadmap.progress(p, st),
         "lessons": [{"id": x, "title": LESSONS[x].title, "try": LESSONS[x].try_it, "status": p.bash_status(x)} for x in st.lessons],
         "drills": [{"id": d, "title": BY_ID[d].title, "done": bool(p.mechanics.get("challenge_" + d)),
                     "open": s.game.challenges.get(d) == "open"} for d in st.drills],
         "missions": [mission(m) for m in st.missions],
         "ideas": [{"id": x, "title": TERMS[x].name, "done": p.term_status(x) in ("practiced", "mastered")} for x in st.ideas],
         "sources": [{"title": SOURCES[x].title, "url": SOURCES[x].url} for x in st.sources]}
    return {"next": nxt.id if nxt else "", "product": {"kind": product.chosen(p), **product.current(p)}, "pillars": roadmap.PILLARS,
            "stages": [stage(st) for st in roadmap.STAGES], "library": [stage(st) for st in roadmap.LIBRARY], "current": current.as_data()}


def glossary(s) -> dict:
    """Every term and shell lesson with its mastery status (the Learn tab)."""
    p = s.profile
    return {
        "tiers": [{"tier": t, "title": title,
                   "subject": next(of_term(x) for x in TERMS.values() if x.tier == t),
                   "terms": [{"id": x.id, "name": x.name, "status": p.term_status(x.id), "met": x.id in s.game.notebook,
                              "shelf": x.shelf}
                             for x in TERMS.values() if x.tier == t]} for t, title in TIERS.items()],
        "lessons": [{"id": l.id, "title": l.title, "level": l.level, "level_title": LEVELS[l.level],
                     "status": p.bash_status(l.id), "met": "sh_" + l.id in s.game.notebook} for l in LESSONS.values()],
    }


def media() -> dict:
    """The concept labs and the video library (static data, see learn/media.py)."""
    from dataclasses import asdict
    from ..learn import media as m
    return {"groups": m.GROUPS, "checked": m.VIDEOS_CHECKED, "labs": [asdict(x) for x in m.LABS.values()],
            "videos": [asdict(v) for v in m.VIDEOS.values()],
            "names": {**{t.id: t.name for t in TERMS.values()}, **{f"sh_{x.id}": x.title for x in LESSONS.values()}}}


def start_info(runner) -> dict:
    """What the start screen needs: is there a save, which scenarios, profile progress."""
    from .. import save as savefile
    from ..game import debrief
    import json
    p = runner.profile
    save = None
    if savefile.has_save():
        try:
            data = json.loads(savefile.save_path().read_text())
            save = {"company": data["game"]["company"], "week": data["game"]["week"], "run": data["game"]["run_number"]}
        except (OSError, ValueError, KeyError):
            save = None
    recommended = "focusly"
    if p.runs:
        _, recommended = debrief.plan_next_run(p, p.endings[-1]["scenario"] if p.endings else "")
    return {"question": runner.question if runner.busy else None,
            "save": save, "runs": p.runs, "profile": p.counts(), "endings": p.endings[-5:],
            "recommended": recommended, "first_run": p.runs == 0, "active": runner.session is not None and not runner.ended,
            "scenarios": [{"id": k, "company": v.company, "tagline": v.tagline, "model": v.model,
                           "played": p.scenarios.get(k, 0)} for k, v in SCENARIOS.items()]}
