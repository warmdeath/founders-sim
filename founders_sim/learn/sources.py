"""Where the facts in the curriculum come from.

Every researched notebook entry lists source ids from this table and the
month it was last checked (CHECKED). When you update an entry, re-check
its sources and bump the date - rules (Italian tax, EU law) and
benchmarks (churn, conversion, valuations) change every year.

Quality notes, so a learner knows how much weight to give each source:
  official  - a government, EU body, standards body or the original study
  report    - a dataset-based industry report (methods published)
  guide     - a professional's or vendor's explainer; useful, check details
"""
from __future__ import annotations

from dataclasses import dataclass

CHECKED = "December 2026"


@dataclass(frozen=True)
class Source:
    title: str
    url: str
    kind: str        # official | report | guide


SOURCES: dict[str, Source] = {
    # ---------------------------------------------------- Italy: company, tax
    "notaionline_srl": Source("NotaiOnline - Costo costituzione SRL dal notaio",
                              "https://notaionline.it/guida/costo-costituzione-srl-notaio/", "guide"),
    "promarketer_srl": Source("Quanto costa aprire una SRL nel 2026 (calcolatore)",
                              "https://www.promarketer.it/tool/quanto-costa-aprire-srl/", "guide"),
    "srl_tax_2026": Source("SRL tassazione 2026: IRES, IRAP, dividendi",
                           "https://fiscoinvestimenti.it/srl-tassazione-2026-ires-irap-dividendi/", "guide"),
    "inps_commercianti": Source("INPS - Aliquote e contributi commercianti",
                                "https://www.inps.it/it/it/dettaglio-approfondimento.schede-informative.49849.aliquote-e-contributi-commercianti.html",
                                "official"),
    "forfettario_2026": Source("Regime forfettario 2026: limiti, requisiti e novita (Informazione Fiscale)",
                               "https://www.informazionefiscale.it/regime-forfettario-2025-limiti-requisiti-novita-partite-IVA", "guide"),
    "forfettario_5pct": Source("Fatture in Cloud - Regime forfettario: agevolazioni per le start-up (5%)",
                               "https://www.fattureincloud.it/guida-regime-forfettario/agevolazioni-startup/", "guide"),
    "einvoice_forf": Source("Fatture in Cloud - Obbligo di fattura elettronica per i forfettari",
                            "https://www.fattureincloud.it/guida-fatturazione-elettronica-forfettario/obbligo-fattura-elettronica/",
                            "guide"),
    "eu_oss": Source("European Commission - VAT One Stop Shop (OSS) portal",
                     "https://vat-one-stop-shop.ec.europa.eu/index_en", "official"),
    # ---------------------------------------------------- Italy: startup status, funding
    "startup_193": Source("Startup innovativa 2026: requisiti e cosa cambia con la Legge 193/2024",
                          "https://www.gmolinari.com/startup-innovativa-2026-requisiti-agevolazioni/", "guide"),
    "pmi_startup": Source("PMI.it - Startup innovativa: definizione, requisiti e novita 2026",
                          "https://www.pmi.it/economia/finanziamenti/esperto/146366/start-up-innovativa-requisiti.html", "guide"),
    "mimit_deminimis": Source("MIMIT - Incentivo fiscale in de minimis all'investimento in startup innovative",
                              "https://www.mimit.gov.it/it/impresa/competitivita-e-nuove-imprese/start-up-innovative/incentivi-de-minimis",
                              "official"),
    "bonus30": Source("Bonus startup innovative al 30% fino al 2031 (PartitaIVA.it)",
                      "https://www.partitaiva.it/bonus-startup-innovative-detrazione-30/", "guide"),
    "mimit_smartstart": Source("MIMIT - Smart&Start Italia",
                               "https://www.mimit.gov.it/it/incentivi/sostegno-alle-startup-innovative-smart-start-italia", "official"),
    "smartstart_2026": Source("Smart&Start Italia 2026: cosa cambia con il nuovo decreto MIMIT (Money.it)",
                              "https://www.money.it/smart-start-italia-2026-decreto-mimit-cosa-cambia-startup", "guide"),
    "eic_accelerator": Source("European Innovation Council - EIC Accelerator",
                              "https://eic.ec.europa.eu/eic-funding-opportunities/eic-accelerator_en", "official"),
    "italian_safe": Source("Studio LAP - Il SAFE per le startup italiane",
                           "https://www.studiolap.it/il-safe-per-le-startup-italiane/", "guide"),
    "italian_safe_dojo": Source("Silicon Valley Dojo - Con che strumento raccogliere i primi round in Italia?",
                                "https://siliconvalleydojo.substack.com/p/con-che-strumento-raccogliere-i-primi", "guide"),
    "italy_vc_2025": Source("Startupbusiness - Venture capital in Italy: EUR 1.735 billion invested in 2025",
                            "https://www.startupbusiness.it/en/venture-capital-in-italy-e1-735-billion-invested-in-2025/149210/", "report"),
    "europe_preseed": Source("Equidam - How much to raise at pre-seed? 2026 data by region",
                             "https://www.equidam.com/fundraising-strategy-how-much-and-when-to-raise/", "report"),
    "carta_solo": Source("Carta - Solo Founders Report 2025", "https://carta.com/data/solo-founders-report/", "report"),
    # ---------------------------------------------------- EU law
    "ai_act_omnibus": Source("Orrick - EU AI Act update: Digital Omnibus finalizes 8 compliance changes (July 2026)",
                             "https://www.orrick.com/en/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes",
                             "guide"),
    "gdpr_text": Source("EUR-Lex - General Data Protection Regulation (EU) 2016/679",
                        "https://eur-lex.europa.eu/eli/reg/2016/679/oj", "official"),
    # ---------------------------------------------------- agentic AI
    "anthropic_agents": Source("Anthropic - Building effective agents (Dec 2024)",
                               "https://www.anthropic.com/engineering/building-effective-agents", "official"),
    "anthropic_context": Source("Anthropic - Effective context engineering for AI agents (Sep 2025)",
                                "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", "official"),
    "claude_code_features": Source("Claude Code docs - Skills, subagents, hooks and plugins in the Agent SDK",
                                   "https://code.claude.com/docs/en/agent-sdk/claude-code-features", "official"),
    "aaif": Source("Linux Foundation - Formation of the Agentic AI Foundation (MCP, AGENTS.md, goose), Dec 2025",
                   "https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation",
                   "official"),
    "metr_2025": Source("METR - Measuring the impact of early-2025 AI on experienced open-source developers",
                        "https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/", "official"),
    "metr_2026": Source("METR - Uplift study update (Feb 2026)", "https://metr.org/blog/2026-02-24-uplift-update/", "official"),
    "dora_2025": Source("DORA - 2025 State of AI-assisted Software Development", "https://dora.dev/dora-report-2025/", "report"),
    "spec_kit": Source("GitHub - Spec Kit (spec-driven development toolkit)", "https://github.github.com/spec-kit/", "official"),
    "owasp_llm_2026": Source("OWASP GenAI Security Project - 2026 Top 10 for LLM Applications",
                             "https://genai.owasp.org/2026/09/01/owasp-genai-security-project-unveils-2026-top-10-for-llm-applications-new-agent-control-standard-and-sponsors-as-community-tops-30000-members/",
                             "official"),
    "owasp_agentic": Source("OWASP - Top 10 for Agentic Applications (2026)",
                            "https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/", "official"),
    "veracode_2025": Source("Veracode - 2025 GenAI Code Security Report",
                            "https://www.veracode.com/resources/genai-code-security-report/", "report"),
    "worktrees": Source("Augment Code - Git worktrees for parallel AI agent execution",
                        "https://www.augmentcode.com/guides/git-worktrees-parallel-ai-agent-execution", "guide"),
    # ---------------------------------------------------- growth & metrics benchmarks
    "churn_b2b": Source("Optifai - B2B SaaS churn rate benchmarks (939 companies, by segment and ACV)",
                        "https://optif.ai/learn/questions/b2b-saas-churn-rate-benchmark/", "report"),
    "churn_revmine": Source("Revmine - SaaS churn rate benchmarks (500+ companies)",
                            "https://revmine.ai/blog/churn-benchmarks/", "report"),
    "nrr_bench": Source("Unbuilt Lab - SaaS churn and NRR benchmarks by segment",
                        "https://unbuiltlab.com/learn/benchmarks/saas-churn-benchmarks", "guide"),
    "revenuecat_2026": Source("RevenueCat - State of Subscription Apps 2026: trends and benchmarks",
                              "https://www.revenuecat.com/blog/growth/subscription-app-trends-benchmarks-2026", "report"),
    "chartmogul_conv": Source("ChartMogul - The SaaS Conversion Report (Jan 2026)",
                              "https://chartmogul.com/reports/saas-conversion-report/", "report"),
    "trial_bench": Source("First Page Sage - SaaS free trial conversion rate benchmarks (2025)",
                          "https://firstpagesage.com/seo-blog/saas-free-trial-conversion-rate-benchmarks/", "guide"),
    "payback_bench": Source("Aleph / Benchmarkit - CAC payback period in SaaS (2026)",
                            "https://www.getaleph.com/answers/cac-payback-period-saas-2026", "report"),
    "payback_segments": Source("Optifai - CAC payback period benchmark by segment",
                               "https://optif.ai/learn/questions/cac-payback-period-benchmark/", "report"),
    "ai_margins": Source("Offset Partners - AI startup gross margin benchmarks (summarising ICONIQ and Bessemer)",
                         "https://www.offsetpartners.io/resources/ai-startup-gross-margin-benchmarks", "guide"),
    "sales_cycle": Source("Optifai - Sales cycle length benchmark", "https://optif.ai/learn/questions/sales-cycle-length-benchmark/",
                          "report"),
    "cold_email": Source("Belkins - B2B cold email response rates (2026 study)",
                         "https://belkins.io/blog/cold-email-response-rates", "report"),
}


def cite(ids) -> list[Source]:
    return [SOURCES[i] for i in ids]
