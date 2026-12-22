"""The course: two pillars, and a library.

WORKING WITH AI     stages 1-3 and 8: directing agents, a safety net, trusting the work, autopilot
STARTUP KNOW-HOW    learned by playing the game; stages 4-7 put it to work on the real product
LIBRARY (optional)  shelves t1-t3: the terminal, git by hand, Claude Code in a terminal

A stage has:
  drills   - small disasters in the simulator, on demand: `course drill d2`
  missions - jobs for the learner's OWN product, done in the Claude app (no terminal needed)
  ideas    - words from the notebook that belong here
  lessons  - the short core of the shell; every other lesson is in the library

The library was the start of the course until December 2026. Nothing in it is required, and
nothing in the game pushes it: it is there for the day it is needed.

The game never looks at the real disk. A mission is checked by what the learner pastes back.
Where possible that is a git id: the same content gives the same id on every computer, so the
game can work out the right answer by itself. Nothing pasted is stored, only that the mission is done.

Missions are written for the worked example (the exam planner); `tailored` turns them into
missions about another product.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import product
from .agent_missions import AGENT_MISSIONS
from .app_missions import DIRECTING, SAFETY
from .bash_lessons import LESSONS
from .git_missions import SAFETY_MISSIONS
from .roadmap_types import RealMission, machine_of, steps_for
from .subjects import CORE_SHELL
from .workbench_missions import WORKBENCH_MISSIONS


@dataclass(frozen=True)
class Stage:
    n: int | str                         # 1-8, or "t1"-"t3" for a shelf of the library
    pillar: str                          # "agents", "startup", or "terminal" for the library
    title: str
    picture: str                         # one image to remember it by
    goal: str
    lasts: str                           # the principle that outlives today's tools
    tools: str                           # what we use for it now
    lessons: list[str] = field(default_factory=list)
    drills: list[str] = field(default_factory=list)
    ideas: list[str] = field(default_factory=list)       # words from the notebook that belong here
    missions: list[RealMission] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    game: str = ""                       # where the simulator already touches it
    yours: str = ""                      # what this stage does for the learner's product, whatever it is
    example: str = ""                    # the same, for the exam planner

    @property
    def state(self) -> str:
        """Honest label: is this stage built, or only planned?"""
        return "ready" if self.missions else "planned"


PILLARS = {"agents": "WORKING WITH AI", "startup": "STARTUP KNOW-HOW"}

STAGES = [
    Stage(1, "agents", "Directing agents", "A film director: you don't act, you make sure everyone knows the scene.",
          "Get good work from coding agents on purpose, not by luck.",
          "Clear goals, the right context, small steps, limits on what may be touched.",
          "Claude Code in the Claude app: cloud sessions, CLAUDE.md, plan mode, deny rules",
          drills=["d2", "a1", "d1", "d6", "d3", "d4"], missions=DIRECTING,
          ideas=["spec", "acceptance_criteria", "context", "context_engineering", "agents_md", "task_decomposition", "plan_mode", "guardrails",
                 "hooks", "parallel_agents", "token"],
          sources=["cc_web_start", "cc_web", "cc_cloud_env", "cc_memory", "cc_best", "cc_modes", "cc_permissions", "agent_wipe"],
          game="`spec`, `agent run`, `upgrade`: the same skills, with consequences",
          yours="agents that know your spec, can't touch your secrets, and build two pages at once",
          example="one agent writes who makes the planner, the other how to write a letter to yourself"),
    Stage(2, "agents", "The safety net", "A climber's rope: you dare the hard move because a fall is cheap.",
          "See exactly what an agent changed, and take it back without fear.",
          "Work on a branch, look, then merge. Whatever was saved can be brought back.", "GitHub pull requests, git underneath",
          lessons=list(CORE_SHELL), drills=["a2", "a3"], missions=SAFETY,
          ideas=["version_control", "code_review", "merge", "human_in_the_loop", "regression", "incident", "prompt_injection"],
          sources=["cc_web", "github_revert", "github_secrets"],
          game="`review`, `merge`; every `agent run` is a branch in ~/company/product/code",
          yours="a product where every change can be read first and undone later",
          example="'Coming soon' appears on the planner's page, and is gone again"),
    Stage(3, "agents", "Trusting the work", "A vault with two keys: the one who does the work is not the one who checks it.",
          "Know that work is right without redoing it.", "Evidence over claims: diffs, tests, automatic checks.",
          "a test runner, GitHub Actions, security review", game="`review`, tests.log, `upgrade tests`, `upgrade ci`",
          yours="a test for every rule and promise in your spec, the awkward cases first",
          example="the four cases of 'What opens': no letter may open too early, and none may stay shut by mistake"),
    Stage(4, "startup", "The product", "A restaurant: dining room (page), waiter (API), kitchen (server), pantry (database).",
          "Understand every part of a small web product, so you can direct the building of it.",
          "Request and response; one source of truth for data; never trust input.", "HTTP and curl, SQL and Postgres (Supabase)",
          yours="everything your product must remember in a database, and private data that never leaves the server",
          example="exams, days and letters are stored; a sealed letter is never sent to the screen"),
    Stage(5, "startup", "Going live", "A theatre: you rehearse on a stage before the audience comes in.",
          "Put it on the internet, and take a bad version back in a minute.",
          "Test and live are separate; secrets are not code; every release can be undone.", "Vercel, environment variables, a domain",
          yours="your product on its own address, for you and the first strangers",
          example="students who saw a short video can try the planner"),
    Stage(6, "startup", "Money and customers", "A shop till: it must be right every time, also when the queue is long.",
          "Take payments, send email, and see what people do.",
          "Machines send messages twice or late: plan for it. Collect only the data you need.",
          "Stripe (test mode first), webhooks, a mail service, analytics", game="`price`, `growth`, `metrics`",
          yours="find out what your users would pay for, and take the first payment",
          example="would students pay to let friends lock in a letter for them?"),
    Stage(7, "startup", "Keeping it alive", "A ship's watch: someone, or something, is always awake.",
          "Find out before your customers do, and recover.", "A backup you never restored is a hope, not a backup.",
          "logs, error tracking, alerts, tested backups, spending limits", game="incidents, `fix`",
          yours="backups you have really restored: nobody may lose what they trusted you with",
          example="no letter is ever lost"),
    Stage(8, "agents", "Autopilot", "A pilot: the plane flies itself, and you still decide where to land.",
          "Let routine work run by itself, with you at the points that matter.",
          "Automate what you understand; keep a human where it can't be undone.",
          "scheduled tasks in the cloud, unattended agents, approval steps",
          yours="the work you repeat every day starts by itself, and asks you when it matters",
          example="the daily reminder and the comeback plan start by themselves"),
]

LIBRARY = [
    Stage("t1", "terminal", "The workbench", "A carpenter's bench: every tool in reach, nothing in the way.",
          "Move around a computer by typing, and set up your own machine so that agents can work on it.",
          "Programs are files; they read text and write text, and you can chain them.", "bash or zsh, Ubuntu (WSL) or macOS, apt or Homebrew, VS Code, tmux",
          lessons=[x for x in LESSONS if not x.startswith("git_") and x not in CORE_SHELL], missions=WORKBENCH_MISSIONS, game="`man`",
          drills=[f"c{i}" for i in range(1, 11)],
          sources=["wsl_files", "wsl_idle", "vscode_wsl", "vscode_mac", "brew_install", "brew_tiers", "macports", "icloud_desktop", "zsh_comments", "tmux_start"]),
    Stage("t2", "terminal", "Git by hand", "The engine under the bonnet of every pull request.",
          "Save, compare, undo and branch by typing, and know what git does underneath.",
          "Snapshots named by their content.", "git, GitHub",
          lessons=[x for x in LESSONS if x.startswith("git_") and x != "git_worktree" and x not in CORE_SHELL],
          drills=["g1", "g2", "g3", "g4"], missions=SAFETY_MISSIONS,
          sources=["git_objects_book", "github_email", "github_auth", "github_add_code", "github_secrets"]),
    Stage("t3", "terminal", "Claude Code in a terminal", "The same director, on location: the agent works on your own computer.",
          "Run agents on your own machine, with your own files, rules and guards.",
          "The same as stage 1. Only the place is different.", "Claude Code: permissions, hooks, worktrees",
          lessons=["git_worktree"], drills=["d5"], missions=AGENT_MISSIONS, ideas=["worktrees", "hooks"],
          sources=["cc_quickstart", "cc_memory", "cc_best", "cc_permissions", "cc_hooks", "cc_worktrees", "cc_costs", "agent_wipe"]),
]
BY_KEY = {str(st.n): st for st in STAGES + LIBRARY}
COURSE_MISSIONS = {m.id: m for st in STAGES for m in st.missions}
MISSIONS = {**COURSE_MISSIONS, **{m.id: m for st in LIBRARY for m in st.missions}}


# ------------------------------------------------------------------ progress
def progress(profile, st: Stage) -> dict:
    return {"lessons": sum(profile.bash_status(x) in ("practiced", "mastered") for x in st.lessons), "lessons_total": len(st.lessons),
            "drills": sum(bool(profile.mechanics.get("challenge_" + d)) for d in st.drills), "drills_total": len(st.drills),
            "ideas": sum(profile.term_status(x) in ("practiced", "mastered") for x in st.ideas), "ideas_total": len(st.ideas),
            "missions": sum(m.id in profile.course for m in st.missions), "missions_total": len(st.missions)}


def tailored(profile, mission: RealMission) -> RealMission:
    """The mission as this learner should see it: about their own product, for their own computer."""
    if mission.tailor and product.chosen(profile) == "own":
        mission = mission.tailor(mission, profile.product)
    return replace(mission, steps=steps_for(mission.steps, profile.machine))


def must_ask(profile, mission: RealMission) -> bool:
    """Does this mission need to know what the learner is building, and has nobody asked yet?"""
    return bool(mission.tailor) and not product.chosen(profile)


def next_mission(profile) -> RealMission | None:
    """The next one to do. Whoever is already further on is not sent back to an earlier stage, and the library never comes up."""
    todo = [m for m in COURSE_MISSIONS.values() if m.id not in profile.course]
    reached = max((int(mid.split(".")[0]) for mid in profile.course if mid in COURSE_MISSIONS), default=1)
    return next((m for m in todo if int(m.id.split(".")[0]) >= reached), todo[0] if todo else None)


def finish(profile, mission: RealMission, pasted: str) -> str:
    """Check the proof. Returns "" and records the mission, or says what is wrong."""
    problem = mission.check(pasted.strip()) if pasted.strip() else "Nothing pasted."
    if not problem and mission.id == "t1.1":
        profile.machine = machine_of(pasted)                # also when done again, on another computer
    if not problem and mission.id not in profile.course:
        profile.course.append(mission.id)
    return problem
