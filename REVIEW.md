# REVIEW — how Founder's Sim is built

Written at the end of the build and updated after the second pass (a full playtest of two runs, a
curriculum audit and a README check). `SPEC.md` is the brief; this file records how it was met, what was
decided along the way, and what is knowingly simplified. `PLAYTEST.md` lists every problem the playtest
found and what was done about each.

## 1. Architecture overview

The program is four layers, each knowing only about the ones below it:

```
app.py            the main loop: read a line → run it → react → (weekly) autosave
  │
shell/            a small bash: parser → interpreter → commands           (knows nothing about startups)
  │
game/  learn/     the simulation and the curriculum                       (know nothing about terminals)
  │
vfs.py  ui/io.py  the virtual filesystem and the screen
```

**One command, end to end.** You type `grep -c FAIL agents/runs/run_001/tests.log | wc -l`:

1. `app.play()` reads the line with prompt_toolkit (history, Tab completion, suggestions).
2. `shell/parser.py` turns the text into a tree: a pipeline of two simple commands.
3. `shell/interpreter.py` expands words (variables, `*` globs, `$(...)`), runs `grep` with its output
   captured, and feeds that text to `wc` as stdin. Redirections (`>`, `>>`, `2>`) are applied here.
4. `shell/coreutils.py` holds `cmd_grep` and `cmd_wc`. They read the **virtual** filesystem (`vfs.py`) and
   print exactly what the real tools would print.
5. Back in `app.play()`, `Session.after_line()` notices you used a pipe and `grep` for the first time,
   unlocks those two shell lessons in the Notebook, and checks whether a tutorial mission is now complete.

**One game action.** `agent run product/specs/offline.md` is a function in `game/commands.py` that parses
flags and calls `agents.start_run()`. That function scores the spec, works out how many work points the
agents get done, charges compute for that work and your supervision hours, rolls the outcome with the
game's seeded random generator, stores an `AgentRun` in the state, asks `files.py` to
write `report.md`, `tests.log` and `diff.patch` into the virtual filesystem, and calls `s.learn("agent")`
so the concept is explained the first time. Concept panels are queued and printed after the command's own
output (`Session.show_later` / `flush_learning`), never more than two per command.

**One week.** `next` calls `engine.advance_week()`: signups and churn, revenue and costs, incidents, the
pipeline, then `funding.weekly()` (term sheets, loan offers, due diligence) and `events.weekly()` (mentor
mail, the new-customer-segment moment, random world events, shell challenges). After the report,
`situations.weekly_terms()` teaches up to two terms whose situation has arisen and the mentor asks one or
two practice questions.

**State.** Everything about a run is in `game/state.py` as plain dataclasses, which is why the whole game
saves to one JSON file. Files in the virtual filesystem are a *view* of that state (`files.sync()` rewrites
them), except files you create yourself — your specs are real input to the game.

**Two memories.** `Game` (one run, saved in `save.json`) and `Profile` (you, across all runs, saved in
`profile.json`). The profile records for every term whether you have seen it, used or answered it
correctly, or got it wrong; it drives the glossary, the weekly questions, the debrief, and what the next
run steers you toward.

**Testing.** `ui/io.py` has two implementations: `TerminalIO` (rich + prompt_toolkit) and `ScriptedIO`
(answers from a list, output into a buffer). Because game code only ever talks to an `IO`, tests drive the
real game through the real shell with no terminal. `tests/helpers.py` also contains a `Bot` that plays
entire runs by issuing shell commands; it was used to balance the game and guards it in the test suite.

## 2. Files a beginner should read first

In this order — each is short enough to read in one sitting and builds on the previous one:

1. `founders_sim/vfs.py` — a filesystem as a tree of Python objects. Classes, dicts, recursion.
2. `founders_sim/learn/terms.py` — pure data. See how a curriculum is just an ordered list.
3. `founders_sim/game/state.py` — dataclasses: the shape of the whole game on one page.
4. `founders_sim/game/engine.py` — the real formulas (MRR, burn, runway, LTV, CAC) as ten-line functions,
   and `advance_week()`, which is the entire simulation loop.
5. `founders_sim/game/agents.py` — how "spec quality → bugs" is modelled; every number is commented.
6. `founders_sim/shell/coreutils.py` — pick one command (`cmd_wc` is the smallest interesting one) and
   compare it with `man wc` in a real terminal.
7. `founders_sim/shell/parser.py` then `interpreter.py` — harder: how a shell understands a line.
8. `founders_sim/app.py` — how the pieces are wired together.
9. `tests/test_game.py` — tests read like a specification of the rules.

## 3. Decisions made (the brief said: decide, don't ask)

| Decision | Why |
|---|---|
| **Hours, cash and energy are the three budgets.** Reading and writing files is free; game actions cost hours; agents cost compute dollars. | Mirrors reality: looking is cheap, doing is not. It also means bash practice is never punished. |
| **Energy and morale are one stat.** | The brief lists "energy/morale" as one resource; two meters added bookkeeping without new decisions. |
| **Specs are real text files the player writes**, scored on structure (goal, context pointing at real files, 3–5 tasks, acceptance tests, out of scope, link to customer evidence). | The single most transferable agentic skill is writing the brief. The scorer can't judge meaning, but it rewards exactly the structure real agents need. |
| **An agent's report can lie; the files don't.** `report.md` is the agent's claim, `tests.log` and `diff.patch` are evidence. | "Trust but verify" becomes a `grep` you actually run. |
| **Interviews reveal hidden features and which idea has real pain; both are hidden numbers.** Building unrequested features wastes money and adds debt. | Makes "talk to customers" mechanically true rather than a slogan. |
| **Four scenarios on one engine** (B2C subscription, B2B SaaS, usage-priced AI API, marketplace), differing by parameters and content. | Different business models, one codebase a beginner can still read. |
| **Run 1 is always the B2C scenario with tutorial missions**; later runs let you choose, with a recommendation. | A guided, forgiving first run; real choice afterwards. |
| **Difficulty = run number (1–5):** less starting cash, tighter answer tolerance, tougher investors and terms, more and worse events, a more crowded market, fewer mentor hints, full win targets from run 3. | The brief's "later runs remove hand-holding and raise the stakes". |
| **Steering:** the debrief picks two topics you have never done (debt, B2B, priced round, acquisition, advanced agents...), rotates them, recommends a scenario, and the next run gives a mentor brief plus a small head start per topic and makes matching events likelier. | Deliberate practice instead of repeating the path you already know. |
| **Terms unlock from situations**, three ways: an action (`s.learn` in game code), reading a file (`FILE_TERMS`), or the company reaching a state (`learn/situations.py`, max two per week). Never more than two full panels per command; extra terms become one-line notes. A test proves every term is reachable. | "Unlocked when the matching situation arises, never as a wall of definitions." |
| **Mastery = used or answered correctly twice (and more often right than wrong).** Sources: investor/banker questions, a weekly question from your mentor (two from run 2), `quiz`, and applying a concept correctly (e.g. negotiating away a participating preference). | Seeing a definition is not knowing it. A simulated learner masters 155 of 191 terms in 6 runs. |
| **Wrong answers have consequences where a real person is listening**: investors lose interest, a loan officer can reject you. Mentor questions only affect your record. | Stakes where they're real, safe practice elsewhere. |
| **Win = first of: 8 profitable weeks above an MRR target, a priced round above a size target, an acquisition paying you enough.** After the first win you may keep playing. | Three genuinely different paths; SAFEs alone don't count as "a successful raise" because nothing was priced. |
| **Real files only in `~/.founders_sim/`** (profile, save, history). | "Sandboxed", but a persistent profile and persistent history have to live somewhere. |
| **`nano` is a multi-line prompt**, not a nano clone. | Editing specs needs an editor; emulating nano's UI teaches little. Real nano's keys are in `man nano`. |
| **Game files are read-only (`r--r--r--`), yours are not.** | A small, natural permissions lesson; `ls -l` shows the difference. |
| **Italy and the EU first, in euro** (third pass): company setup (Partita IVA, SRL/SRLS, startup innovativa), VAT/OSS, e-invoicing, GDPR, the EU AI Act, Italian funding (Italian SAFE, investor tax incentives, Smart&Start, EIC) and taxes (IRES/IRAP, INPS). US venture vocabulary (SAFE, Delaware-style terms) stays, with notes on how it maps to Italy. | The player is an Italian solo founder; most VC vocabulary is American, but the paperwork, taxes and public money they will meet are Italian and European. |
| **Every notebook entry says how long it stays true** (fundamentals re-check, December 2026): `LASTS:` is *principle* (true in any year and country - most entries), *current practice* (`~`: AGENTS.md, MCP, skills, hooks, worktrees, SAFEs - the problem is permanent, the tools change) or *law & numbers* (`§`: Italian tax, company law, grants, the AI Act; always sourced and dated). Principles with researched benchmarks say that the numbers are a dated snapshot. | The learner should know which parts are bedrock to learn once and which are a snapshot to re-check - "grammar vs. weather report". `research.SHELF` holds the classification; a test requires every law entry to have sources and a checked date. |
| **Game commands live beside bash commands and obey pipes and redirects.** | `metrics | grep -i runway` should just work; one mental model. |

**Decisions added in the second pass** (details and the problems behind them in `PLAYTEST.md`):

| Decision | Why |
|---|---|
| **An agent run does a large chunk of work** (up to 22 work points per fast agent, 34 per smart one), **compute is billed per work point** and your supervision hours scale with the size of the job. | Four identical runs per feature taught nothing after the first. Billing by work done mirrors token billing. |
| **Win targets are shown everywhere:** intro screen, a row in `status`, and a `goals` command. | In the playtest a priced round silently fell short of the "successful raise" target - a dead end the player couldn't see. |
| **`growth` explains the funnel and churn in words** (signups by channel, price vs. what it is worth, churn drivers, biggest lever). | Numbers alone didn't tell a first-time player what to do about 24% churn. |
| **A second customer segment appears mid-game** once the product fits and earns. | Weeks 15-35 were mostly `next`. The segment adds interviews, hidden needs and a market-widening decision - how real companies grow. |
| **From run 2 the idea list is shuffled and `idea` stops counting the evidence for you**; you count it with `grep -l ... \| wc -l`. | Run 1 holds your hand; later runs make reading the notes - and using the shell - the way to decide. |
| **Business buyers ask questions built from the deal** (ACV, pilot criteria, payment terms, gross margin). | The brief asks that customers, not only investors, use the vocabulary. |
| **An acquihire is never a win**, and is priced as the value of the team. | It was priced above the business and counted as a win. |
| **A real `sed`** (s///, d, p, addresses, `-i`, `-n`, `-E`) **and `spec new --from`**, with copy detection in `spec check`. | Writing every spec from scratch was the main tedium; `sed -i` is also how agents make small edits. |
| **Some entries get a "Go deeper" section** (benchmarks, common mistakes, practice), shown in the Notebook but not in the pop-up. Practice questions vary: recognise the definition, explain why it matters, spot it in your company. | "Know in depth" without turning pop-ups into walls of text. |
| **The game states its own simplifications** in `notebook/000_what_is_simplified.md`, linked from the first email. | The brief asks to state what is simplified; REVIEW.md is not something a player reads. |
| **Optional save sync through a private git repo** (`sync.py`, `--sync-setup URL`): pull when the game starts, commit + push on `save`, `quit` and at the end of a run; on a conflict the player chooses and the other copy is backed up. | Lets one player continue the same run on a desktop and a laptop, with no server to run. It uses real git, which the game already teaches. Shell history is not synced, because it changes on every command and would conflict all the time. |
| **Researched entries cite their sources and the month they were checked** (`learn/sources.py`, `learn/research.py`): 45 sources graded official / report / guide; 46 entries carry them, including current benchmarks (churn, conversion, CAC payback, NRR, AI gross margins), agentic-AI evidence (METR, DORA, Veracode, OWASP) and Italian rules. Where sources disagree the text says so. | Rules and benchmarks change every year; a learner must be able to check a claim and see how old it is. `map sources` lists them all. |
| **The Founder's map** (`learn/founder_map.py`, `map` command, top of the web Learn tab): seven real-world phases of a solo founder's journey, each with the work, typical time and numbers, Italian/EU steps, how startup, agents and terminal meet, the classic mistake, and the game commands that practise it - with "you are here" from the run. | The game teaches pieces; the map shows how they fit together in real life, so each mechanic has a place in the whole workflow. |
| **Three labelled subjects inside one game** (`learn/subjects.py`): TERMINAL, AGENTS, STARTUP on pop-ups, missions, `help`, `tutor`, `glossary`, the notebook, the debrief and the web UI, each with its own progress bar. | Founders use all three at once, so the subjects stay mixed in play; the label says which skill you are training, and the bars show which one lags behind. |
| **Game commands say they are game commands**: they live in `/opt/founders-sim/bin`, and their man page ends with what you would do in real life. | `pitch` looked exactly like `grep`; a beginner would have tried it on a real computer. Real commands keep their authentic output. |
| **Three agent challenges** (a vague spec, a false report, a dangerous permission request) next to the ten shell ones. | Agent skills had quizzes but no hands-on drill. They use separate practice files, so they never affect the company. |
| **A browser UI (`--web`) with one company in four workspaces** (Company, Agents, Terminal, Learn), instead of three separate apps. | The game teaches through the links between startup, agents and shell (an investor's question is hard because of churn you caused by skipping review; the term sheet is a file you read). Separate apps would cut those links; practice pages per topic sit in Learn. |
| **Every web button sends a real shell command and shows it**; the server runs the existing engine (stdlib HTTP, no new dependencies). | One rulebook and one save for both front ends, and the terminal keeps teaching while you click. Questions the game asks mid-command are bridged by pausing a worker thread until the browser answers. |

## 4. Known simplifications (what is not like reality)

**Economy**
- Customers are a number (with decimals), not individuals; one blended churn rate; revenue is collected
  weekly; one price for everyone. No taxes, depreciation or VAT in the simulation (they are taught in the
  notebook and the map, not simulated). No annual plans (except one event). There is no simulated company
  formation: the SRL, Partita IVA and e-invoicing steps are explained, not played.
- "Fit" is a single score from hidden feature weights; real product-market fit is not one number.
- CAC is blended (all marketing spend / all new customers over four weeks).
- The valuation shown is a formula (story early, ARR × multiple later). Real valuations are negotiated.
- Marketplace: only the demand side is simulated; supply appears through features (vetting, tutor tools).
- Usage pricing: "price" is the average monthly bill per customer.

**Agents**
- A run finishes instantly; real agent work takes minutes to hours and you can watch it.
- Spec scoring checks structure, not meaning. A well-structured bad idea scores well.
- Bugs are counts with a type; review "finds and fixes" in one step; model tiers are just two.
- Upgrades are one-time purchases; in reality tests and memory files need continuous care.

**Funding**
- SAFEs convert at `min(cap ÷ pre-round shares, discounted round price)` — closer to the older pre-money
  SAFE. Today's standard post-money SAFE is computed slightly differently.
- The option pool is sized as a percentage of pre-round shares.
- One investor per round (no syndicates, no pro-rata participation), no legal fees, closing is instant.
  Anti-dilution, pro-rata rights and protective provisions are taught, not simulated.
- Liquidation waterfall: debt → preferences → pro-rata, with non-participating holders choosing the better
  of preference or conversion. No seniority stacks, caps on participation, or dividends.
- Vesting is tracked for hires but not for the founder. Warrants are issued as plain shares.
- Loans: fixed-rate amortization; the covenant is a single minimum-cash rule; default = game over.
- Acquisition: one buyer, a three-week diligence, all cash, no earn-out mechanics (the term is taught).

**Shell**
- Implemented: quoting, variables, `$(...)`, globs, pipes, `> >> < 2> 2>> 2>&1 &>`, `/dev/null`, `; && ||`,
  aliases, history (`!!`, `!n`), scripts with `$1..$9`, `for` and `if`, `test`/`[`, and `sed` (s, d, p).
- Not implemented: job control (`&`, `fg`), `while`/`case`/functions, here-documents, arithmetic `$((..))`,
  brace expansion, `awk`, signals. Unknown tools give a hint instead.
- `less` pages with Enter/q; `nano` is a simple editor; `date` shows the game's date; there is one user.
- stdout and stderr of a pipeline stage are collected and passed on when the stage ends (not streamed).

## 5. The curriculum, in order

### Vocabulary (215 terms)

Each term has: a plain definition, why it matters, an example filled with your company's numbers, and
related terms; 69 key terms also have a "Go deeper" section and 46 cite sources with a checked date. Every entry also says how long it stays true (LASTS: principle, current practice, or law & numbers). Within a stage, terms are listed in teaching order; a term's prerequisites always come
earlier (enforced by a test). Source: `founders_sim/learn/terms.py`.

**Stage 1 — Foundations: problems, customers, money in and out** (29 terms)

Startup → Founder → Problem (customer pain) → Customer interview → Hidden need (customer insight) → Willingness to pay (WTP) → Validation → Problem/solution fit → MVP (minimum viable product) → Iteration → Pivot → Sunk cost (and the sunk-cost fallacy) → Revenue → Pricing → Costs (expenses) → Profit → Cash → Burn rate → Runway → Bootstrapping → Ramen profitable → Burnout → Opportunity cost → Partita IVA and the flat-rate regime (regime forfettario) → SRL and SRLS (the Italian limited company) → Startup innovativa (Italy's innovative-startup status) → IVA / VAT (and selling across the EU) → Electronic invoicing (fatturazione elettronica, SDI) → GDPR (EU data protection)

**Stage 2 — Building with AI agents** (45 terms)

LLM (large language model) → AI agent (coding agent) → Tool use (function calling) → Agentic loop → Prompt → System prompt → Spec (specification) → Context (and context window) → Context engineering → RAG (retrieval-augmented generation) → Token → Compute budget → Model tier (fast vs. smart) → Task decomposition → Acceptance criteria → Spec-driven development → Hallucination → Non-determinism (same prompt, different result) → Review (code review) → Human in the loop → Bug → Automated tests → Merge (ship) → Version control (git) → Technical debt → Refactoring → Incident → Plan mode (plan before code) → Project memory file (AGENTS.md / CLAUDE.md) → Skills and plugins (packaged know-how for agents) → Parallel agents → Isolated workspaces (git worktrees) → Coordination cost → Subagents (orchestration) → CI (continuous integration) → Regression → Evals (evaluation suite) → Fine-tuning → Guardrails (sandbox and permissions) → Hooks (automatic guardrails) → Prompt injection → Security of AI-written code → MCP (Model Context Protocol) → What AI really does to developer productivity → EU AI Act

**Stage 3 — Growth and unit economics** (31 terms)

Customer vs. user → Subscription (recurring revenue) → MRR (monthly recurring revenue) → ARR (annual recurring revenue) → Growth rate (MoM) → KPI and north-star metric → Benchmarks (what 'good' looks like) → Churn → Retention → ARPU (average revenue per user) → COGS (cost of goods sold) → Gross margin → CAC (customer acquisition cost) → LTV (customer lifetime value) → LTV:CAC ratio → CAC payback period → Unit economics → Product-market fit (PMF) → Premature scaling → Conversion rate → A/B test (experiment) → Freemium → Free trial vs. freemium (conversion benchmarks) → Funnel → Word of mouth (virality) → Cohort → Net revenue retention (NRR) → Expansion revenue → Default alive / default dead → Break-even → Fixed vs. variable costs

**Stage 4 — Go-to-market, markets and competition** (29 terms)

B2C (business-to-consumer) → B2B (business-to-business) → SaaS (software as a service) → ICP (ideal customer profile) → Market segment → TAM (total addressable market) → SAM (serviceable addressable market) → SOM (serviceable obtainable market) → Go-to-market (GTM) → Acquisition channel → Launch → Positioning → Value proposition → Competitor → Moat (defensibility) → Network effects → Switching costs → Sales cycle → Sales pipeline → ACV (annual contract value) → Enterprise sales → Champion → Pilot (proof of concept) → Procurement → Payment terms (net-30) and accounts receivable → Usage-based pricing → Marketplace → GMV (gross merchandise value) → Take rate

**Stage 5 — Fundraising and ownership** (48 terms)

Equity (shares) → Investor → Friends and family round → Angel investor → Tax incentives for startup investors (Italy) → Accelerator → Venture capital (VC) → LPs and GPs (how a VC fund works) → Power law (venture returns) → Funding stages (pre-seed, seed, Series A) → Funding round → Pitch → Pitch deck → Traction → The ask (use of funds) → Warm introduction → Due diligence → Valuation → Pre-money valuation → Post-money valuation → Dilution → Cap table (capitalization table) → SAFE (simple agreement for future equity) → SAFE in Italy (Italian SAFE, versamento in conto futuro aumento di capitale, SFP) → Valuation cap → Discount (SAFE / note) → Convertible note → Priced round → SAFE conversion → Term sheet → Lead investor → Negotiating leverage (competing offers) → Liquidation preference → Preferred vs. common stock → Participating preferred → Option pool (ESOP) → Fully diluted shares → Vesting → Cliff → Board of directors (board seat) → Pro-rata rights → Burn multiple → Down round → Anti-dilution protection → Bridge round → Demo day → Strategic investor (corporate VC) → Non-dilutive funding: grants and subsidised loans

**Stage 6 — Corporate finance, debt and exits** (33 terms)

Income statement (P&L) → EBITDA / operating profit → Depreciation and amortisation → Net income (the bottom line) → Company taxes in Italy (IRES, IRAP) and dividends → Paying yourself: salary, contributions (INPS) → Cash flow → Balance sheet → Working capital → Deferred revenue → Debt financing → Principal → Interest and APR → Amortization (loan repayment schedule) → Collateral → Personal guarantee → Limited liability → Covenant → Debt service coverage (DSCR) → Revenue-based financing (RBF) → Venture debt → Warrant → Revenue multiple → DCF (discounted cash flow) → Exit → Acquisition (M&A) → LOI (letter of intent) → Acquihire → Liquidation waterfall → Earn-out → IPO (initial public offering) → Operating leverage → Control

### Bash (38 lessons, plus 12 git lessons)

Each lesson has an explanation, examples, a tip for working with coding agents, a suggested command to
try, and (for commands) a `man` page. Lessons unlock the first time you use the command successfully;
`tutor` suggests the next one in order. Source: `founders_sim/learn/bash_lessons.py`.

1. **Finding your way: pwd, ls, cd, cat** — `pwd`, `ls`, `cd`, `cat`
2. **Looking closer: ls flags, paths, less, head, tail** — `ls_flags`, `paths`, `less`, `head`, `tail`
3. **Making and moving things: mkdir, touch, cp, mv, rm** — `mkdir`, `touch`, `cp`, `mv`, `rm`, `glob`
4. **Writing text: echo and redirection** — `echo`, `quoting`, `redirect`, `redirect_append`, `stderr`
5. **Combining commands: pipes, grep, wc, sort** — `pipe`, `exit_status`, `grep`, `wc`, `sort`, `uniq`, `cut`
6. **Finding and remembering: find, history, Tab, man** — `find`, `history`, `tab`, `up_arrow`, `man`
7. **Power tools: variables, permissions, scripts** — `variables`, `chmod`, `script`, `alias`, `xargs`, `sed`

Ten **shell challenges** (emails from your mentor, answered with `answer <id> <value>`) require combining
these: counting with `ls | wc -l`, `grep -il ... | wc -l`, `cat */tests.log | grep -c FAIL`,
`find ... | wc -l`, `sort -t, -k2 -n | tail -n 1`, `sort | uniq -c`, `mv` with globs, `cp`, an environment
variable, and writing an executable script. The game checks the real state of the virtual filesystem.

## 6. How the quality bar was checked

- **88 automated tests** (`python3 -m pytest`, ~5 s): real-bash behaviour and error messages (including
  `sed`, stderr redirection, `/dev/null`, exit status), sandboxing, curriculum integrity (complete, ordered,
  every term reachable, every generated question well-formed), metric formulas, spec scoring and copy
  detection, agent/review/merge rules, SAFE-conversion and priced-round share math, the liquidation
  waterfall, loan amortization, acquisition diligence, acquihires, the new-segment moment, buyer questions,
  every event, tutorial missions, challenges, save/load, two-computer save sync (including conflicts),
  the web backend (commands, mid-command questions, the editor, end of run, the HTTP API and its
  localhost/CSRF guards), and whole runs on every scenario.
- **The web UI was driven in headless Chromium**: a first session clicked end to end (interviews, spec
  editor, agent run, review, merge, next week, terminal with Tab completion, pitch questions in dialogs,
  `nano` in a dialog, debrief), no browser errors, no horizontal scroll at phone width.
- **A human-style playtest of two full runs** (see `PLAYTEST.md`): run 1 guided, run 2 at difficulty 2 with
  the profile carried over. 30+ problems found and fixed; the remaining open ones are listed there.
- **Simulated players** on every scenario and difficulty (6 seeds each):

  | | expert | decent | careless |
  |---|---|---|---|
  | difficulty 1 | wins, week ~20-27 | wins, week ~26-36 | always loses |
  | difficulty 3 | wins, week ~23-29 | wins, week ~37-46 | always loses |
  | difficulty 5 | wins, week ~32-37 | mostly wins, week ~48-67 | always loses |

- **Curriculum pace:** a simulated learner playing six runs (answering ~85% correctly) mastered 24 terms
  after run 1, 88 after run 3 and 170 of 215 after run 6 (79%). The remaining terms belong to paths that bot
  never takes (loans, acquisitions); the focus system steers a human toward them.
- **The README's Linux steps were executed as written** in a fresh clone and virtual environment, on
  Python 3.10 (Ubuntu 22.04's version) and 3.13; the game and all tests pass on both.
- **A real pseudo-terminal session** exercised Tab completion (including the menu), history recall, the
  editor, arrow-key choices and the Textual dashboard.

Not verified: the Windows-side steps (WSL install, Windows Terminal) could not be run here, so they are
written from Microsoft's documented procedure and common failure modes; and the 3-5 hour estimate is
derived from week counts, not from timing a human.

## 7. Five ideas for next features

1. **A co-founder path.** Start with (or recruit) a co-founder: equity split, founder vesting, shared hours,
   and the possibility of a break-up - the most common real reason startups die that the game omits.
2. **Real agents inside the game.** Optionally send the player's spec to a real model (Claude API) for
   feedback on its *meaning*, replacing the structural scorer, so spec-writing skill is judged for real.
3. **A real git layer.** Simulate `git status/add/commit/diff/log/branch` over the virtual filesystem, with
   agents working on branches and merges that can conflict - the next terminal skill after bash (the
   `version_control` term already introduces it).
4. **Cohorts and A/B tests.** Track signup cohorts individually and let the player run a real A/B price test
   on half of new signups, with results in CSV files to analyse with `cut`, `sort` and `grep` - turning
   two of the newest terms from explanations into mechanics.
5. **Board meetings and investor updates.** After a priced round: a monthly update to write (a file the
   game scores for honesty and clarity) and quarterly board meetings where decisions can be vetoed -
   teaching governance, reporting and control.

## 8. Fundamentals re-check (December 2026)

Every term, bash lesson, quiz question and map phase was read again against current sources. Corrected:

- **SRL capital**: an ordinary SRL can start from EUR 1 since 2013 (below EUR 10,000 paid in full, in cash, with a
  legal reserve); the text wrongly said EUR 10,000 was the minimum. An SRL has *quote*, not shares.
- **Flat-rate regime**: invoices carry no VAT and recover none; INPS contributions (26.07% gestione separata in 2026)
  usually cost more than the 5% tax; the 5% needs a genuinely new activity; EUR 100,000 means leaving at once.
- **VAT**: added the B2B reverse charge for EU business customers next to the OSS rule for consumers.
- **Investor tax incentives**: 65% de minimis (from 2025, EUR 100k cap, MIMIT request before investing) and the
  30% deduction, which lapsed on 1 January 2026 and was extended by the European Commission on 14 December 2026
  to 2031 (effective 17 June 2026).
- **Startup innovativa**: 3 years, extendable to 5 with growth conditions (MIMIT); the "at most five years old"
  wording was removed.
- **EU AI Act**: full timeline including the watermarking grace period to 2 December 2026.
- **DORA 2025**: "very few trust AI" replaced by the actual figures (about a quarter trust it a lot, ~30% little or
  not at all; throughput up, instability still up). OWASP: prompt injection #1 in 2025 and 2026, excessive agency #3 in 2026.
- **Pricing**: the rule "losing fewer than 1 in 5 customers raises revenue" only holds for a 25% rise; replaced by the
  general break-even X/(100+X). **Churn** now shows compounding (5%/month ≈ 46%/year). **Working capital** and
  **DSCR** got their standard definitions. **Interest** maps APR to Italy's TAN/TAEG. **Equity/option pool** explain
  SRL quote, work-for-equity and SFP.
- Remaining "dollar" wording replaced by euro; the bash loop example quotes `"$f"`; `sed -i` notes the macOS difference.
- **Added three evergreen fundamentals** that were missing: opportunity cost, sunk cost (taught on a pivot) and LLM
  non-determinism.

Still uncertain, and said so in the game: the maximum duration of startup-innovativa status (sources disagree),
details of the 2026 Smart&Start decree, and the exact Official Journal dates of the AI Act Omnibus.

## 9. Concept labs and videos (December 2026)

- **18 labs** in the browser (Learn > Concept lab), for ideas where movement shows the mechanism. Each asks for a guess
  first, then lets you play, then sets a challenge. The terminal has the same questions (`lab <name>`), without animation.
- **Labs don't count for mastery.** Solving one leaves a tick in that browser only; terms are still mastered by using
  them in the game. Otherwise clicking sliders would be a shortcut around the quizzes.
- **What is illustrative, and says so in the lab**: the VC fund odds, the "signal" percentage and sizes in the context
  jar, the success rate of a strict system prompt, and the toy language model (its temperature formula is real).
- **35 links** to other people's videos and tools. Every page was opened and its title and author checked; the videos
  were not watched from start to end. Khan Academy's own site and Carta block automated checks, so Khan videos are linked
  on YouTube and the Carta article was left out. One link is Italian and commercial (Fiscozen) and is labelled as such.
- 160 of 215 terms have a lab or a video. The rest are mostly definitions that a picture doesn't improve.

## The course and git (as first built; see "Two pillars" at the end for what changed)

The learner asked for "everything that makes a solo founder's workflow with today's AI tools work, nose to tail", as a course that is
half simulator, half real project. It first had nine stages: 1 the workbench, 2 git, 3 directing agents in a terminal
(all three are now library shelves t1-t3), and six planned ones.

Decisions:
- Git is a real implementation of the object model, not a set of canned answers: blob, tree and commit ids equal real git's. That makes
  the lesson "same content, same id, everywhere" checkable, and lets the game verify a mission on a laptop it cannot see.
- The product's code lives in `product/code`. Agent runs are branches, bugs are readable lines, a review is a commit. `merge` merges and
  releases; merging by hand with `git merge` does not release, which is the lesson.
- Missions are checked by one pasted line. 2.2 and 2.3 are computed; the others check the form and trust the learner.

Simplified: objects are not compressed; only the top .gitignore is read; no rebase, partial staging or network; renames show as
delete + add; a conflicting `git revert` changes nothing; `git diff` during a conflict is not the combined (`++`) form; the generated code
never runs; `fix` does not change it.

Ideas: let a bug count as fixed when the player repairs it by hand on the agent's branch.

### Stage 3: directing agents

- Six skills, each with a drill here and a mission on the laptop: memory file, plan, permission rules, hook, worktrees, clean context.
- Drills run what the learner writes. d3 tries the rules against eight requests (one of them unannounced), d4 runs the guard script with
  the same JSON a real agent tool pipes in. So "exit 1 does not block" is found by failing, not by reading.
- For this the simulated bash learned `exit N` in scripts, `>&2`, `!` and `$(cat)`; ten guard-script lines are compared with real bash.
- `git worktree add/list/remove/prune` is real too: about 40 steps are compared with real git.
- Simplified: d3 models the rule order (deny, ask, allow) and `*`, not everything Claude Code does (it also splits `a && b`, knows
  harmless commands, and has more modes). d6 ignores prompt caching and says so.
- Not tried end to end: the missions need a Claude login, so nobody has walked 3.1-3.7 with the real program yet. Checked: the flags
  against `claude --help` (2.1.354), the rest against the official docs, and every file to paste in real bash.

### Web bugs found while reviewing PR #3

Nine, all fixed with tests or a browser check: spec editor (blank after creating a spec, stale after terminal edits, agents run on the old
text, edits lost), text in [brackets] swallowed, a finished run that came back and counted twice, reload during a question locked the
player out, buttons failing after `cd`, old run's files in a new run, Tab and Up arrow never counted.

## The course works for any product (December 2026)

- **Asked once, late.** The course asks what you are building just before mission 2.5, the first one that needs it. The git
  basics before it work without an idea, and a question you can't answer yet is a reason to stop.
- **"No idea yet" is a real answer.** You practise with the exam planner and switch later with `course product change`. Finished
  missions stay finished; the game says which files in `~/my-product` to update.
- **The game asks, the learner writes.** Mission 2.5 gives a page of questions, not a generated spec: deciding is the skill.
  `grep -n '^?' SPEC.md` lists what is still open. The game does not judge the answers, because it never sees them.
- **What is stored**: name, audience and one sentence, in the learner profile (so also in the private sync repository, if set up).
- **Older profiles**: whoever had finished 2.5 got the planner's spec there, so they keep the planner and are not asked.

## The workbench, now library shelf t1 (December 2026)

- **It does not install a system.** Whoever can open `course t1.1` already has a working terminal, so installing is the README's job
  (it had no Mac part; now it does) and stage 1 puts tools within reach: keys, package manager, editor, shortcut, script, tmux.
- **Windows and Mac.** Mission 1.1 asks for `uname -sr`; from then on every mission shows only that computer's steps. Before that both
  are shown, with a label. A new computer: do 1.1 again. The profile stores one word (windows, mac or linux).
- **The # problem.** Our steps carry notes after `#`. In a Mac's zsh that is not a comment by default: `git log   # note` fails, and
  `git status   # note` quietly answers about other files. Mission 1.1 switches comments on; other missions point to it until it is done.
- **VS Code next to nano.** Reading what agents changed is the main work, and that needs old and new side by side.
- **The Homebrew line is not copied into the game.** The mission sends you to brew.sh: a line that downloads and runs a program should
  come from its own site, and ours could go out of date.
- **Nobody is sent back.** "Next" stays in the stage you reached; skipped missions come up again when the rest is done.
- **Checked**: the lines of 1.1, 1.5 and 1.6 run in real bash and real zsh (Linux builds of both) in a test; Ctrl+C and tmux were tried in
  a live terminal. **Not checked**: the installers (VS Code, Homebrew, python.org, Apple's tools) and anything on real Windows or a real
  Mac. The official pages could not be opened from the build machine; their content was read through web search, so walk these steps once.

## Two pillars (December 2026)

The learner asked whether the course was mostly dead weight: AI practices change almost daily, and the terminal took most of the room (50 of 51
shell lessons came before the first agent mission). What we decided together:

- **What was measured.** Of the 45 agent terms, 34 are lasting principles, 10 are current practice and 1 is law. So the ideas age well; the
  tools and buttons do not. Those moved to one page, `course current`, with one checked month. After three months it says it is old.
- **Library, not deletion.** Old stages 1-3 became shelves t1-t3 with the same text and tests. Old profiles get the `t` prefix once (`course_v`).
- **Nothing pushes the library**: no missions, tips, mentor challenges or pop-ups, except for six commands in `subjects.CORE_SHELL`.
- **Missions in the Claude app.** A cloud session has its own computer, so "run this and show me only its output" gives a proof without a terminal.
  The proof shows that a command ran. It does not show that the learner read the diff; the mission says why they should.
- **Only `deny` rules in mission 1.5**, because a cloud session ignores a repository's allow rules.
- **Mission 2.1 plants a mistake on purpose**: you learn to read a diff when you know there is something to find.
- **Tutorial**: 21 missions became 12. A save from the longer list looks up the first mission that isn't done (`missions.renumber`).
- **Not checked**: the app missions in a real Claude session.
