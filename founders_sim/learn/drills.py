"""Git drills: four small disasters, each in its own practice repository.

They are challenges (see missions.py) that can also be started on demand with
`course drill g1`. Each `setup_*` builds agents/practice/<name>/ from scratch,
inside the virtual filesystem.
"""
from __future__ import annotations

from ..shell import gitcmd
from ..shell.gitcore import Repo

FOUNDER = ("Founder", "founder@company.example")
AGENT = ("agent", "agent@company.example")
CART = "def total(prices, discount):\n    amount = sum(prices)\n    amount = amount - discount\n    return round(amount, 2)\n"
TAX = "TAX = 0.22\n\n\n"
PRICES = 'PLAN = "Basic"\nPRICE = 9\nTRIAL_DAYS = 14\n'
KEY = "mk_live_EXAMPLE_7731"


def folder(s, name: str) -> str:
    return s.path(f"agents/practice/{name}")


def fresh(s, name: str) -> Repo:
    path = folder(s, name)
    if s.fs.exists(path):
        s.fs.remove(path)
    if s.shell and (s.shell.cwd + "/").startswith(path + "/"):
        s.shell.cwd = s.path("agents")                   # don't leave the player in a deleted folder
    s.fs.mkdir(path, parents=True)
    holder: list = []
    repo = Repo.init(s.fs, path, gitcmd.clock(s, holder))
    holder.append(repo)
    return repo


def save(repo: Repo, files: dict, message: str, who=AGENT) -> str:
    for path, text in files.items():
        repo.put_file(path, "100644", text)
    snap = {p: (m, repo.write_blob(t)) for p, (m, t) in repo.worktree().items()}
    repo.write_index(snap)
    sha = repo.write_commit(repo.write_tree(snap), [x for x in [repo.head()] if x], message, who)
    repo.move_head(sha, f"commit: {message}")
    return sha


def opened(s, name: str) -> Repo | None:
    path = folder(s, name)
    return Repo(s.fs, path) if s.fs.is_file(path + "/.git/HEAD") else None


# --------------------------------------------------- g1: which commit did it?
def setup_culprit(s) -> None:
    repo = fresh(s, "shop")
    save(repo, {"cart.py": CART, "README.md": "# Shop\n"}, "Start the shop", FOUNDER)
    save(repo, {"mail.py": "def greet(name):\n    return f\"Ciao {name}\"\n"}, "Add welcome mail")
    save(repo, {"cart.py": TAX + CART}, "Add the tax rate")
    save(repo, {"cart.py": TAX + CART.replace("amount - discount", "amount + discount")}, "Tidy up formatting")
    save(repo, {"mail.py": "def greet(name):\n    return f\"Ciao {name}!\"\n"}, "Friendlier welcome mail")
    save(repo, {"README.md": "# Shop\n\nRun: python3 cart.py\n"}, "Explain how to run it")


def check_culprit(s, answer: str) -> bool:
    repo = opened(s, "shop")
    answer = answer.strip().lower()
    if not repo or len(answer) < 4 or not repo.head():
        return False
    bad = next((x for x in repo.ancestors(repo.head()) if repo.commit(x)["subject"] == "Tidy up formatting"), "")
    return bool(bad) and bad.startswith(answer)


# -------------------------------------------------------- g2: the lost commit
def setup_lost(s) -> None:
    repo = fresh(s, "lost")
    first = save(repo, {"notes.md": "# Launch plan\n"}, "Start the plan", FOUNDER)
    save(repo, {"notes.md": "# Launch plan\n\n1. Call the ten people who asked for it\n", "launch.md": "Launch on Tuesday, 9:00\n"},
         "Two days of launch planning", FOUNDER)
    gitcmd.hard_reset(repo, first)
    repo.move_head(first, "reset: moving to HEAD~1")


def check_lost(s, answer: str) -> bool:
    repo = opened(s, "lost")
    return bool(repo and s.fs.is_file(repo.root + "/launch.md") and "launch.md" in repo.snapshot(repo.head()))


# -------------------------------------------------- g3: the secret in the past
def setup_secret(s) -> None:
    repo = fresh(s, "leak")
    save(repo, {"app.py": "import os\n\nKEY = os.environ[\"MAIL_KEY\"]\n"}, "Start the app", FOUNDER)
    save(repo, {"send.py": f"KEY = \"{KEY}\"\n\n\ndef send(to):\n    post(KEY, to)\n"}, "Make sending work")
    save(repo, {"send.py": "from app import KEY\n\n\ndef send(to):\n    post(KEY, to)\n"}, "Clean up")
    save(repo, {"README.md": "# Mailer\n"}, "Add a readme")


# ------------------------------------------------------------ g4: a conflict
def setup_conflict(s) -> None:
    repo = fresh(s, "prices")
    base = save(repo, {"prices.py": PRICES}, "Start with one plan", FOUNDER)
    repo.commit_on_branch("agent/longer-trial", base, {"prices.py": PRICES.replace("DAYS = 14", "DAYS = 30")}, "Trial of 30 days", AGENT)
    save(repo, {"prices.py": PRICES.replace("PRICE = 9", "PRICE = 12")}, "Raise the price to 12", FOUNDER)


def check_conflict(s, answer: str) -> bool:
    repo = opened(s, "prices")
    if not repo or not repo.head() or repo.unmerged():
        return False
    snap = repo.snapshot(repo.head())
    text = repo.blob(snap["prices.py"][1]) if "prices.py" in snap else ""
    merged = any(len(repo.commit(x)["parents"]) > 1 for x in repo.ancestors(repo.head()))
    return merged and "PRICE = 12\n" in text and "TRIAL_DAYS = 30\n" in text and "<<<<" not in text and "====" not in text
