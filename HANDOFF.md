# HANDOFF - where founders-sim stands

Read this first, then `CLAUDE.md` (architecture and rules), `SPEC.md` (the original brief), `REVIEW.md` (decisions)
and `PLAYTEST.md` (known problems). Last update: 22 December 2026.

## The plot (don't lose it)

**founders-sim is built for one person: its owner, "the learner" in these files.** It teaches them three things: real bash,
working with AI agents, and the language of startups, VC and corporate finance. Learning tool first, game second. Italy/EU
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
| Lives in | this repo | its own session now; later its own repo, `~/my-product` (mission 2.5) |

Two rules follow:
- **Don't build the learner's product for them.** The course prepares and checks; they build. A throwaway prototype to
  learn from is fine, but it never replaces a mission.
- **This repo is public.** No exam dates, study plans, letters, scores or other personal details in it.

## What the learner decided

- The game is tailored to them. Shipping it is not the focus (22 December 2026; before that, this file wrongly said "any solo founder").
- One game with three labelled subjects (TERMINAL, AGENTS, STARTUP), not three games.
- "Terminal workflow" means everything that makes a solo founder effective with today's AI tools, nose to tail:
  the fundamentals as well as the details.
- The course is half simulator, half real project, laid out as a roadmap with missions.
- The first product is an exam planner with a sealed letter: lock in, climb, claim. App in English, first users from
  short organic videos, no ads. Its one-page spec, now the course's example, is `founders_sim/learn/product_spec.md`.
- How to work with them: ask when something is ambiguous; analogies help; never lower the goal, find another way to it.
  They had used git a little before the course, with nothing online.

## What exists

- The whole game from `SPEC.md`: shell, agents, customers, funding, debriefs, learner profile, web UI, 18 concept labs.
- The course (`course`, 9 stages). **Ready: stage 1** (your own computer, Windows and Mac: missions 1.1-1.7), **stage 2**
  (git: 13 lessons, 4 drills, missions 2.1-2.7) and **stage 3** (directing agents: 6 drills, missions 3.1-3.7). Stages 4-9 are only planned; their ideas are in `learn/roadmap.py`.
- A real git model on the virtual filesystem, tested against real git, including `git worktree`.
- The course can also be used for another product (`learn/product.py`). The learner picks "the exam planner" when it asks, and gets their
  full spec.
- 154 tests, green at the last run.

**Not tried end to end on a real computer:** missions 2.7 (GitHub login) and 3.1-3.7 (Claude login). The files they give
to paste were tested; the logins were not. In stage 1 and the README's Mac part, the installers (VS Code, Homebrew, python.org) were never
run on a real Windows PC or Mac.

**Branches:** PR #3 (the game and web UI), PR #4 (labels, course stages 2-3, web fixes), PR #5 (any product) and PR #6 (stage 1) are merged.
Check for an open pull request before starting new work, then branch from `main`.

## Next, in this order

1. **The learner walks stage 1** on their own computer (Windows with Ubuntu, see `SPEC.md`), at their own pace. Fix what they trip over.
2. **Stages 4-9 in order:** trusting the work, the product, going live, money and customers, keeping it alive, autopilot.
   Build each one just before the learner reaches it, so it fits what really happened in the stage before.
3. Older ideas: `REVIEW.md` section 7 (idea 3, a git layer, is done). Open balance issues: end of `PLAYTEST.md`.

The learner has little time before February, so expect few missions done until then. Don't fill the wait by building ahead for other people.

## What the first real customer taught us

From making a quick prototype of the planner with the learner. Useful for the course (stages 4-7), not a task list:
- **The first plan is always wrong.** It changed several times in one morning. Replanning is the product, not an extra.
- **A plan needs a position.** Ticks were not enough: they wanted it checked against data they already had.
- **Life is bigger than the plan:** start times, meals, orals and rest had to go in before it could be trusted.
- **Read the source material.** The most useful finds (missing lecture notes, a pass mark on theory) were not in the request.
- **Say what you were not asked to do.** The learner had to stop an agent from offering lessons when they wanted a schedule.
  A good example for stage 3: give the agent a role *and* its limits.

## Prompt to paste in a new founders-sim session

> Continue **founders-sim** (repo `warmdeath/founders-sim`), a terminal and browser game built for me personally: it teaches me
> bash, working with AI agents, and startup and finance language. Shipping it to others is not the focus. Read `HANDOFF.md` first, then `CLAUDE.md`. Check that no
> pull request is still open. Then look at "Next" and ask me how stage 1 went and what I want to get better at.
> Show me the plan before you build, ask me when a choice is mine, and keep the tests green. The exam planner itself has
> its own session: don't work on it here.
