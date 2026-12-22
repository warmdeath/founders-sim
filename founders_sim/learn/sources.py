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
    # ------------------------------------------------- the course: git and GitHub
    "git_objects_book": Source("Pro Git, chapter 10.2 - Git Internals: Git Objects",
                               "https://git-scm.com/book/en/v2/Git-Internals-Git-Objects", "official"),
    "github_email": Source("GitHub Docs - Setting your commit email address",
                           "https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/"
                           "managing-email-preferences/setting-your-commit-email-address", "official"),
    "github_auth": Source("GitHub Docs - Caching your GitHub credentials in Git",
                          "https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git", "official"),
    "github_add_code": Source("GitHub Docs - Adding locally hosted code to GitHub",
                              "https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/"
                              "adding-locally-hosted-code-to-github", "official"),
    "github_revert": Source("GitHub Docs - Reverting a pull request",
                            "https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/reverting-a-pull-request", "official"),
    "github_secrets": Source("GitHub Docs - Removing sensitive data from a repository",
                             "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/"
                             "removing-sensitive-data-from-a-repository", "official"),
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
    # ---------------------------------------------------- the learner's own computer (library, shelf t1)
    "wsl_files": Source("Microsoft Learn - Working across Windows and Linux file systems", "https://learn.microsoft.com/en-us/windows/wsl/filesystems", "official"),
    "wsl_idle": Source("Microsoft Learn - WSL settings (instanceIdleTimeout: when Ubuntu is switched off)",
                       "https://learn.microsoft.com/en-us/windows/wsl/wsl-config", "official"),
    "vscode_wsl": Source("VS Code docs - Developing in WSL", "https://code.visualstudio.com/docs/remote/wsl", "official"),
    "vscode_mac": Source("VS Code docs - Visual Studio Code on macOS", "https://code.visualstudio.com/docs/setup/mac", "official"),
    "brew_install": Source("Homebrew docs - Installation", "https://docs.brew.sh/Installation", "official"),
    "brew_tiers": Source("Homebrew docs - Support tiers (Intel and older macOS)", "https://docs.brew.sh/Support-Tiers", "official"),
    "macports": Source("MacPorts - Download and installation", "https://www.macports.org/install.php", "official"),
    "icloud_desktop": Source("Apple Support - Add your Desktop and Documents files to iCloud Drive", "https://support.apple.com/en-us/109344", "official"),
    "zsh_comments": Source("zsh manual - Options (INTERACTIVE_COMMENTS)", "https://zsh.sourceforge.io/Doc/Release/Options.html", "official"),
    "tmux_start": Source("tmux wiki - Getting started", "https://github.com/tmux/tmux/wiki/Getting-Started", "official"),
    "cc_web_start": Source("Claude Code docs - Get started in the cloud (GitHub, modes, reviewing)", "https://code.claude.com/docs/en/web-quickstart", "official"),
    "cc_web": Source("Claude Code docs - Use Claude Code in the cloud", "https://code.claude.com/docs/en/claude-code-on-the-web", "official"),
    "cc_cloud_env": Source("Claude Code docs - Cloud environments (what a session takes from your repository)", "https://code.claude.com/docs/en/cloud-environments", "official"),
    "cc_modes": Source("Claude Code docs - Permission modes", "https://code.claude.com/docs/en/permission-modes", "official"),
    "cc_skills": Source("Claude Code docs - Extend Claude with skills", "https://code.claude.com/docs/en/skills", "official"),
    "cc_routines": Source("Claude Code docs - Automate work with scheduled tasks", "https://code.claude.com/docs/en/routines", "official"),
    "cc_quickstart": Source("Claude Code docs - Quickstart (install, account, first session)", "https://code.claude.com/docs/en/quickstart", "official"),
    "cc_memory": Source("Claude Code docs - How Claude remembers your project (CLAUDE.md)", "https://code.claude.com/docs/en/memory", "official"),
    "cc_best": Source("Claude Code docs - Best practices", "https://code.claude.com/docs/en/best-practices", "official"),
    "cc_permissions": Source("Claude Code docs - Configure permissions", "https://code.claude.com/docs/en/permissions", "official"),
    "cc_hooks": Source("Claude Code docs - Automate actions with hooks", "https://code.claude.com/docs/en/hooks-guide", "official"),
    "cc_worktrees": Source("Claude Code docs - Run parallel sessions with worktrees", "https://code.claude.com/docs/en/worktrees", "official"),
    "cc_costs": Source("Claude Code docs - Manage costs effectively", "https://code.claude.com/docs/en/costs", "official"),
    "agent_wipe": Source("Tom's Hardware - AI coding agent deletes a company's database and backups in 9 seconds (April 2026)",
                         "https://www.tomshardware.com/tech-industry/artificial-intelligence/claude-powered-ai-coding-agent-deletes-entire-company-database-in-9-seconds-backups-zapped-after-cursor-tool-powered-by-anthropics-claude-goes-rogue",
                         "report"),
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
    # ---- added in the fundamentals re-check (December 2026)
    "srl_capital": Source("Camera di Commercio di Bologna - SRL a confronto (ordinary, from EUR 1, simplified)",
                          "https://www.bo.camcom.gov.it/sites/default/files/registro-imprese-e-albi/formeparticolaridimprese/srl/srl-a-confronto.pdf",
                          "official"),
    "mimit_startup": Source("MIMIT - Start-up innovative (rules after Law 193/2024)",
                            "https://www.mimit.gov.it/it/impresa/competitivita-e-nuove-imprese/start-up-innovative", "official"),
    "bonus30_eu": Source("Assolombarda - EU approves extending the 30% startup investment incentive to 2031 (Dec 2026)",
                         "https://www.assolombarda.it/servizi/fisco/informazioni/startup-e-pmi-innovative-via-libera-ue-alla-proroga-dellincentivo-al-30-fino-al-2031",
                         "guide"),
    "deminimis_2026": Source("PensioniEFisco - Startup innovative: 65% deduction and EUR 300k de minimis cap (decree of 23 July 2026)",
                             "https://www.pensioniefisco.it/start-up-innovative-detrazione-irpef-65-per-cento-de-minimis-300mila-decreto-23-luglio-2026",
                             "guide"),
    "inps_gs_2026": Source("INPS - Gestione separata: contribution rates for 2026",
                           "https://www.inps.it/it/it/inps-comunica/notizie/dettaglio-news-page.news.2026.02.gestione-separata-le-aliquote-contributive-per-il-2026.html",
                           "official"),
    "forfettario_vat": Source("PMI.it - Invoices on the flat-rate regime: no VAT, stamp duty, INPS",
                              "https://www.pmi.it/professioni/regole-e-compensi/492391/fattura-regime-forfettario.html", "guide"),
    "eu_vat_services": Source("Your Europe - Cross-border VAT (B2B services: reverse charge)",
                              "https://europa.eu/youreurope/business/taxation/vat/cross-border-vat/index_en.htm", "official"),
    "dora_blog_2025": Source("Google - How are developers using AI? Inside our 2025 DORA report",
                             "https://blog.google/technology/developers/dora-report-2025/", "report"),
    "ai_act_gd": Source("Gibson Dunn - EU AI Act Omnibus agreement: postponed high-risk deadlines and other key changes",
                        "https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/",
                        "guide"),
}


def cite(ids) -> list[Source]:
    return [SOURCES[i] for i in ids]
