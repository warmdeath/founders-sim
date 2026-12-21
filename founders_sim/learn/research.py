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
        "Going solo is increasingly common: in Carta's data about 36% of new US startups in 2025 had a single "
        "founder, up from under a quarter in 2019 - yet solo-led companies received a much smaller share of venture "
        "money (around 15% of priced-round cash in 2024). Investors worry about a single point of failure; AI agents "
        "and a strong advisor or first hire are how solo founders answer that.",
        ["carta_solo"]),
    "partita_iva": ("", ["forfettario_2026", "forfettario_5pct"]),
    "srl": (
        "Typical 2026 costs reported by Italian guides: SRL with notary EUR 2,300-4,500 all in (notary fee often "
        "EUR 1,500-2,500 + VAT, registration tax EUR 200, stamp duty, chamber of commerce fees, book stamping "
        "EUR 309.87); SRLS with the standard statute from about EUR 300-400 plus capital. Running costs are the same "
        "for both: an accountant (commercialista), the annual chamber fee (raised 20% for 2026-2028), and filings. "
        "Figures vary by chamber of commerce and notary - get a quote.",
        ["notaionline_srl", "promarketer_srl"]),
    "startup_innovativa": (
        "Under Law 193/2024 the status lasts three years by default and can be extended under conditions (sources "
        "disagree on the maximum - check the current text). Registration uses the updated MIMIT self-certification "
        "form (mandatory since June 2025). The status must be kept up: requirements are re-declared periodically.",
        ["startup_193", "pmi_startup"]),
    "iva_vat": ("", ["eu_oss"]),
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
        "Claude Code reads CLAUDE.md. Keep it short and specific: commands, conventions, gotchas - not an essay.",
        ["aaif", "claude_code_features"]),
    "skills": ("", ["claude_code_features"]),
    "subagents": (
        "In Claude Code and its Agent SDK, a subagent runs in its own fresh context window and hands back only its "
        "result - ideal for research or review that would otherwise flood the main context.",
        ["claude_code_features", "anthropic_context"]),
    "hooks": ("", ["claude_code_features"]),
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
    "worktrees": ("", ["worktrees"]),
    "prompt_injection": (
        "Prompt injection is #1 in OWASP's 2026 Top 10 for LLM applications, with 'excessive agency' (an AI allowed "
        "to do more than it should) close behind; OWASP also publishes a separate Top 10 for agentic applications "
        "(goal hijacking, tool misuse...). The defence is architectural: least privilege, human approval for "
        "irreversible actions, and treating everything the model reads as untrusted.",
        ["owasp_llm_2026", "owasp_agentic"]),
    "guardrails": ("", ["owasp_agentic", "claude_code_features"]),
    "ai_code_security": ("", ["veracode_2025", "owasp_llm_2026"]),
    "hallucination": (
        "Common agent hallucinations: invented function names or library options, fake file paths, claims that tests "
        "passed, made-up citations. Note the related trap from METR's 2025 study: developers FELT 20% faster with AI "
        "while measurably being slower - your impression of the agent's work is not evidence either.",
        ["metr_2025"]),
    "ai_productivity": ("", ["metr_2025", "metr_2026", "dora_2025"]),
    "code_review": (
        "Google's DORA 2025 report found 90% of developers use AI at work but very few highly trust its output, and "
        "that AI tends to produce larger changes - which makes review the bottleneck. Keep agent changes small so "
        "they can actually be reviewed.",
        ["dora_2025", "worktrees"]),
    "eu_ai_act": ("", ["ai_act_omnibus"]),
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
        "3x is the classic rule of thumb; one 2025 dataset reports young (<$1M ARR) B2B SaaS at a median of about "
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
    "investor_tax_incentive": ("", ["mimit_deminimis", "bonus30"]),
    "non_dilutive": ("", ["mimit_smartstart", "smartstart_2026", "eic_accelerator"]),
    "corporate_tax": ("", ["srl_tax_2026"]),
    "social_contributions": ("", ["inps_commercianti", "srl_tax_2026"]),
}


def apply(terms: dict) -> None:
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
    return problems
