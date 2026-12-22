"""The Founder's map: how the real journey of a solo founder looks in 2026
(Italy first), phase by phase - and where the player's run is on it.

This is the 'big picture' that ties the three skills together. Every
phase says what the work really is, how long it tends to take, the
Italian/EU paperwork that comes with it, how startup, agents and terminal
meet at that stage, how you know you're done, and which game commands
practise it. Numbers are ranges from the sources in sources.py; they are
orientation, not promises.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .sources import CHECKED
from .subjects import PILLARS


@dataclass
class Phase:
    key: str
    title: str
    goal: str
    work: list[str]              # what a solo founder actually does
    time: str                    # typical duration and numbers
    italy: list[str]             # legal / tax / funding steps in Italy & the EU
    crossing: dict[str, str]     # how startup / agents / terminal meet here
    done_when: str
    trap: str                    # the classic mistake in this phase
    game: list[str]              # commands that practise it
    terms: list[str]             # notebook entries to read
    sources: list[str] = field(default_factory=list)


PHASES = [
    Phase(
        "explore", "1. Find a problem worth solving",
        "Discover a painful, frequent problem for a specific group of people - before building anything.",
        ["Pick a group you can reach (students, small agencies, developers...) and talk to 10-20 of them.",
         "Ask about the last time the problem happened and what they did - not whether they like your idea.",
         "Collect workarounds: spreadsheets, interns, habits. A painful workaround is your best evidence.",
         "Use an AI assistant to prepare interview questions and summarise notes - never to replace the talking."],
        "Usually 2-6 weeks, 10-20 conversations. Costs almost nothing but time.",
        ["Nothing to register yet: you can talk to customers as a private person."],
        {"startup": "Evidence beats opinion: the interviews decide the idea.",
         "agents": "Not yet. Writing code now would be building on a guess.",
         "terminal": "Your notes are files: `grep -il pricing customers/notes/*` finds patterns across all of them."},
        "Several people describe the same painful problem unprompted, and some commit something (time, an intro, money).",
        "Falling in love with a solution and 'validating' it with friends who are being polite.",
        ["interview", "idea", "cat customers/notes/<name>.md", "grep"],
        ["problem", "customer_interview", "hidden_need", "validation"]),
    Phase(
        "validate", "2. Commit, and sell before you build",
        "Choose one problem and get a first commitment: a letter of intent, a pre-order or a paid pilot.",
        ["Write a one-sentence value proposition and test it on the people you interviewed.",
         "Offer early access, a pre-sale or a paid pilot; a waitlist is weaker evidence than money.",
         "Set a first price from what interviewees said they pay today for workarounds.",
         "Decide the smallest product that solves the core problem (the MVP scope)."],
        "1-4 weeks. A first paying user or a signed letter of intent is the milestone.",
        ["To invoice as an individual: open a Partita IVA (free, online). A genuinely new activity on the regime "
         "forfettario pays a 5% substitute tax for five years, up to EUR 85,000 revenue a year - its invoices carry "
         "no VAT, and INPS pension contributions (about 26% for freelancers) are the bigger cost.",
         "Every Italian invoice is electronic (SDI) - pick invoicing software before the first sale.",
         "The moment you collect emails or accounts you handle personal data: privacy policy and GDPR basics."],
        {"startup": "Money - or a signature - is the only validation that counts.",
         "agents": "Agents can build a landing page or a clickable prototype in hours: cheap tests, not the product.",
         "terminal": "`cat product/ideas.md`, then `idea pick`: commit in writing."},
        "Someone outside your circle has paid or signed, and you can name who the product is for (your ICP).",
        "Spending months on paperwork or a company before a single customer has committed.",
        ["idea pick", "price", "growth"],
        ["problem_solution_fit", "wtp", "pricing", "partita_iva", "e_invoicing", "gdpr"],
        ["forfettario_2026", "forfettario_5pct", "forfettario_vat", "inps_gs_2026", "einvoice_forf", "gdpr_text"]),
    Phase(
        "build", "3. Build the MVP with AI agents",
        "Ship the smallest product that solves the core problem, built by agents you direct and check.",
        ["Write a short spec per feature: goal, context (real customer notes), 3-5 tasks, acceptance tests, out of scope.",
         "Keep a project memory file (AGENTS.md / CLAUDE.md) with commands, conventions and gotchas.",
         "Let agents plan first, work in small changes, and run tests on every change.",
         "Review every change before it ships - especially anything touching logins, payments or user data.",
         "Use parallel agents only for independent tasks, each in its own workspace (git worktree)."],
        "A narrow MVP often takes 2-8 weeks for one founder with agents. Costs: an AI coding subscription or API "
        "usage, hosting, a domain - typically tens to a few hundred euro a month.",
        ["Using customer data with an AI model makes the provider a data 'processor' under GDPR: check its terms.",
         "AI features shown to users must say they are AI, and AI-generated content must be marked (EU AI Act "
         "transparency, since August 2026)."],
        {"startup": "Build only what interviews asked for - every other feature is a guess paid in compute and debt.",
         "agents": "Spec quality drives everything: weak spec, more bugs, more debt, slower next time.",
         "terminal": "Verify, don't trust: `grep -c FAIL agents/runs/<run>/tests.log` before `merge`."},
        "Real users can use the core feature without you hand-holding them.",
        "Shipping agent code unreviewed because it 'looks right' - studies find AI-written code often contains "
        "security flaws, and developers overestimate how much AI speeds them up.",
        ["spec new", "spec check", "agent run", "review", "merge", "upgrade"],
        ["spec", "spec_driven", "context_engineering", "agents_md", "code_review", "tests", "ai_code_security",
         "ai_productivity", "eu_ai_act"],
        ["anthropic_agents", "anthropic_context", "spec_kit", "veracode_2025", "metr_2025", "dora_2025", "ai_act_omnibus"]),
    Phase(
        "launch", "4. Launch, measure, learn",
        "Get the first 10-100 paying customers and find out whether they stay.",
        ["Go where your customers already are: direct messages, communities, content, partners - one or two channels.",
         "Measure the funnel every week: visitors, signups, paying customers, churn.",
         "Keep interviewing: churned users teach you more than happy ones.",
         "Test price deliberately; most first-time founders charge too little."],
        "Months, not weeks. Benchmarks for comparison: B2B SaaS for small businesses loses about 3-7% of customers "
        "a month; no-card trials convert roughly 4-6% (10-15% is great); cold emails get roughly 1-3% replies.",
        ["Selling to consumers in other EU countries: above EUR 10,000 a year of cross-border consumer sales you "
         "charge their VAT, declared via the One-Stop Shop - payment providers can calculate it."],
        {"startup": "Retention is the truth: churn shows whether the product is essential.",
         "agents": "Ship fixes fast, but keep changes small enough to review - speed without review means incidents.",
         "terminal": "`cut -d, -f1,3 finance/metrics.csv | tail -n 8` shows your MRR trend in one line."},
        "Retention flattens (customers stop leaving after the first weeks) and new customers arrive without you pushing each one.",
        "Buying growth with ads while churn is high: paying to fill a leaky bucket.",
        ["growth", "content", "ads", "launch", "outbound", "sales", "metrics"],
        ["funnel", "free_trial", "churn", "benchmark", "pmf", "premature_scaling", "iva_vat"],
        ["churn_b2b", "chartmogul_conv", "cold_email", "eu_oss"]),
    Phase(
        "company", "5. The company and the money decision",
        "Put the business in a company and decide how to fund growth: revenue, grants, loans or investors.",
        ["Open an SRL (or SRLS) when you raise money, hire, sign larger contracts or outgrow the flat-rate regime.",
         "Register as a startup innovativa if you qualify - it helps with investors and public programmes.",
         "Decide: bootstrap on revenue, use non-dilutive money (Smart&Start, EIC), take a loan, or raise from angels/VCs.",
         "If raising: build a deck from real evidence, learn your numbers by heart, get warm introductions."],
        "Raising usually takes 3-6 months - start with 9-12 months of runway left. Directional 2025-26 ranges: "
        "European pre-seed rounds around EUR 0.5-1M at EUR 3-6M pre-money; Italy saw about EUR 1.7B of VC in 2025.",
        ["SRL setup about EUR 2,500-4,500 with a notary (SRLS from a few hundred euro; capital can start at EUR 1), "
         "plus yearly accountant and chamber fees.",
         "Early Italian rounds are often an 'Italian SAFE' (advance toward a future capital increase) or a "
         "convertible SFP, or a small direct capital increase - with a lawyer.",
         "Investors in a startup innovativa may deduct part of the investment from their income tax: 65% (de minimis, "
         "request to MIMIT before investing) or 30% (extended to 2031 in December 2026) - check the current rules.",
         "Smart&Start Italia: interest-free loan for a EUR 100k-1.5M plan, covering most of it (80%; 90% for "
         "under-36 / women teams) - part can become a grant if private investors join. Read the current call."],
        {"startup": "Every euro raised is priced in ownership; every euro borrowed must be repaid. Know which you need.",
         "agents": "Agents let a solo founder reach traction with far less money - which is leverage in negotiations.",
         "terminal": "`waterfall 3m` and `cat finance/captable.txt` show what a deal really means for you."},
        "You are default alive, or you have funding for 18+ months to reach the next milestone.",
        "Raising at the last minute, with no alternatives and no leverage.",
        ["deck", "network", "pitch", "ts", "captable", "waterfall", "loan"],
        ["srl", "startup_innovativa", "bootstrapping", "non_dilutive", "italian_safe", "investor_tax_incentive",
         "valuation", "dilution", "term_sheet"],
        ["notaionline_srl", "startup_193", "italian_safe", "mimit_deminimis", "bonus30_eu", "mimit_smartstart", "smartstart_2026", "europe_preseed",
         "italy_vc_2025", "eic_accelerator"]),
    Phase(
        "grow", "6. Grow a repeatable business",
        "Turn what works into a machine: a repeatable channel, healthy unit economics, the first hires.",
        ["Double down on the channel that works; cut the rest.",
         "Watch unit economics: CAC payback (B2B median about 15-16 months; under 12 is efficient), LTV:CAC, gross margin.",
         "Expand to an adjacent customer segment once the first one is happy.",
         "Hire for the bottleneck you can't fix with agents (often sales or senior engineering) - with vesting.",
         "Move up-market carefully: enterprise deals take 3-9 months and ask for security and compliance."],
        "Years. AI products should watch gross margin closely: around 45% on average in 2025 versus ~80% for classic SaaS.",
        ["SRL profit pays IRES 24% plus IRAP (~3.9%); dividends to you are taxed again at 26%.",
         "Paying yourself or staff brings INPS contributions - budget them like rent."],
        {"startup": "Growth is a system: channel x conversion x retention x price.",
         "agents": "Agents scale your output; your review time does not - invest in tests, CI and evals.",
         "terminal": "Scripts turn weekly routines into one command: `./reports/weekly.sh`."},
        "Growth continues when you take a week off.",
        "Hiring or spending ahead of proven unit economics.",
        ["hire", "outbound", "sales", "upgrade", "refactor", "metrics"],
        ["unit_economics", "payback", "ltv_cac", "gross_margin", "nrr", "corporate_tax", "social_contributions",
         "vesting", "sales_cycle"],
        ["payback_bench", "ai_margins", "nrr_bench", "srl_tax_2026", "inps_commercianti", "sales_cycle"]),
    Phase(
        "outcome", "7. The outcome",
        "A profitable company you own, a funded company aiming bigger, a sale - or a clean shutdown and the next idea.",
        ["Profitable: keep control and decide your own pace.",
         "Funded: board, reporting, and a much larger target.",
         "Acquired: due diligence, the waterfall, often an earn-out - and a job at the buyer.",
         "Shut down: pay what you owe, tell customers early, keep the lessons. Most founders start again."],
        "Most outcomes take years. In Carta's US data about a third of new startups are now solo-founded; most successful startup exits are acquisitions, not IPOs.",
        ["Closing or selling an SRL has its own formal steps: a formal liquidation, or a transfer of the quote "
         "(by notary, or by an accountant with digital signatures)."],
        {"startup": "Every outcome is decided by choices made in phases 1-6.",
         "agents": "Clean code and tests raise what a buyer pays; technical debt is found in due diligence.",
         "terminal": "Your history is your lab notebook: `history | grep pitch`."},
        "You chose the outcome instead of running out of options.",
        "Ignoring the waterfall: a 'good' price can leave the founder with little after debt and preferences.",
        ["mna", "waterfall", "goals"],
        ["exit", "acquisition", "waterfall", "default_alive"],
        ["carta_solo"]),
]


def current_phase(g) -> int:
    """Index of the phase the player's run is in."""
    from ..game import engine
    if g.ended or g.won_paths:
        return 6
    if g.idea < 0:
        return 0
    if not g.runs:
        return 1
    if not engine.live(g):
        return 2
    m = engine.metrics(g)
    target = engine.win_targets(g)["profit_mrr"]
    if g.total_raised > 0 or m["mrr"] >= 0.5 * target:
        return 5 if m["mrr"] >= 0.5 * target else 4
    if m["customers"] >= 30 or g.flag("pitches") or g.loans:
        return 4
    return 3


def overview_lines(g) -> list[str]:
    here = current_phase(g)
    out = [f"THE FOUNDER'S MAP - the real journey of a solo founder (Italy/EU, checked {CHECKED})", ""]
    for i, phase in enumerate(PHASES):
        mark = "▶" if i == here else ("✔" if i < here else " ")
        out.append(f" {mark} {phase.title}" + ("   <- you are here" if i == here else ""))
        out.append(f"     {phase.goal}")
    out += ["", f"Details: map {here + 1}   (or map <1-{len(PHASES)}>)   ·   all sources: map sources"]
    return out


def phase_lines(index: int) -> list[str]:
    from .sources import SOURCES
    p = PHASES[index]
    out = [p.title.upper(), p.goal, "", "WHAT THE WORK REALLY IS"]
    out += [f"  - {w}" for w in p.work]
    out += ["", "TIME AND NUMBERS", f"  {p.time}", "", "ITALY & EU"]
    out += [f"  - {x}" for x in p.italy]
    out += ["", "WHERE THE TWO PILLARS MEET"]
    out += [f"  {k:<9} {p.crossing[k]}" for k in PILLARS]            # the terminal line is for the library; it stays in the data
    out += ["", "YOU'RE DONE WHEN", f"  {p.done_when}", "", "THE CLASSIC MISTAKE", f"  {p.trap}",
            "", "PRACTISE IT IN THE GAME", "  " + "   ".join(p.game),
            "", "READ IN YOUR NOTEBOOK", "  " + "  ".join(f"nb {t}" for t in p.terms)]
    if p.sources:
        out += ["", f"SOURCES (checked {CHECKED})"]
        out += [f"  - {SOURCES[s].title}\n    {SOURCES[s].url}" for s in p.sources]
    return out
