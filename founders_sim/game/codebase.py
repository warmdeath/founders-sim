"""The product's source code: a real (simulated) git repository in product/code.

Every agent run commits its work on its own branch, `agent/<run>`. A review
commits the fixes on that branch. `merge` brings the branch into `main` and
releases it. So what the game calls 'a bug the agent left' is a line of code
you can find with `git diff main...agent/run_001`.

The code is written from templates, not by a model, and it is never executed.
Nothing here uses game.rng, and git trouble (a deleted .git, half-finished
merges) never stops the game: the worst case is a note.
"""
from __future__ import annotations

import re

from ..shell import gitcmd
from ..shell.gitcore import GitError, Repo
from ..vfs import COMPANY, HOME, VFSError

CODE = f"{COMPANY}/product/code"
FOUNDER = ("Founder", "founder@company.example")
GITIGNORE = "# Files git must never save: secrets, and things a program can make again\n.env\n__pycache__/\n*.log\n"

# What each bug looks like in code: text of the bug -> (as the agent wrote it, as it should be).
# {n} makes the function name unique inside the file.
BUGS: dict[str, tuple[str, str]] = {
    # logic
    "edge case: empty input crashes the importer": (
        "def import_rows{n}(rows):\n    header = rows[0]\n    return [dict(zip(header, row)) for row in rows[1:]]\n",
        "def import_rows{n}(rows):\n    if not rows:\n        return []\n    header = rows[0]\n    return [dict(zip(header, row)) for row in rows[1:]]\n"),
    "off-by-one in pagination": (
        "def page{n}(items, number, size=20):\n    start = number * size\n    return items[start:start + size]      # number starts at 1\n",
        "def page{n}(items, number, size=20):\n    start = (number - 1) * size\n    return items[start:start + size]      # number starts at 1\n"),
    "wrong rounding of totals": (
        "def total{n}(prices):\n    return sum(round(p) for p in prices)\n",
        "def total{n}(prices):\n    return round(sum(prices), 2)\n"),
    "state not saved when the user goes back": (
        "def go_back{n}(state, history):\n    return history.pop()\n",
        "def go_back{n}(state, history):\n    save(state)\n    return history.pop()\n"),
    "time zones ignored in due dates": (
        "def is_due{n}(item):\n    return item.due < datetime.now()\n",
        "def is_due{n}(item):\n    return item.due < datetime.now(timezone.utc)\n"),
    "duplicate records created on retry": (
        "def store{n}(db, record):\n    db.insert(record)\n",
        "def store{n}(db, record):\n    db.insert_or_update(record, key=\"request_id\")\n"),
    "error message shown but action still executed": (
        "def submit{n}(form):\n    if not form.valid:\n        show_error(form.problem)\n    save(form)\n",
        "def submit{n}(form):\n    if not form.valid:\n        show_error(form.problem)\n        return\n    save(form)\n"),
    # conflict
    "two agents edited the same module - one change overwrote the other": (
        "def settings{n}():\n    return {\"language\": \"it\"}\n\n\ndef settings{n}():      # added by the second agent\n    return {\"theme\": \"dark\"}\n",
        "def settings{n}():\n    return {\"language\": \"it\", \"theme\": \"dark\"}\n"),
    "agents chose different data formats for the same field": (
        "def write_date{n}(record, day):\n    record[\"date\"] = day.strftime(\"%d/%m/%Y\")\n\n\ndef read_date{n}(record):\n    return date.fromisoformat(record[\"date\"])\n",
        "def write_date{n}(record, day):\n    record[\"date\"] = day.isoformat()\n\n\ndef read_date{n}(record):\n    return date.fromisoformat(record[\"date\"])\n"),
    "duplicate helper functions that disagree": (
        "def clean_name{n}(text):\n    return text.strip().lower()\n\n\ndef normalize_name{n}(text):\n    return text.strip().title()\n",
        "def clean_name{n}(text):\n    return text.strip().lower()\n"),
    # hallucination
    "report claims 'all tests pass' but a suite was never run": (
        "@skip(\"flaky, passes locally\")\ndef check_everything{n}():\n    assert run_full_suite()\n",
        "def check_everything{n}():\n    assert run_full_suite()\n"),
    "calls an API method that does not exist in the library": (
        "def sync_customers{n}(client, customers):\n    client.bulk_upsert_smart(customers)\n",
        "def sync_customers{n}(client, customers):\n    for customer in customers:\n        client.update(customer)\n"),
    "invented a config option; the feature silently does nothing": (
        "def connect{n}(make_client):\n    return make_client(auto_retry_mode=\"smart\")\n",
        "def connect{n}(make_client):\n    return make_client(retries=3)\n"),
    "says an edge case is 'handled' - no such code exists": (
        "def upload{n}(file):\n    # large files are handled\n    return send(file)\n",
        "def upload{n}(file):\n    if file.size > MAX_SIZE:\n        raise TooLarge(file.name)\n    return send(file)\n"),
    # security
    "user input reaches a database query unescaped": (
        "def find_user{n}(db, name):\n    return db.execute(f\"SELECT * FROM users WHERE name = '{name}'\")\n",
        "def find_user{n}(db, name):\n    return db.execute(\"SELECT * FROM users WHERE name = ?\", [name])\n"),
    "secret key written into the code": (
        "def payment_client{n}():\n    return connect(api_key=\"sk_live_EXAMPLE_not_a_real_key\")\n",
        "def payment_client{n}():\n    return connect(api_key=os.environ[\"PAYMENT_KEY\"])\n"),
}
FAKE_CALL = "    client.auto_sync_all()\n"
REAL_CALL = "    client.save(result)\n"


def open_code(s) -> Repo | None:
    if not s.fs.is_file(f"{CODE}/.git/HEAD"):
        return None
    holder: list = []
    repo = Repo(s.fs, CODE, gitcmd.clock(s, holder))
    holder.append(repo)
    return repo


def ensure(s) -> Repo:
    """Open the code repository, creating it (new game, old save, or someone deleted .git)."""
    repo = open_code(s)
    if repo and repo.branch("main"):
        return repo
    g, fs = s.game, s.fs
    fs.mkdir(CODE + "/src", parents=True)
    if not fs.exists(gitcmd.GITCONFIG):
        fs.write(gitcmd.GITCONFIG, f"[user]\n\tname = {FOUNDER[0]}\n\temail = {FOUNDER[1]}\n[init]\n\tdefaultBranch = main\n")
    start = {".gitignore": GITIGNORE,
             "README.md": f"# {g.company}\n\nThe code of our product. Each folder in src/ is one feature.\n",
             "src/app.py": f"\"\"\"{g.company}: starts the app and loads every feature folder.\"\"\"\n\nfrom loader import load_features\n\n\n"
                           "def main():\n    app = load_features(\"src\")\n    app.run()\n\n\nif __name__ == \"__main__\":\n    main()\n"}
    for name, text in start.items():
        if not fs.exists(f"{CODE}/{name}"):
            fs.mkdir(f"{CODE}/{name}".rpartition("/")[0], parents=True)
            fs.write(f"{CODE}/{name}", text)
    Repo.init(fs, CODE)
    repo = open_code(s)
    assert repo is not None
    snap = {p: (mode, repo.write_blob(text)) for p, (mode, text) in repo.worktree().items()}
    repo.write_index(snap)
    sha = repo.write_commit(repo.write_tree(snap), [], "First commit: an empty app", FOUNDER)
    repo.set_branch("main", sha, "commit (initial): First commit: an empty app")
    return repo


# -------------------------------------------------------------- writing code
def branch_of(run) -> str:
    return f"agent/{run.id}"


def _words(text: str) -> str:
    return "_".join(re.findall(r"[a-z]+", text.lower())[:4]) or "step"


def _free(name: str, text: str) -> str:
    """'' or '_2', '_3'...: the first suffix not used in this file yet."""
    n = 1
    while f"def {name}{'' if n == 1 else f'_{n}'}(" in text:
        n += 1
    return "" if n == 1 else f"_{n}"


def write_code(repo: Repo, run, title: str, tasks: list[str], n_files: int) -> dict[str, str]:
    """The files this run adds or extends, bugs included: path -> content."""
    folder = f"src/{run.feature}"
    snap = repo.snapshot(repo.branch("main"))

    def current(path: str, fresh: str) -> str:
        return repo.blob(snap[path][1]) if path in snap else fresh
    core_path, api_path, test_path = f"{folder}/core.py", f"{folder}/api.py", f"tests/test_{run.feature}.py"
    core = current(core_path, f"\"\"\"{title}: the rules.\"\"\"\n")
    tests = current(test_path, f"\"\"\"Checks for: {title}\"\"\"\n")
    steps = []
    for task in tasks[:4]:
        name = _words(task)
        name += _free(name, core)
        steps.append(name)
        core += f"\n\ndef {name}(data):\n    \"\"\"{task[:70]}\"\"\"\n    data[\"done\"].append(\"{name}\")\n    return data\n"
        tests += f"\n\ndef test_{name}():\n    assert \"{name}\" in {name}({{\"done\": []}})[\"done\"]\n"
    for bug in run.bugs:
        bad = BUGS.get(bug.text, ("", ""))[0]
        if bad:
            name = re.search(r"def (\w+)\{n\}", bad).group(1)
            core += "\n\n" + bad.replace("{n}", _free(name, core))
    api = current(api_path, f"\"\"\"{title}: what the rest of the app may call.\"\"\"\n\nfrom .core import *\n")
    name = f"handle_{run.feature}"
    name += _free(name, api)
    fake = any(b.kind == "hallucination" for b in run.bugs)
    api += (f"\n\ndef {name}(client, data):\n    result = data\n" + "".join(f"    result = {x}(result)\n" for x in steps)
            + (FAKE_CALL if fake else REAL_CALL) + "    return result\n")
    out = {core_path: core, api_path: api, test_path: tests}
    extra = {"models": f"class {run.feature.title().replace('_', '')}:\n    def __init__(self, owner):\n        self.owner = owner\n        self.items = []\n",
             "utils": "def chunks(items, size):\n    for i in range(0, len(items), size):\n        yield items[i:i + size]\n",
             "views": f"def render(items):\n    if not items:\n        return \"Nothing here yet\"\n    return \"\\n\".join(str(x) for x in items)\n",
             "sync": "def changed_since(items, moment):\n    return [x for x in items if x.updated > moment]\n"}
    for name in list(extra)[:max(0, n_files - 2)]:
        path = f"{folder}/{name}.py"
        if path not in snap:
            out[path] = f"\"\"\"{title}: {name}.\"\"\"\n\n\n{extra[name]}"
    return out


# --------------------------------------------------- hooks called by the game
def quietly(fn):
    """The code repository is a teaching view: if the player broke it, the game goes on."""
    def wrapped(*args):
        try:
            return fn(*args)
        except (GitError, VFSError) as exc:
            args[0].game.flags["code_trouble"] = 1
            args[0].note(f"(git in product/code is broken: {str(exc)[:120]}. The game goes on without it.)")
            return ""
    wrapped.__name__, wrapped.__doc__ = fn.__name__, fn.__doc__
    return wrapped


@quietly
def record_run(s, run, tasks: list[str], n_files: int) -> str:
    """Commit the agents' work on its own branch; returns stat + diff (saved as diff.patch)."""
    repo = ensure(s)
    title = s.game.features[run.feature].title
    files = write_code(repo, run, title, tasks or [f"Build {title}"], n_files)
    main = repo.branch("main")
    repo._drop(f"refs/heads/{branch_of(run)}")
    repo.commit_on_branch(branch_of(run), main, files, f"{title}: work by {run.agents} agent(s) ({run.id})",
                          (f"agent ({run.model})", "agent@company.example"))
    return diff_text(repo, run)


def diff_text(repo: Repo, run) -> str:
    main, tip = repo.branch("main"), repo.branch(branch_of(run))
    if not main or not tip:
        return ""
    old, new = repo.snapshot(repo.merge_base(main, tip)), repo.snapshot(tip)
    text = gitcmd.blob_text(repo)
    return "\n".join(gitcmd.stat(old, new, text) + [""] + gitcmd.patch(old, new, text)) + "\n"


@quietly
def commit_fixes(s, run, found) -> str:
    """A review fixes what it found - as one more commit on the agent's branch."""
    repo = open_code(s)
    tip = repo.branch(branch_of(run)) if repo else None
    if not tip or not found:
        return ""
    snap = repo.snapshot(tip)
    core_path, api_path = f"src/{run.feature}/core.py", f"src/{run.feature}/api.py"
    if core_path not in snap or api_path not in snap:
        return ""
    core, api = repo.blob(snap[core_path][1]), repo.blob(snap[api_path][1])
    before = (core, api)
    for bug in found:
        bad, good = BUGS.get(bug.text, ("", ""))
        for n in ["", *(f"_{i}" for i in range(2, 30))]:
            if bad and bad.replace("{n}", n) in core:
                core = core.replace(bad.replace("{n}", n), good.replace("{n}", n), 1)
                break
    if not any(b.kind == "hallucination" and not b.found for b in run.bugs):
        api = api.replace(FAKE_CALL, REAL_CALL)
    if (core, api) == before:
        return ""
    message = f"Review of {run.id}: fix {len(found)} problem(s)\n\n" + "\n".join(f"- {b.text}" for b in found)
    repo.commit_on_branch(branch_of(run), tip, {core_path: core, api_path: api}, message, FOUNDER)
    if repo.head_branch() == branch_of(run) and repo.index() != repo.snapshot(repo.head()):
        s.note(f"(You are on {branch_of(run)} in product/code with unsaved changes, so your files there are now older than the review's "
               "commit. `git status` shows it; `git restore --staged --worktree .` takes the reviewed version and drops your changes.)")
    return diff_text(repo, run)


@quietly
def ship(s, run) -> str:
    """Bring the agent's branch into main (what `merge` does before releasing)."""
    repo, branch = open_code(s), branch_of(run)
    if repo is None or repo.branch(branch) is None:
        return ""                                       # old save, or the player already merged and deleted it
    title = s.game.features[run.feature].title
    trouble, both = repo.merge_into("main", branch, f"Merge branch '{branch}'\n\n{title}", FOUNDER)
    if trouble:
        s.note(f"(Released - but in product/code git could not merge {branch} into main: {trouble}. "
               f"Tidy up there and run: git merge {branch})")
        return ""
    if both:
        s.note(f"(Two branches changed the same lines of {', '.join(both)}. The agent kept both versions. By hand you would get a "
               "merge conflict and choose: `man git`.)")
    if repo.head_branch() != branch:
        repo._drop(f"refs/heads/{branch}")              # merged branches get deleted; their commits stay in main
        repo._drop(f"logs/refs/heads/{branch}")
    return branch


@quietly
def throw_away(s, run) -> str:
    repo, branch = open_code(s), branch_of(run)
    if repo is None or repo.branch(branch) is None or repo.head_branch() == branch:
        return ""
    repo._drop(f"refs/heads/{branch}")
    return branch


def after_git(s, line: str) -> None:
    """You merged an agent's branch yourself? Merging and releasing are two different things."""
    if re.search(r"\bgit (commit|merge|revert|restore|switch)\b", line):
        s.learn("version_control")
        if s.profile.term_status("version_control") != "mastered":
            s.credit("version_control")
    found = re.search(r"\bgit merge\b.*\bagent/(run_\d+)", line)
    run = next((r for r in s.game.runs if found and r.id == found.group(1)), None)
    if run is None or run.merged or run.discarded or s.game.flag(f"told_{run.id}"):
        return
    repo = open_code(s)
    if repo and repo.head_branch() == "main" and repo.branch("main"):
        subjects = [repo.commit(x)["subject"] for x in repo.ancestors(repo.branch("main"))]
        if any(f"({run.id})" in x for x in subjects):
            s.game.flags[f"told_{run.id}"] = 1
            s.note(f"(The code is in main now, but customers don't have it yet: merging is not releasing. `merge {run.id}` releases it.)")
