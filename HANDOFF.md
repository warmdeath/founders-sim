# HANDOFF - where founders-sim stands

Read this first, then `CLAUDE.md` (architecture and rules), `SPEC.md` (the original brief), `REVIEW.md` (decisions)
and `PLAYTEST.md` (known problems). Last update: 22 December 2026.

## The plot (don't lose it)

**founders-sim is built for one person: its owner, "the learner" in these files.** It teaches them two things: working with
AI agents, and startup know-how (customers, VC, corporate finance). Learning tool first, game second. Italy/EU
first, in English. It is a flight simulator: you practise here, then you fly something real.

**Shipping it to others is a "maybe later", not a goal.** If it turns out interesting enough it could become a game or course
for other founders; the learner decides that, and has not. Until then:
- Choose work by one question: does this help the learner learn, now?
- Don't propose or build things for other people: testers, onboarding, other platforms, generality, marketing.
- What already exists for others (own-product question, Mac steps) stays and keeps its tests, but gets no new work.

The exam planner is **the learner's real product**: their first flight, and the course's worked example. Building it is not the
purpose of this repo. When a request is about studying, exam dates or the planner's own features, it belongs to the
planner's session, not here.

| | founders-sim (this repo) | the exam planner |
|---|---|---|
| What | the course and the game | a product built *while taking* the course |
| For | the learner | students with an exam, the learner first |
| Who builds it | agents and the learner | the learner, through the missions |
| Lives in | this repo | its own session now; later its own private repo, `my-product` (missions 1.1 and 1.2) |

Two rules follow:
- **Don't build the learner's product for them.** The course prepares and checks; they build. A throwaway prototype to
  learn from is fine, but it never replaces a mission.
- **This repo is public.** No exam dates, study plans, letters, scores or other personal details in it.

## What the learner decided

- The game is tailored to them. Shipping it is not the focus (22 December 2026; before that, this file wrongly said "any solo founder").
- **Two pillars: working with AI, and startup know-how** (22 December 2026). Their main focus is working with agents. AI practices change
  almost daily and the game had become bloated, so: lasting habits in the course, today's tools on one dated page (`course current`),
  and the terminal in an optional library. This overrides the original brief, where real bash was a goal of its own.
- Missions happen in the Claude app, not in a terminal. The browser version is the main way to play.
- One game with labelled subjects, not several games.
- "Terminal workflow" means everything that makes a solo founder effective with today's AI tools, nose to tail:
  the fundamentals as well as the details.
- The course is half simulator, half real project, laid out as a roadmap with missions.
- The first product is an exam planner with a sealed letter: lock in, climb, claim. App in English, first users from
  short organic videos, no ads. Its one-page spec, now the course's example, is `founders_sim/learn/product_spec.md`.
- How to work with them: ask when something is ambiguous; analogies help; never lower the goal, find another way to it.
  They had used git a little before the course, with nothing online.

## What exists

- The whole game from `SPEC.md`: shell, agents, customers, funding, debriefs, learner profile, web UI, 18 concept labs.
- The course (`course`, 8 stages in two pillars). **Ready: stage 1** (directing agents: missions 1.1-1.6, 6 drills) and **stage 2** (the safety
  net: missions 2.1-2.3, 2 drills). The rest is planned; ideas are in `learn/roadmap.py`.
- `course current`: 11 practices with sources, last checked December 2026. After 3 months the page itself asks to be checked.
- The library (`course library`), optional: shelves t1 (own computer), t2 (git by hand) and t3 (Claude Code in a terminal). They were stages 1-3
  until 22 December 2026. Old profiles and saves are converted when they are loaded.
- A real git model on the virtual filesystem, tested against real git, including `git worktree`.
- The course can also be used for another product (`learn/product.py`). The learner picks "the exam planner" when it asks, and gets their
  full spec.
- 162 tests, green at the last run. The 12 tutorial missions were clicked through in a real browser, buttons only.

**Not tried end to end:** the nine app missions. Every command in them was run in real git and every claim about Claude was checked in the official
docs, but nobody has walked them in a real Claude session with a real GitHub repository. The library's logins and installers were never run either.

**Branches:** PR #3 (the game and web UI), PR #4 (labels, course stages 2-3, web fixes), PR #5 (any product), PR #6 (the workbench) and
PR #7 (docs) are merged. The two pillars came after that.
Check for an open pull request before starting new work, then branch from `main`.

## Next, in this order

1. **The learner plays the drills and walks stage 1** in the Claude app, at their own pace. Good first drill: `course drill d2`. Fix what they trip over.
2. **Ask what goes wrong most often when they work with an agent**, and make that a drill (perhaps in place of a weaker one).
3. **Stage 3, trusting the work**, then the other planned stages. Build each one just before the learner reaches it, and keep it small.
4. Older ideas: `REVIEW.md` section 7 (idea 3, a git layer, is done). Open balance issues: end of `PLAYTEST.md`.

The learner has little time before February, so expect few missions done until then. Don't fill the wait by building ahead for other people.

## What the first real customer taught us

From making a quick prototype of the planner with the learner. Useful for the course (stages 4-7), not a task list:
- **The first plan is always wrong.** It changed several times in one morning. Replanning is the product, not an extra.
- **A plan needs a position.** Ticks were not enough: they wanted it checked against data they already had.
- **Life is bigger than the plan:** start times, meals, orals and rest had to go in before it could be trusted.
- **Read the source material.** The most useful finds (missing lecture notes, a pass mark on theory) were not in the request.
- **Say what you were not asked to do.** The learner had to stop an agent from offering lessons when they wanted a schedule.
  A good example for stage 1: give the agent a role *and* its limits.

## Prompt to paste in a new founders-sim session

> Continue **founders-sim** (repo `warmdeath/founders-sim`), a terminal and browser game built for me personally: it teaches me
> working with AI agents, and startup know-how. The terminal is only an optional library. Shipping it to others is not the focus. Read `HANDOFF.md` first, then `CLAUDE.md`. Check that no
> pull request is still open. Then look at "Next" and ask me how stage 1 went and what goes wrong most often when I work with an agent.
> Show me the plan before you build, ask me when a choice is mine, and keep the tests green. The exam planner itself has
> its own session: don't work on it here.
