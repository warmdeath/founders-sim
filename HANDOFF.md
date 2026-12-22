# HANDOFF - where founders-sim stands

Read this first, then `CLAUDE.md` (architecture and rules), `SPEC.md` (the original brief), `REVIEW.md` (decisions)
and `PLAYTEST.md` (known problems). Last update: 22 December 2026.

## The plot (don't lose it)

**founders-sim teaches any young solo founder three things: real bash, working with AI agents, and the language of
startups, VC and corporate finance.** Learning tool first, game second. Italy/EU first, in English. It is a flight
simulator: you practise here, then you fly something real.

The exam planner is **one learner's real product**: their first flight, and the course's worked example. It is not the
purpose of this repo. When a request is about studying, exam dates or the planner's own features, it belongs to the
planner's session, not here.

| | founders-sim (this repo) | the exam planner |
|---|---|---|
| What | the course and the game | a product built *while taking* the course |
| For | any solo founder | students with an exam |
| Who builds it | agents and the learner | the learner, through the missions |
| Lives in | this repo | its own session now; later its own repo, `~/my-product` (mission 2.5) |

Two rules follow:
- **Don't build the learner's product for them.** The course prepares and checks; they build. A throwaway prototype to
  learn from is fine, but it never replaces a mission.
- **This repo is public.** No exam dates, study plans, letters, scores or other personal details in it.

## What the learner decided

- One game with three labelled subjects (TERMINAL, AGENTS, STARTUP), not three games.
- "Terminal workflow" means everything that makes a solo founder effective with today's AI tools, nose to tail:
  the fundamentals as well as the details.
- The course is half simulator, half real project, laid out as a roadmap with missions.
- The first product is an exam planner with a sealed letter: lock in, climb, claim. App in English, first users from
  short organic videos, no ads. The one-page spec is `founders_sim/learn/product_spec.md`.
- How to work with them: ask when something is ambiguous; analogies help; never lower the goal, find another way to it.
  They had used git a little before the course, with nothing online.

## What exists

- The whole game from `SPEC.md`: shell, agents, customers, funding, debriefs, learner profile, web UI, 18 concept labs.
- The course (`course`, 9 stages). **Ready: stage 2** (git: 13 lessons, 4 drills, real missions) and **stage 3**
  (directing agents: 6 drills, missions 3.1-3.7). Stages 1 and 4-9 are only planned; their ideas are in `learn/roadmap.py`.
- A real git model on the virtual filesystem, tested against real git, including `git worktree`.
- 142 tests, green at the last run.

**Not tried end to end on a real computer:** missions 2.7 (GitHub login) and 3.1-3.7 (Claude login). The files they give
to paste were tested; the logins were not.

**Branches:** PR #3 (the game and web UI) is merged. PR #4 (labels, course stages 2-3, web fixes) holds everything since;
merge it before starting new work, then branch from `main`.

## Next, in this order

1. **Make the course work for any product.** Today the exam planner is written into it, so another founder would be
   building someone else's idea:
   - `learn/roadmap.py`: `SPEC_TEXT` gives everybody this spec in mission 2.5; every `Stage.yours` names the planner;
   - `learn/agent_missions.py` and `web/static/app.js` ("In your exam planner") name it too, and `tests/test_course.py`
     checks it; `CLAUDE.md` tells agents to build missions around it.

   Direction: ask "what are you building?" once (name, who it is for, one sentence) and keep it in the learner profile.
   Mission 2.5 then helps them write *their own* one-page spec, with the planner as the example to read. `Stage.yours`
   becomes a general sentence plus the example. A learner who already started with the planner must lose nothing.
2. **Stage 1, the workbench:** missions to set up a real computer (terminal, editor, keys, folders).
3. **Stages 4-9 in order:** trusting the work, the product, going live, money and customers, keeping it alive, autopilot.
   Build each one just before the learner reaches it, so it fits what really happened in the stage before.
4. Older ideas: `REVIEW.md` section 7 (idea 3, a git layer, is done). Open balance issues: end of `PLAYTEST.md`.

The learner has little time before February, so expect no missions done until then. Item 1 needs almost none of their time.

## What the first real customer taught us

From making a quick prototype of the planner with the learner. Useful for the course (stages 4-7), not a task list:
- **The first plan is always wrong.** It changed several times in one morning. Replanning is the product, not an extra.
- **A plan needs a position.** Ticks were not enough: they wanted it checked against data they already had.
- **Life is bigger than the plan:** start times, meals, orals and rest had to go in before it could be trusted.
- **Read the source material.** The most useful finds (missing lecture notes, a pass mark on theory) were not in the request.
- **Say what you were not asked to do.** The learner had to stop an agent from offering lessons when they wanted a schedule.
  A good example for stage 3: give the agent a role *and* its limits.

## Prompt to paste in a new founders-sim session

> Continue **founders-sim** (repo `warmdeath/founders-sim`), a terminal and browser game that teaches solo founders bash,
> working with AI agents, and startup and finance language. Read `HANDOFF.md` first, then `CLAUDE.md`. Check whether PR #4 is
> merged. Then start with item 1 of "Next": make the course work for any product, with the exam planner as the example.
> Show me the plan before you build, ask me when a choice is mine, and keep the tests green. The exam planner itself has
> its own session: don't work on it here.
