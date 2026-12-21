"""Researched depth for curriculum entries: current numbers and practice,
with sources (ids from sources.py) and the date they were checked.

Applied to TERMS at import time (see the end of terms.py). An entry here
REPLACES the term's 'Go deeper' text when it has one, and attaches its
sources. Keep claims as specific as the sources allow, say when sources
disagree, and prefer ranges over false precision.
"""
from __future__ import annotations

from .sources import CHECKED, SOURCES

# term id -> (go-deeper text or "" to keep the existing one, [source ids])
RESEARCH: dict[str, tuple[str, list[str]]] = {
    # ------------------------------------------------------------ founders & Italy
    "founder": (
        "Going solo is increasingly common: in Carta's data 36.3% of new US startups in the first half of 2025 had a "
        "single founder, up from 23.7% in 2019 - yet solo-led companies received a much smaller share of venture "
        "money (14.7% of priced-round cash in 2024). Investors worry about a single point of failure; AI agents "
        "and a strong advisor or first hire are how solo founders answer that.",
        ["carta_solo"]),
    "partita_iva": (
        "Three things beginners miss. (1) On the flat-rate regime you charge NO VAT on your invoices (they carry the "
        "note 'operazione senza applicazione dell'IVA' and a EUR 2 stamp above EUR 77.47) - and you cannot recover "
        "the VAT you pay on costs. (2) The tax is small, the pension contributions are not: a freelance professional "
        "pays INPS 'gestione separata' at about 26% (26.07% in 2026) of the same taxable base; traders and craftsmen "
        "pay their own INPS scheme with a fixed minimum. (3) The 5% rate needs a genuinely new activity (no similar "
        "activity in the previous three years, not your old job continued). Above EUR 85,000 you leave the regime "
        "the next year; above EUR 100,000 you leave immediately.",
        ["forfettario_2026", "forfettario_5pct", "forfettario_vat", "inps_gs_2026"]),
    "srl": (
        "Typical 2026 costs reported by Italian guides: SRL with notary EUR 2,300-4,500 all in (notary fee often "
        "EUR 1,500-2,500 + VAT, registration tax EUR 200, stamp duty, chamber of commerce fees, book stamping "
        "EUR 309.87); SRLS with the standard statute from about EUR 300-400 plus capital. Running costs are the same "
        "for both: an accountant (commercialista), the annual chamber fee (many chambers add a 20% surcharge), and "
        "filings. Figures vary by chamber of commerce and notary - get a quote. Capital: since 2013 an ordinary SRL can "
        "also start from EUR 1; below EUR 10,000 it must be paid in full, in cash, and part of each year's profit "
        "goes to a legal reserve until the EUR 10,000 is reached. From EUR 10,000 up, 25% is paid at the start.",
        ["notaionline_srl", "promarketer_srl", "srl_capital"]),
    "startup_innovativa": (
        "Under Law 193/2024 the status lasts three years by default; MIMIT says it can reach five years in total if "
        "at least one growth condition is met (e.g. a capital increase from an investor or strong R&D spending), with "
        "further extensions for scale-ups - guides disagree on the absolute maximum, so check the current text of "
        "art. 25 DL 179/2012. Companies mainly doing consulting or agency work are now excluded. Registration uses the "
        "updated MIMIT self-certification form (mandatory since June 2025), and the requirements are re-declared "
        "periodically.",
        ["mimit_startup", "startup_193", "pmi_startup"]),
    "iva_vat": (
        "The three cases to remember. Selling to an Italian customer: add 22% IVA (unless you are on the flat-rate "
        "regime, which charges none). Selling a service to a BUSINESS in another EU country with a valid VAT number: "
        "you usually charge no VAT and the customer pays it in their country ('reverse charge'). Selling digital "
        "services to CONSUMERS in other EU countries: Italian VAT until your total EU cross-border consumer sales pass "
        "EUR 10,000 a year, then the customer's country's VAT, declared quarterly through the One-Stop Shop.",
        ["eu_oss", "eu_vat_services", "forfettario_vat"]),
    "e_invoicing": ("", ["einvoice_forf"]),
    "gdpr": ("", ["gdpr_text"]),
    "limited_liability": (
        "In Italy the SRL (or SRLS) is the usual limited-liability vehicle for a startup. A sole trader with a "
        "Partita IVA has NO limited liability: business debts are personal debts.",
        ["notaionline_srl"]),
    # ------------------------------------------------------------ agentic AI
    "agent": (
        "Anthropic's guidance distinguishes workflows (LLM calls wired together by your code along fixed paths) from "
        "agents (the model decides its own steps and tool calls) - and advises starting with the simplest thing that "
        "works. Coding agents in 2026 (Claude Code, Codex, Cursor, Copilot, Gemini CLI...) share the same core: "
        "read files, run commands, edit, test, repeat, with permission prompts for risky actions.",
        ["anthropic_agents", "claude_code_features"]),
    "context": (
        "Models attend less reliably to information buried in long contexts, and every token is billed. Current "
        "practice is 'just in time' context: give the agent tools to find what it needs (search, read file) rather "
        "than pasting everything in, and keep long research inside subagents that return only a summary.",
        ["anthropic_context"]),
    "context_engineering": ("", ["anthropic_context"]),
    "agents_md": (
        "AGENTS.md became an open standard: in December 2025 OpenAI donated it (and Anthropic donated MCP) to the "
        "Linux Foundation's new Agentic AI Foundation; it is read by Codex, Cursor, Copilot, Gemini CLI and others. "
        "Claude Code reads CLAUDE.md. Keep it short and specific: commands, conventions, gotchas - not an essay. Its docs "
        "aim for under 200 lines: a longer file costs more context and is followed less well.",
        ["aaif", "claude_code_features", "cc_memory"]),
    "skills": ("", ["claude_code_features"]),
    "subagents": (
        "In Claude Code and its Agent SDK, a subagent runs in its own fresh context window and hands back only its "
        "result - ideal for research or review that would otherwise flood the main context.",
        ["claude_code_features", "anthropic_context"]),
    "hooks": (
        "In Claude Code a hook that runs before a command (PreToolUse) stops it by ending with exit code 2; what it prints on "
        "stderr is told to the agent. Exit code 1 only counts as an error of the hook: the command still runs.",
        ["cc_hooks", "claude_code_features"]),
    "mcp": (
        "Created by Anthropic in 2024 and donated in December 2025 to the Agentic AI Foundation (Linux Foundation), "
        "co-founded with OpenAI and Block and backed by Google, Microsoft and AWS - it is now the common way agent "
        "tools connect to outside systems. Every MCP server you connect is also code and data you trust: install "
        "only what you need, from sources you trust.",
        ["aaif", "owasp_agentic"]),
    "spec_driven": ("", ["spec_kit"]),
    "parallel_agents": (
        "Common 2026 setup: one git worktree (separate checkout + branch) per agent, so they never write to the same "
        "files. Practitioners report that the limit then becomes review: each agent's branch still needs a human "
        "to read, test and merge it.",
        ["worktrees"]),
    "worktrees": (
        "`claude -w <name>` starts a session in its own worktree. By default it starts from the copy on the server (origin), so "
        "commits you did not push are missing, and ignored files such as .env are not copied.",
        ["cc_worktrees", "worktrees"]),
    "prompt_injection": (
        "Prompt injection is #1 in OWASP's Top 10 for LLM applications (2025 and 2026 editions); in the 2026 list "
        "'excessive agency' (an AI allowed to do more than it should) rose to #3; OWASP also publishes a separate Top 10 for agentic applications "
        "(goal hijacking, tool misuse...). The defence is architectural: least privilege, human approval for "
        "irreversible actions, and treating everything the model reads as untrusted.",
        ["owasp_llm_2026", "owasp_agentic"]),
    "guardrails": (
        "In Claude Code, permission rules live in .claude/settings.json. Deny rules are checked first, then ask, then allow; the first "
        "list with a match decides.",
        ["cc_permissions", "owasp_agentic", "claude_code_features"]),
    "ai_code_security": ("", ["veracode_2025", "owasp_llm_2026"]),
    "hallucination": (
        "Common agent hallucinations: invented function names or library options, fake file paths, claims that tests "
        "passed, made-up citations. Note the related trap from METR's 2025 study: developers FELT 20% faster with AI "
        "while measurably being slower - your impression of the agent's work is not evidence either.",
        ["metr_2025"]),
    "ai_productivity": ("", ["metr_2025", "metr_2026", "dora_2025"]),
    "code_review": (
        "Google's DORA 2025 survey (~5,000 professionals): 90% use AI at work, but only about a quarter trust its "
        "output a lot, and about 30% trust it little or not at all. AI adoption now goes with higher delivery "
        "throughput but still with more instability (failed changes, rework) - review is where that is caught. Keep "
        "agent changes small so they can actually be reviewed.",
        ["dora_2025", "dora_blog_2025", "worktrees"]),
    "eu_ai_act": (
        "Timeline as of late 2026: bans since February 2025; rules for general-purpose AI models since August 2025; "
        "transparency duties (Article 50) since 2 August 2026, with a grace period to 2 December 2026 for marking "
        "AI-generated content from systems already on the market; high-risk rules moved by the Digital Omnibus to "
        "2 December 2027 (Annex III uses) and 2 August 2028 (AI inside regulated products). Commentators disagree on "
        "some details - check the Official Journal text before relying on a date.",
        ["ai_act_omnibus", "ai_act_gd"]),
    # ------------------------------------------------------------ growth & metrics benchmarks
    "churn": (
        "Benchmarks (2025-26 datasets; definitions differ, so compare like with like): B2B SaaS monthly logo churn "
        "about 3-7% for small-business customers, 1.5-5% mid-market, 1-2% enterprise; one 500-company dataset puts "
        "the overall median near 4.7% a month. Consumer subscription apps lose far more: RevenueCat reports a "
        "majority of annual subscribers cancelling within the first year. Also track revenue churn, which differs "
        "when big and small customers leave at different rates.",
        ["churn_b2b", "churn_revmine", "revenuecat_2026"]),
    "nrr": (
        "Targets often quoted for 2025-26: SMB SaaS 100-105%, mid-market 110-115%, enterprise 115-130%. Below 100% "
        "means your existing customers shrink over time; gross revenue retention (ignoring upgrades) can never "
        "exceed 100%.",
        ["nrr_bench"]),
    "cac": (
        "Blended CAC divides ALL sales and marketing spend by all new customers; paid CAC counts only paid "
        "channels. Investors will ask which one - and many B2B companies saw paid acquisition get more expensive "
        "in 2025-26, which is why content, partnerships and product-led growth matter.",
        ["payback_bench"]),
    "payback": (
        "2025 data puts the B2B SaaS median CAC payback around 15-16 months (down from about 18 the year before), "
        "with large spread by deal size: roughly 8-12 months for small-business products, 14-18 mid-market, 18-24 "
        "enterprise. Under 12 months is considered efficient.",
        ["payback_bench", "payback_segments"]),
    "ltv_cac": (
        "3x is the classic rule of thumb; one 2025 dataset reports young (under USD 1M ARR) B2B SaaS at a median of about "
        "2.4x with 21-month payback. Investors often look at payback first, because a high ratio that takes three "
        "years to earn back can still run you out of cash.",
        ["payback_bench"]),
    "gross_margin": (
        "Classic SaaS: around 75-85% (one 2026 benchmark of 342 companies puts the median at 80%). AI products are "
        "lower because every use costs inference: ICONIQ's data puts average AI-product gross margin around 45% in "
        "2025, and Bessemer found some of the fastest-growing AI startups near 25%. Pricing and model choice "
        "(caching, smaller models for easy calls) are how AI founders push margin up.",
        ["ai_margins"]),
    "conversion": ("", ["chartmogul_conv", "trial_bench"]),
    "free_trial": (
        "ChartMogul (200 B2B products, 2026): freemium typically converts 3-5% (8-12% is great), no-card trials "
        "4-6% (10-15% great), card-required trials 25-35% (50-60% great). First Page Sage reports opt-out trials "
        "near 49% vs opt-in near 18%. Card-required trials get far fewer signups, so compare paying customers per "
        "visitor.",
        ["chartmogul_conv", "trial_bench"]),
    "freemium": ("", ["chartmogul_conv"]),
    "benchmark": ("", ["churn_b2b", "payback_bench", "chartmogul_conv"]),
    "sales_cycle": (
        "Rough 2025-26 ranges: small-business deals 2-6 weeks; mid-market about 1-3 months (one study's median "
        "92 days); enterprise 3-9 months. Budget runway for the cycle: the revenue arrives long after the first call.",
        ["sales_cycle"]),
    "pipeline": (
        "Cold outreach converts poorly: 2025 studies report cold-email reply rates from under 0.5% to about 3% on "
        "typical lists (higher with carefully researched, segmented lists). Warm introductions, content and "
        "existing customers fill pipelines far more efficiently.",
        ["cold_email"]),
    # ------------------------------------------------------------ funding (Italy & EU)
    "vc": (
        "Italy is a small but growing VC market: about EUR 1.7 billion invested in Italian startups in 2025 across "
        "~440 rounds (Growth Capital / Italian Tech Alliance), with CDP Venture Capital (the state-backed fund) a "
        "major participant. Many Italian startups also raise from international funds once they have traction.",
        ["italy_vc_2025"]),
    "valuation": (
        "Directional 2025-26 data: European pre-seed raises are often around EUR 0.5-1 million at EUR 3-6 million "
        "pre-money, while US seed valuations run several times higher for similar metrics. Sources disagree; use "
        "them as a range, not a price tag.",
        ["europe_preseed"]),
    "safe": (
        "Created by Y Combinator in 2013; since 2018 the standard is the 'post-money SAFE', whose cap includes all "
        "SAFE money, so each SAFE's final percentage is simply amount / cap. In Italy a SAFE is not a native legal "
        "instrument - see 'SAFE in Italy'.",
        ["italian_safe"]),
    "italian_safe": ("", ["italian_safe", "italian_safe_dojo"]),
    "investor_tax_incentive": (
        "Status in December 2026: the 65% 'de minimis' deduction applies to investments from 1 January 2025, up to "
        "EUR 100,000 a year per investor, only for individuals, and only if the startup files a request with MIMIT "
        "BEFORE the investment (a July 2026 decree raised the company's de minimis cap to EUR 300,000 over three "
        "years). The ordinary 30% deduction (up to EUR 1 million a year) lapsed on 1 January 2026 when its EU "
        "approval expired; on 14 December 2026 the European Commission approved its extension to 2031, effective "
        "from 17 June 2026 - investments made between 1 January and 16 June 2026 only qualify for the 65% route. "
        "MIMIT announced an operating circular: read it before promising an investor anything.",
        ["mimit_deminimis", "deminimis_2026", "bonus30_eu", "bonus30"]),
    "non_dilutive": ("", ["mimit_smartstart", "smartstart_2026", "eic_accelerator"]),
    "corporate_tax": ("", ["srl_tax_2026"]),
    "social_contributions": ("", ["inps_commercianti", "inps_gs_2026", "srl_tax_2026"]),
}


# How long what a term teaches stays true (shown as LASTS in the notebook).
# Default: "principle" - holds in any year and any country.
#   "practice": today's best practice; the problem is permanent, the tools and names change fast.
#   "rules":    law, tax rates, thresholds and deadlines; true for a place and a year - re-check before acting.
SHELF: dict[str, str] = {
    **{t: "practice" for t in (
        "agents_md", "skills", "hooks", "mcp", "subagents", "worktrees", "spec_driven", "context_engineering",
        "parallel_agents", "plan_mode", "italian_safe", "safe")},
    **{t: "rules" for t in (
        "partita_iva", "srl", "startup_innovativa", "iva_vat", "e_invoicing", "gdpr", "eu_ai_act",
        "investor_tax_incentive", "non_dilutive", "corporate_tax", "social_contributions")},
}


def apply(terms: dict) -> None:
    for term_id, shelf in SHELF.items():
        terms[term_id].shelf = shelf
    for term_id, (deeper, sources) in RESEARCH.items():
        term = terms[term_id]
        if deeper:
            term.deeper = deeper
        term.sources = list(sources)
        term.checked = CHECKED


def check() -> list[str]:
    """Problems with the research table (used by a test)."""
    from .terms import TERMS
    problems = []
    for term_id, (_deeper, sources) in RESEARCH.items():
        if term_id not in TERMS:
            problems.append(f"unknown term {term_id}")
        problems += [f"{term_id}: unknown source {s}" for s in sources if s not in SOURCES]
        if not sources:
            problems.append(f"{term_id}: no sources")
    problems += [f"shelf: unknown term {t}" for t in SHELF if t not in TERMS]
    problems += [f"shelf rules without sources: {t}" for t, v in SHELF.items() if v == "rules" and t not in RESEARCH]
    return problems
