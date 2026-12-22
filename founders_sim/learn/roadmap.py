"""The course: nine stages from 'I have a laptop' to 'my company runs while I sleep'.

Each stage is half simulator, half real life:
  lessons  - terminal lessons, met by using commands here (tracked in the profile)
  drills   - small disasters in the simulator, on demand: `course drill g1`
  missions - jobs on the learner's OWN computer, building one small real product

The game never looks at the real disk. A mission is checked by what the learner
pastes back. Where possible that is a git id: the same content gives the same id
on every computer, so the game can work out the right answer by itself.
Nothing pasted is stored, only that the mission is done.

The course works for any product: missions are written for the worked example (the exam
planner) and `tailored` turns them into missions about the learner's own product.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from ..shell.gitcore import _tree_bytes, blob_id, object_id
from .agent_missions import AGENT_MISSIONS
from .bash_lessons import LESSONS
from . import product
from .roadmap_types import On, RealMission, equals, machine_of, matches, steps_for
from .workbench_missions import WORKBENCH_MISSIONS

README_TEXT = "# My product\n"
HELLO = "hello founder\n"


@dataclass(frozen=True)
class Stage:
    n: int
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
        """Honest label: is this stage built, half built, or only planned?"""
        return "ready" if self.missions else "sim only" if self.lessons else "planned"


# ------------------------------------------------------------ checking proof
def readme_tree() -> str:
    """The id of a folder holding only our README.md - the learner's git must get the same."""
    return object_id("tree", _tree_bytes([("100644", "README.md", blob_id(README_TEXT))]))


def _version(text: str) -> str:
    found = re.search(r"git version (\d+)\.(\d+)", text)
    if not found:
        return "Paste the line that starts with 'git version'."
    if (int(found.group(1)), int(found.group(2))) < (2, 23):
        return "That git is too old for `git switch` and `git restore` (they came with 2.23). Update git, then try again."
    return ""


def _own_spec(mission: RealMission, own: dict) -> RealMission:
    """Mission 2.5 for the learner's own product: questions to answer instead of a finished spec."""
    write = ["cd ~/my-product && nano SPEC.md      # paste the file below",
             "Replace every line that starts with ? with your answer. Short is fine; guesses are fine, you can change them later. "
             "Do this yourself: an agent can write sentences, but it does not know what you want.",
             "Stuck on a question? See how the exam planner answers it. In the game, type:  course example",
             "grep -n '^?' SPEC.md      # shows the questions still open; no output = done"]
    return replace(mission, steps=write + mission.steps[1:], files=(("SPEC.md", product.spec_for(own)),), example=product.SPEC_TEXT)


SAFETY_MISSIONS = [
    RealMission(
        "2.1", "Give git a name, without giving away your email",
        "Every commit carries a name and an email. If a repository becomes public, everyone can read them. "
        "GitHub gives you a stand-in address, so your own stays private.",
        ["Open your real terminal (on Windows: the Ubuntu one you start this game from).",
         "git --version      # not found? on Ubuntu: sudo apt install git",
         "Create a free account on github.com. In Settings > Emails turn on 'Keep my email addresses private' and "
         "'Block command line pushes that expose my email'. The page shows your ...@users.noreply.github.com address.",
         'git config --global user.name "the name you want people to see"',
         'git config --global user.email "your noreply address"',
         "git config --global init.defaultBranch main"],
        "Paste the output of:  git --version", _version),
    RealMission(
        "2.2", "Your product's first commit",
        "This folder becomes your real product. Every later stage of the course builds on it.",
        ["mkdir -p ~/my-product && cd ~/my-product", "git init", 'echo "# My product" > README.md',
         "git status      # read it: desk, box or shelf?", "git add README.md", 'git commit -m "Start"', "git rev-parse 'HEAD^{tree}'"],
        "Paste the long id the last command printed. (Your commit id is yours alone, but this one is the id of the CONTENT, "
        "so the game knows what it must be.)",
        equals(readme_tree(), "Not the id I expect. The commit must hold exactly one file, README.md, with the one line '# My product'. "
                               "Look with `git ls-tree HEAD` and `cat README.md`.")),
    RealMission(
        "2.3", "Open the box",
        "Git stops being magic once you have seen that it is a folder of files.",
        ["cd ~/my-product && ls .git", "cat .git/HEAD      # which branch am I on? a text file knows",
         "cat .git/refs/heads/main      # a branch: one id, nothing else", "git log --oneline      # the same id, shortened (if a long log fills the screen: q closes it)",
         "git cat-file -p HEAD      # a commit, opened", 'echo "hello founder" | git hash-object --stdin',
         "Type that last line here in the game too, and compare the two ids."],
        "Paste the id of 'hello founder'",
        equals(blob_id(HELLO), "Different text gives a different id. Type exactly:  echo \"hello founder\" | git hash-object --stdin")),
    RealMission(
        "2.4", "Fire drill: lose it, get it back",
        "The day you need this you will be scared. Do it once while nothing is at stake.",
        ["cd ~/my-product && git status      # must say 'working tree clean': this drill throws away unsaved work",
         'echo "one idea a day" > idea.txt && git add idea.txt && git commit -m "Add an idea"',
         "rm README.md && git status      # a file, gone", "git restore README.md      # and back",
         "git reset --hard HEAD~1 && ls      # the whole commit: gone?", "git reflog      # no: here it is",
         "git reset --hard 'HEAD@{1}' && ls      # back", "git reflog -1"],
        "Paste the output of the last command",
        matches(r"reset: moving to HEAD@\{1\}", "I expect a line ending in 'reset: moving to HEAD@{1}'. Look at `git reflog` to see where you are.")),
    RealMission(
        "2.5", "A first page, on its own branch",
        "This is how you will work with agents every day: they build on a branch, you read the diff, you merge.",
        ["cd ~/my-product && nano SPEC.md      # paste the file below: the exam planner on one page. Change what you disagree with",
         'git add SPEC.md && git commit -m "Write down what we build"', "git switch -c home-page",
         "Create index.html: the page described in SPEC.md under 'First page'. Write it, or let your agent write it from that file.",
         On("windows", "explorer.exe index.html      # opens it in your browser"), On("mac", "open index.html      # opens it in your browser"),
         On("linux", "xdg-open index.html      # opens it in your browser"),
         'git add index.html && git commit -m "Add home page"',
         "git diff main...home-page      # read every line; ask the agent about any you don't understand",
         "git switch main      # index.html vanishes: it lives on the other branch", "git merge --no-ff --no-edit home-page",
         "git log --oneline --graph      # your first fork and join", "git log --merges --oneline -1"],
        "Paste the output of the last command",
        matches(r"Merge branch 'home-page'", "I expect a line with: Merge branch 'home-page'. Did you merge with --no-ff while standing on main?"),
        files=(("SPEC.md", product.SPEC_TEXT),), tailor=_own_spec),
    RealMission(
        "2.6", "Lock the secrets out",
        "Keys often leak by accident, through `git add .`. Close that door before you have any keys.",
        ["cd ~/my-product", "printf '.env\\nnode_modules/\\n*.log\\n' > .gitignore", 'echo "TEST_KEY=not-a-real-key" > .env',
         "git status      # .gitignore shows up, .env does not", 'git add . && git commit -m "Ignore secrets and generated files"',
         "git check-ignore -v .env"],
        "Paste the output of the last command",
        matches(r"\.gitignore:\d+:\S*\.env\s+\S*\.env", "I expect something like:  .gitignore:1:.env   .env")),
    RealMission(
        "2.7", "A copy that survives your laptop",
        "Until now everything is on one disk. GitHub holds a second copy, and later it will start your tests and deploys.",
        ["On github.com choose New repository, name it my-product, make it PRIVATE, and do NOT add a README, license or .gitignore "
         "(your folder already has a history; two different beginnings don't fit together).",
         "Log in once from the terminal: your GitHub password does not work for git. Easiest is GitHub's own tool, `gh` (cli.github.com). "
         "Run  gh auth login  and choose GitHub.com, HTTPS, and yes when it offers to log git in too.",
         "cd ~/my-product", "git remote add origin <the https address GitHub shows>", "git push -u origin main",
         "Reload the page on GitHub: your files, your history.", "git status -sb"],
        "Paste the first line of the last command (it contains nothing private)",
        matches(r"## main\.\.\.origin/main(?!.*ahead)",
                 "I expect:  ## main...origin/main      ('ahead' means: there are commits you have not pushed yet)")),
]

STAGES = [
    Stage(1, "The workbench", "A carpenter's bench: every tool in reach, nothing in the way.",
          "Move around a computer by typing, and set up your own machine so that agents can work on it.",
          "Programs are files; they read text and write text, and you can chain them.", "bash or zsh, Ubuntu (WSL) or macOS, apt or Homebrew, VS Code, tmux",
          lessons=[x for x in LESSONS if not x.startswith("git_")], missions=WORKBENCH_MISSIONS, game="`challenges`, `man`",
          sources=["wsl_files", "wsl_idle", "vscode_wsl", "vscode_mac", "brew_install", "brew_tiers", "macports", "icloud_desktop", "zsh_comments", "tmux_start"],
          yours="a computer where your product has its place, and starting work takes one word"),
    Stage(2, "The safety net", "A climber's rope: you dare the hard move because a fall is cheap.",
          "Save, compare, undo and branch without fear, and know what git does underneath.",
          "Snapshots named by their content. Work on a branch, look, then merge.", "git, GitHub",
          lessons=[x for x in LESSONS if x.startswith("git_") and x != "git_worktree"], drills=["g1", "g2", "g3", "g4"], missions=SAFETY_MISSIONS,
          sources=["git_objects_book", "github_email", "github_auth", "github_add_code", "github_secrets"],
          game="every `agent run` commits to a branch in ~/company/product/code",
          yours="your spec on one page and your first web page, safe on GitHub",
          example="the spec of the sealed letter, and a page that shows its three steps"),
    Stage(3, "Directing agents", "A film director: you don't act, you make sure everyone knows the scene.",
          "Get good work from coding agents on purpose, not by luck.",
          "Clear goals, the right context, small steps, limits on what may be touched.",
          "Claude Code: CLAUDE.md, plan mode, permissions, hooks, worktrees",
          lessons=["git_worktree"], drills=["d1", "d2", "d3", "d4", "d5", "d6"], missions=AGENT_MISSIONS,
          ideas=["context", "context_engineering", "agents_md", "task_decomposition", "plan_mode", "guardrails", "hooks", "parallel_agents",
                 "worktrees", "token"],
          sources=["cc_quickstart", "cc_memory", "cc_best", "cc_permissions", "cc_hooks", "cc_worktrees", "cc_costs", "agent_wipe"],
          game="`spec`, `agent run`, `upgrade`: the same skills, with consequences",
          yours="agents that know your SPEC.md, can't touch your secrets, and build two pages at once",
          example="one agent writes who makes the planner, the other how to write a letter to yourself"),
    Stage(4, "Trusting the work", "A vault with two keys: the one who does the work is not the one who checks it.",
          "Know that work is right without redoing it.", "Evidence over claims: diffs, tests, automatic checks.",
          "a test runner, GitHub Actions, security review", game="`review`, tests.log, `upgrade tests`, `upgrade ci`",
          yours="a test for every rule and promise in your spec, the awkward cases first",
          example="the four cases of 'What opens': no letter may open too early, and none may stay shut by mistake"),
    Stage(5, "The product", "A restaurant: dining room (page), waiter (API), kitchen (server), pantry (database).",
          "Understand every part of a small web product, so you can direct the building of it.",
          "Request and response; one source of truth for data; never trust input.", "HTTP and curl, SQL and Postgres (Supabase)",
          yours="everything your product must remember in a database, and private data that never leaves the server",
          example="exams, days and letters are stored; a sealed letter is never sent to the screen"),
    Stage(6, "Going live", "A theatre: you rehearse on a stage before the audience comes in.",
          "Put it on the internet, and take a bad version back in a minute.",
          "Test and live are separate; secrets are not code; every release can be undone.", "Vercel, environment variables, a domain",
          yours="your product on its own address, for you and the first strangers",
          example="students who saw a short video can try the planner"),
    Stage(7, "Money and customers", "A shop till: it must be right every time, also when the queue is long.",
          "Take payments, send email, and see what people do.",
          "Machines send messages twice or late: plan for it. Collect only the data you need.",
          "Stripe (test mode first), webhooks, a mail service, analytics", game="`price`, `growth`, `metrics`",
          yours="find out what your users would pay for, and take the first payment",
          example="would students pay to let friends lock in a letter for them?"),
    Stage(8, "Keeping it alive", "A ship's watch: someone, or something, is always awake.",
          "Find out before your customers do, and recover.", "A backup you never restored is a hope, not a backup.",
          "logs, error tracking, alerts, tested backups, spending limits", game="incidents, `fix`",
          yours="backups you have really restored: nobody may lose what they trusted you with",
          example="no letter is ever lost"),
    Stage(9, "Autopilot", "A pilot: the plane flies itself, and you still decide where to land.",
          "Let routine work run by itself, with you at the points that matter.",
          "Automate what you understand; keep a human where it can't be undone.",
          "scripts, schedules, unattended agents, approval steps",
          yours="the work you repeat every day starts by itself, and asks you when it matters",
          example="the daily reminder and the comeback plan start by themselves"),
]
MISSIONS = {m.id: m for st in STAGES for m in st.missions}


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
    """The next one to do. Whoever is already further on is not sent back to an earlier stage."""
    todo = [m for m in MISSIONS.values() if m.id not in profile.course]
    reached = max((int(mid.split(".")[0]) for mid in profile.course), default=1)
    return next((m for m in todo if int(m.id.split(".")[0]) >= reached), todo[0] if todo else None)


def finish(profile, mission: RealMission, pasted: str) -> str:
    """Check the proof. Returns "" and records the mission, or says what is wrong."""
    problem = mission.check(pasted.strip()) if pasted.strip() else "Nothing pasted."
    if not problem and mission.id == "1.1":
        profile.machine = machine_of(pasted)                # also when done again, on another computer
    if not problem and mission.id not in profile.course:
        profile.course.append(mission.id)
    return problem
