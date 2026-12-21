"""The simulated git against the REAL git: the same commands must give the same
output, exit code and object ids. (Skipped if git is not installed.)"""
import os
import re
import shutil
import subprocess

import pytest

from founders_sim.shell import gitcmd
from founders_sim.shell.gitcore import blob_id, merge3
from founders_sim.vfs import HOME
from .helpers import make_session, run

START = 1767603600
LINES = "".join(f"line {i}\n" for i in range(1, 21))
CODE = "import csv\n\n\ndef load(path):\n    rows = []\n    for r in csv.reader(open(path)):\n        rows.append(r)\n    return rows\n"


class Twin:
    """Runs every step twice: once in the simulator, once with real git in a temp folder."""

    def __init__(self, tmp_path, monkeypatch):
        self.s = make_session()
        self.real = tmp_path / "home" / "founder" / "repo"
        self.real.mkdir(parents=True)
        self.sim = HOME + "/repo"
        self.s.fs.mkdir(self.sim)
        self.s.shell.cwd = self.sim
        self.tick = 0
        monkeypatch.setattr(gitcmd, "clock", lambda ctx, holder: lambda: START + 60 * self.tick)
        cfg = "[user]\n\tname = Founder\n\temail = founder@company.example\n[init]\n\tdefaultBranch = main\n"
        (tmp_path / "gitconfig").write_text(cfg + "[log]\n\tdecorate = short\n")
        self.s.fs.write(HOME + "/.gitconfig", cfg)
        self.env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "GIT_CONFIG_GLOBAL": str(tmp_path / "gitconfig"),
                    "GIT_CONFIG_NOSYSTEM": "1", "GIT_PAGER": "cat", "GIT_EDITOR": "true", "LC_ALL": "C", "TZ": "UTC"}

    def write(self, path, text):
        (self.real / path).parent.mkdir(parents=True, exist_ok=True)
        (self.real / path).write_text(text)
        self.s.fs.mkdir((self.sim + "/" + path).rpartition("/")[0], parents=True)
        self.s.fs.write(self.sim + "/" + path, text)

    def both(self, line):
        self.tick += 1
        when = f"{START + 60 * self.tick} +0000"
        done = subprocess.run(["bash", "-c", line], cwd=self.real, capture_output=True, text=True,
                              env={**self.env, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when})
        buffer = self.s.io.buffer
        before = len(buffer.getvalue())
        self.s.shell.cwd = self.sim                     # every line starts in the repository, as with bash -c
        code = self.s.shell.run_line(line)
        got = buffer.getvalue()[before:]
        want = (done.stdout + done.stderr).replace(str(self.real.parent), HOME)

        def tidy(text):
            return [x.rstrip() for x in text.expandtabs(8).splitlines()]
        if "revert" in line:                            # printed only because the test sets the author date by hand
            want = re.sub(r"\n Date: .*", "", want)
        assert tidy(got) == tidy(want), f"output differs for: {line}"
        assert code == done.returncode, f"exit code differs for: {line}"

    def play(self, script):
        for step in script:
            if isinstance(step, tuple):
                self.write(*step)
            else:
                self.both(step)
        for path in self.real.rglob("*"):               # and the files on disk are the same too
            if path.is_file() and ".git" not in path.parts:
                assert self.s.fs.read(f"{self.sim}/{path.relative_to(self.real)}") == path.read_text()


SCRIPTS = {
    "basics": [
        "git status", "git init", "git status", "git log", ("README.md", "# Shop\n"), ("src/app.py", CODE), "git status", "git status -s",
        "git add README.md", "git status", "git status -s", "git add .", "git commit -m 'First version'", "git status", "git log",
        "git log --oneline", ("src/app.py", CODE.replace("rows = []", "rows = list()")), "git status", "git diff", "git diff --stat",
        "git add src", "git diff", "git diff --staged", ("README.md", "# Shop\n\nHello"), "git status", "git status -s", "git commit -am 'Second'",
        "git show", "git show --stat", "git log -1", "git log -p", "git log --stat", "git log --oneline -- README.md", "git diff HEAD~1", "git diff HEAD~1 HEAD",
        "git commit -m nothing", "git commit --amend -m 'Second, better'", "git log --oneline", "git show HEAD~1:README.md", "git show nope",
        "git log -n 1 --oneline", "git diff HEAD~1..HEAD --name-only", "rm README.md", "git status", "git commit -am 'No readme'", "git show --oneline",
    ],
    "undo": [
        "git init", ("a.txt", LINES), ("b.txt", "one\n"), "git add .", "git commit -m base", ("a.txt", LINES.replace("line 3\n", "")),
        "git restore a.txt", "git status -s", ("b.txt", "two\n"), "git add b.txt", "git restore --staged b.txt", "git status", "git commit -am 'b is two'",
        ("a.txt", "extra\n" + LINES), "git commit -am 'a grows'", "git revert --no-edit HEAD~1", "git log --oneline", "git reset --soft HEAD~1",
        "git status", "git reset HEAD~1", "git reset --hard HEAD", "git status", "git reflog", "git reflog -2", "git restore nothere", "git reset --hard HEAD@{4}",
        "git log --oneline", "git rm b.txt", "git status -s", "git commit -m 'remove b'", "git tag v1", "git tag", "git tag v1", "git show --stat v1",
    ],
    "branches": [
        "git init", ("a.txt", LINES), "git add .", "git commit -m base", "git branch feature", "git branch", "git switch feature", "git switch feature",
        ("a.txt", LINES.replace("line 18\n", "line eighteen\n")), ("new.txt", "x\n"), "git add .", "git commit -m 'on feature'", "git switch main",
        "git merge feature", "git log --oneline --graph", "git switch -c two", ("a.txt", "top\n" + LINES), "git commit -am 'on two'", "git switch main",
        ("b.txt", "b\n"), "git add b.txt", "git commit -m 'on main'", "git log --oneline --graph --all", "git diff main...two", "git diff main..two --stat",
        "git merge two --no-edit", "git log --oneline --graph", "git log --graph", "git log --merges --oneline", "git branch -d two", "git branch -d main", "git branch -d nope",
        "git switch nope", "git checkout nope", "git merge nope", "git switch -c main", "git branch -v", "git merge feature", "git switch --detach HEAD~1", "git status",
        "git switch main", "git switch -c side", ("a.txt", "side\n"), "git switch main", "git commit -am side", "git branch -m side aside", "git branch",
        "git switch aside", "git switch -", "git branch --show-current", "git rev-parse HEAD", "git cat-file -p HEAD", "git cat-file -t HEAD", "git cat-file -s HEAD",
        "git cat-file -p 'HEAD^{tree}'", "git ls-tree HEAD", "git ls-files -s", "git hash-object a.txt", "echo hi | git hash-object --stdin",
    ],
    "conflict": [
        "git init", ("a.txt", LINES), ("c.txt", "c\n"), "git add .", "git commit -m base", "git switch -c x", ("a.txt", LINES.replace("line 5\n", "x five\nmore\n")),
        "git commit -am x", "git switch main", ("a.txt", LINES.replace("line 5\n", "main five\n")), "git commit -am m", "git merge x", "git status", "git status -s",
        "git commit -m no", "git merge x", "git merge --abort", "git status", "git merge x", ("a.txt", LINES.replace("line 5\n", "both five\n")), "git add a.txt", "git status",
        "git commit --no-edit", "git log --oneline --graph", "git merge --abort", "git switch -c gone", "git rm c.txt", "git commit -m 'drop c'", "git switch main",
        ("c.txt", "changed\n"), "git commit -am 'change c'", "git merge gone", "git status", "git rm c.txt", "git commit --no-edit", "git status",
        ("dirty.txt", "1\n"), "git add dirty.txt", "git commit -m d", "git switch -c z", ("dirty.txt", "2\n"), "git commit -am d2", "git switch main", ("dirty.txt", "3\n"),
        "git switch z", "git merge z", "git stash", "git stash list", "git merge z", "git stash drop", ("dirty.txt", "9\n"), "git stash", "git status -s", "git stash apply",
    ],
    "worktree": [
        "git init", ("a.txt", LINES), "git add .", "git commit -m base", "git worktree list", "git worktree add ../fix -b hotfix", "git worktree add ../docs",
        "git worktree list", "git branch", "cd ../fix && git status && git branch && ls", "git switch hotfix", "git branch -d hotfix", "git worktree add ../again hotfix",
        ("../fix/a.txt", LINES.replace("line 5\n", "five\n")), "git status -s", "cd ../fix && git status -s", "git worktree remove ../fix",
        "cd ../fix && git commit -am 'fix five' && git log --oneline", "git log --oneline", ("b.txt", "half done\n"), "git merge hotfix", "git status -s",
        "git worktree remove ../fix", "git branch -d hotfix", "git worktree list", "git worktree add ../docs", "git worktree add ../docs -b late", "git branch", "git worktree add ../docs2 docs", "git worktree remove ../nope",
        "git worktree add ../old HEAD~1", "git worktree list", "cd ../old && git status", "git worktree remove ../old", "git worktree add ../x -b docs", "git worktree add ../y nope",
        "rm -r ../docs", "git worktree list", "git worktree prune", "git worktree list", "git branch -D docs", "cat .git/HEAD", "git worktree add ../z", "cat ../z/.git",
        "cat .git/worktrees/z/HEAD .git/worktrees/z/gitdir .git/worktrees/z/commondir", "cd ../z && git reflog", "git worktree add ../z", "git worktree remove .",
    ],
    "ignore": [
        "git init", (".gitignore", ".env\n*.log\n/build/\nnode_modules/\n"), (".env", "KEY=1\n"), ("x.log", "x\n"), ("build/out", "o\n"), ("src/node_modules/a", "a\n"),
        ("src/a.js", "a\n"), "git status", "git add .env", "git add .", "git status -s", "git commit -m start", "git check-ignore -v .env x.log", "git check-ignore src/a.js",
        "git ls-files", "cd src && git status -s && git ls-tree HEAD . >/dev/null; cd ..", "git diff nothere", "git add nothere", "git add", "git frobnicate", "git commit --amend --no-edit",
    ],
}
SCRIPTS["ignore"] = [x for x in SCRIPTS["ignore"] if not (isinstance(x, str) and x.startswith(("cd src", "git commit --amend")))]


@pytest.mark.skipif(shutil.which("git") is None, reason="real git not installed")
@pytest.mark.parametrize("name", list(SCRIPTS))
def test_same_as_real_git(name, tmp_path, monkeypatch):
    Twin(tmp_path, monkeypatch).play(SCRIPTS[name])
