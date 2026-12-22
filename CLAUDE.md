# CLAUDE.md — project memory for coding agents

Start with `HANDOFF.md`: where the project stands, what comes next, and what does not belong in this repo.
Read `SPEC.md` (the original brief, saved verbatim) before changing behaviour. `REVIEW.md` records the
decisions made while building and the known simplifications. `PLAYTEST.md` lists the problems a full
playtest found, what was fixed, and what is still open - check it before changing balance or UX.

## Goal

**Built for one person, its owner ("the learner"), who is the player described in `SPEC.md`.** Shipping it to others is a maybe-later that only
they decide: choose work by what helps them learn now, and don't propose or build things for other users.

A browser (and terminal) game that teaches an 18-year-old Italian solo founder two things: **working with AI agents**, and
**startup know-how** (customers, VC, corporate finance). **Learning tool first, game second.** Everything runs on a simulated bash
shell over a virtual filesystem.

**Two pillars, decided by the learner on 22 December 2026. This overrides `SPEC.md`, where real bash is a goal of its own.** The terminal
is an optional library: keep it working and tested, but never make it a mission, a tip or a mentor's challenge, and don't add to it unasked.
Only `subjects.CORE_SHELL` explains itself with a pop-up. The learner's worry is bloat: prefer replacing to adding.

Non-negotiables from the spec:

- The browser (`--web`) is the main way to play; whatever the learner is asked to do must be doable there with buttons. The shell is the
  engine: every button sends a real shell command line and the UI shows it, so the shell stays the source of truth.
  No numbered menus in the terminal (arrow-key lists only for dialogue choices). Never add game logic in JS. (The concept labs
  are the one exception to "no maths in JS": they are teaching toys that never read or change game state,
  beyond copying a few numbers from the snapshot.)
- Implemented bash commands must match real bash: syntax, flags, error text.
- Sandboxed: commands touch only the virtual filesystem. The only real files are in `~/.founders_sim/`
  (profile, save, history), overridable with `FOUNDERS_SIM_HOME`. The one real program the game runs is
  `git`, from `sync.py`, only inside that folder and only if the player set up sync. `--web` serves on
  127.0.0.1 only and (on WSL) runs `explorer.exe <url>` to open the page.
- Every mechanic teaches its real-world concept the first time it appears and stores it in the Notebook.
  Never a wall of definitions (max two concept panels per command; the rest become one-line notes).
- Concepts must be accurate and current; simplifications are stated (in code comments, `REVIEW.md` and the
  in-game `notebook/000_what_is_simplified.md`). Researched facts cite sources (`learn/sources.py`) with a
  checked month. Italy/EU first, amounts in euro; US VC terms are kept and mapped to Italian practice.
- Runs build on each other through the persistent learner profile.

## Run and test

```bash
pip install -r requirements.txt
python3 -m founders_sim --web      # play in the browser, http://localhost:8765 (continues a save)
python3 -m founders_sim            # the same company in the terminal
python3 -m founders_sim --new --seed 3
python3 -m pytest                  # 162 tests, about 15 seconds
```

Non-interactive smoke test (commands on stdin, no TTY needed):

```bash
printf 'pwd\nls\nstatus\nquit\n' | FOUNDERS_SIM_HOME=/tmp/fs python3 -m founders_sim --new
```

## Architecture

```
founders_sim/
  app.py              entry point: start/load a run, main read-run loop, prompt_toolkit session
  vfs.py              virtual filesystem (Node/File/Dir/VFS), bash-style errors
  save.py             JSON save/load of game + filesystem + shell state
  sync.py             optional git sync of ~/.founders_sim between computers (pull at start, push on save/quit)
  shell/
    parser.py         tokenizer + recursive-descent parser (quotes, pipes, redirects, for/if)
    interpreter.py    Shell: expansion, globbing, pipelines, redirection, aliases, scripts, hooks
    coreutils.py      simulated unix commands (ls, cat, grep, sort, find, chmod, ...)
    gitcore.py        git's object store, index, branches, diff and three-way merge on the virtual filesystem
    gitcmd.py         the `git` command line: one function per subcommand, real git's wording
    completion.py     Tab completion (commands, paths, game entities)
  learn/
    terms.py          THE VOCABULARY CURRICULUM: 215 ordered terms + DEEPER notes (data)
    research.py       researched 'go deeper' text + source ids per term (applied to TERMS at import)
    sources.py        every source (title, url, official/report/guide) and the CHECKED month
    founder_map.py    the Founder's map: 7 real-world phases, Italy/EU, with 'you are here' (`map`)
    media.py          watch & play: text of the 18 concept labs + 35 checked video/interactive links (data)
    bash_lessons.py   the terminal curriculum: 51 lessons (38 shell, 13 git) + man pages (data)
    git_lessons.py    text of the 13 git lessons (added to LESSONS by bash_lessons.py)
    roadmap.py        THE COURSE: 8 stages in two pillars, and the library's shelves t1-t3 (`course`)
    app_missions.py   the course's missions (1.x, 2.x): directing Claude from the Claude app, no terminal
    current.py        WHAT'S CURRENT: the fast-changing practices, each with sources; one CHECKED month (`course current`)
    product.py        what the learner builds in the course: their own product or the example (the exam planner)
    roadmap_types.py  RealMission, Say(...) for a message to Claude, On(...) for steps of one kind of computer, and the small functions that check a pasted proof
    workbench_missions.py  library t1: the learner's own computer, Windows (Ubuntu) and Mac
    git_missions.py   library t2: git by hand
    drills.py         four git disasters in practice repositories (challenges g1-g4, `course drill g1`)
    agent_drills.py   six drills on directing agents (d1-d6): rules and guard scripts are really tried out by the check
    agent_missions.py library t3: Claude Code in a terminal; its files to paste are shared with app_missions.py
    subjects.py       the two pillars (AGENTS / STARTUP) and the TERMINAL library: labels, CORE_SHELL, colours, and every game command's
                      subject + real-life equivalent
    notebook.py       unlocking terms/lessons, notebook and glossary screens
    profile.py        persistent learner profile (mastery across runs)
    missions.py       run-1 tutorial missions (each says where to click), `tutor`, challenges
    situations.py     terms unlocked when the company reaches a state (checked weekly)
  game/
    state.py          dataclasses for all game state (+ JSON conversion)
    scenarios.py      four scenarios, investors, hire candidates, difficulty levels, new_game()
    session.py        Session = game + fs + io + profile; hooks called after each command
    engine.py         metrics formulas and the weekly tick
    agents.py         specs, agent runs, review, merge, tech debt, workflow upgrades
    customers.py      interviews, idea choice, pricing, channels, B2B pipeline
    funding.py        cap table, pitch, term sheets, loans, hiring/vesting, acquisitions
    events.py         random world events, mentor emails, decision replies
    quiz.py           questions asked by investors/bankers/advisor
    codebase.py       product/code: each agent run is a branch, bugs are real lines, `merge` = merge + release
    files.py          mirrors game state into files in the virtual filesystem
    commands.py       the game commands and their man pages
    debrief.py        endings, debrief, planning the next run
  web/
    server.py         stdlib HTTP server + JSON API; localhost only, POSTs need header X-Founders: 1
    runner.py         WebIO (rich -> HTML) and Runner: runs each command in a worker thread that pauses
                      when the game asks a question, so the browser can answer it in a second request
    state.py          snapshot(): the whole game state as JSON for the UI (no rules computed in JS)
    static/           index.html, style.css, app.js - vanilla JS, no build step
                      labs-core.js (toolbox: controls, canvas, chart, gallery), labs-startup/agents/shell.js, labs.css
  ui/
    io.py             IO abstraction: TerminalIO (real), ScriptedIO (tests), WebIO is in web/runner.py
    choices.py        arrow-key selection list
    dashboard.py      Textual full-screen dashboard (`dash`)
tests/
  helpers.py          make_session(), run(), and Bot (plays whole runs through shell commands)
```

Data flow: `app.play()` reads a line → `Shell.run_line()` parses and executes it → command functions
(`coreutils.py`, `commands.py`) receive a `Ctx` → game modules mutate `Session.game`, print via
`Session.io`, teach via `Session.learn()` → `Session.after_line()` unlocks shell lessons, teaches terms
for files just read, and advances tutorial missions.

## Conventions

- Game logic never calls `print()`/`input()`: always `s.io` (so tests can use `ScriptedIO`).
- All randomness goes through `game.rng` (seeded, saved) so runs are reproducible.
- Game state lives only in `game/state.py` dataclasses made of plain JSON-able fields. Files in the VFS
  are a *view* of state, rebuilt by `files.sync()`; never read game state back from VFS files (player
  -authored files such as specs are the exception).
- A command function returns an exit code (0 = success) like a real program; errors go to `ctx.err`.
- Output that should be pipeable goes through `ctx.out/line/show`, not straight to `s.io`.
- New term → add to `learn/terms.py` in curriculum position (prerequisites earlier; a test enforces it),
  then call `s.learn("id")` where the situation arises (or add a condition to `learn/situations.py`) and
  `s.credit("id")` when the player applies it. A test fails if any term is unreachable.
- Mastery pacing: `quiz.question_of_the_week` (1 question in run 1, 2 afterwards) is the main source of
  credits; a simulated learner masters ~170 of 215 terms in 6 runs. Re-check if you change it.
- Research rules: put numbers and current practice in `learn/research.py` with source ids, never bare claims;
  prefer official sources, say when sources disagree, give ranges not false precision. When rules or
  benchmarks may have changed (yearly: Italian tax, EU law, VC data, agent tooling), re-check the sources and
  bump `sources.CHECKED`. A test rejects unknown source ids; the reachability test ignores the data files.
- Shelf life: every term is a `principle` (default), `practice` or `rules` (`research.SHELF`); the notebook shows it
  as `LASTS:`. Teach the lasting principle in the definition/why, and put dated numbers in GO DEEPER with sources.
  A `rules` term must have sources and a checked date (test).
- Money is shown in euro via `session.money()`; never write `$` amounts in game text (the shell's `$` is fine).
- Build `quiz.Question` with `explain=` as a keyword: the 5th positional slot is `options`, and the
  constructor raises if a string lands there (this bug once broke every investor calculation question).
- Test harnesses that auto-answer questions hide display bugs: render new question types once through
  `ScriptedIO` (or a pseudo-terminal) and read the output.
- New bash command → implement in `coreutils.py` with real flags and error messages, add a `Lesson`
  (or an `EXTRA_MAN` entry) and a test in `tests/test_shell.py`.
- Git: ids and messages must equal real git's. `tests/test_git.py` runs the same scripts through both; add a step there for
  every new subcommand, option or message. No network in the sim: push/clone point to `course t2`.
- product/code is a teaching view: `codebase.py` never uses `game.rng`, and git trouble (deleted .git, dirty files) gives a note, never
  an error. A new bug text in `agents.BUG_TEXTS` needs its code in `codebase.BUGS` (test).
- App missions: `Say(...)` holds the exact message; proof is one pasted line without a user name, printed by a command Claude runs (end it so
  that it is ONE line). `test_app_mission_proofs_match_what_git_really_prints` runs every one of them in real git. Prefix `t` = library.
- Fast-changing facts about AI tools go in `current.py`, not in new terms or stages. A term marked `practice` must be named there (test).
- Changing the list of tutorial missions shifts `game.mission` in saves: raise `Game.tutorial_v` and extend `missions.renumber`.
- The course: a stage is `ready` only when it has real missions; otherwise it says 'planned'. Never let the game look at the real
  disk. Proof is one pasted line without private data, better one the game can compute (a git id); store only that it is done. Check
  tool instructions against official docs and add them to `sources.py`. In steps, notes go after `# ` so a copied line still runs.
- Write new missions for the learner's real product, the exam planner (`learn/product_spec.md`), and their computer, Windows with Ubuntu.
  Other products and Macs already work; keep that working where it is cheap, but it is no reason for extra work. How it works: `Stage.yours`
  is a general sentence, `Stage.example` the same for the planner. A mission that names the product is written for the planner, with `tailor=`
  for another one (`roadmap.tailored`); the game asks once, before the first such mission. The proof must never depend on the product (test).
  The repo is public: never commit the learner's own dates, letters, plans or scores.
- Library missions run on Windows (Ubuntu, bash) and Mac (zsh). A step that differs goes in `On("windows" | "mac" | "linux" | "ubuntu", text)`; read steps
  through `roadmap.tailored`, never `mission.steps`. zsh fails on `# notes` until mission t1.1 has set `interactive_comments`. A test checks
  every Mac line with `zsh -n` (skipped without zsh: `apt install zsh`).
- A drill explains itself: `why_not(s, answer)` returns the first thing still wrong ("" = solved), dangerous things first; `after` is the
  takeaway. Files a mission gives to paste are tested in real bash too. Claude Code changes often: re-check `app_missions.py` and
  `current.py` against the docs (the `cc_*` sources) when bumping `current.CHECKED`, and shelf t3 with `claude --help` when bumping `sources.CHECKED`.
- Scripts: `exit N` in a script ends the script (`Shell.leaving`), at the prompt it leaves the game. `$(cat)` reads what was piped in.
- Subjects: one game, two pillars and a library, all labelled. Only `learn/subjects.py` decides what belongs where; screens call `tag()`.
  Always show the word, never colour alone. Real bash output stays authentic: never add labels to `man grep` or `which ls`.
  Agent challenges (a1...) use their own files in `agents/practice/` and never touch the player's runs.
- New game command → function in `commands.py`, entry in `GAME_MAN`, entry in `subjects.COMMANDS` (a test enforces it), row in `register_game_commands`,
  completion entry in `_complete_table` if it takes entities.
- Balance changes: re-run the bots (see `tests/helpers.py::Bot`). Current results (REVIEW.md section 6):
  careless bot (skill 0.3) always loses; mid bot (0.75) wins week ~26-36 at level 1, ~37-46 at level 3,
  ~48-67 at level 5; expert (1.0) ~20-37. Known gap: mid-skill wins earlier than ideal at levels 1-2.
- Win targets come from `engine.win_targets()` - use it rather than recomputing from scenario fields.
- Concept panels go through `Session.show_later()` and are flushed after the command's output.
- Code should stay readable for a beginner: short functions, docstrings that explain the *concept*.
- Web UI: new game features need (1) the command in `commands.py` as usual, (2) the data in
  `web/state.py::snapshot`, (3) a button in `static/app.js` that sends the command (`btn(label, cmd)` or
  `data-cmdtpl` for inputs). Questions (`io.choose/ask/edit`) work in the browser automatically.
  Check the UI with Playwright (`require('playwright')` works in node); look at screenshots, not only errors.
- New concept lab: entry in `learn/media.py` (question, answer, challenge, what is simplified) + `LAB("id", ...)` in the
  matching `static/labs-*.js`. A test fails if one exists without the other. Use `L.loop`/`L.wait` (they respect
  reduced motion and stop when the lab closes) and the `--s1..--s4` colours. Check in Playwright that the challenge can
  really be solved, in light, dark and at 375 px.
- New video link: open it first and check the title and author; never add a URL from memory. Bump `VIDEOS_CHECKED`
  when you re-check them all. Links only, no embeds (the game must work offline).
- Sync: anything that writes the save (`save`, `quit`, end of run) should be followed by `sync.push()`.
  Sync must never crash or block the game: git errors become one warning line (30 s timeout,
  `GIT_TERMINAL_PROMPT=0`). Tests in `tests/test_sync.py` use a local bare repo as the remote.
- Commit after each working milestone; keep `python3 -m pytest` green.

## Status

All features in `SPEC.md` are implemented, plus a second pass (playtest fixes, curriculum audit, README
check). Open issues are at the end of `PLAYTEST.md`; ideas for next features at the end of `REVIEW.md`.
