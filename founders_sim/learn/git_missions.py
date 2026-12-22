"""Library shelf t2: git by hand, on the learner's own computer, in ~/my-product.

Optional since the course has two pillars (see roadmap.py). The same safety net without a
terminal is stage 2, in app_missions.py.
"""
from __future__ import annotations

import re
from dataclasses import replace

from ..shell.gitcore import _tree_bytes, blob_id, object_id
from . import product
from .roadmap_types import HELLO, On, RealMission, equals, matches

README_TEXT = "# My product\n"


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
    """Mission t2.5 for the learner's own product: questions to answer instead of a finished spec."""
    write = ["cd ~/my-product && nano SPEC.md      # paste the file below",
             "Replace every line that starts with ? with your answer. Short is fine; guesses are fine, you can change them later. "
             "Do this yourself: an agent can write sentences, but it does not know what you want.",
             "Stuck on a question? See how the exam planner answers it. In the game, type:  course example",
             "grep -n '^?' SPEC.md      # shows the questions still open; no output = done"]
    return replace(mission, steps=write + mission.steps[1:], files=(("SPEC.md", product.spec_for(own)),), example=product.SPEC_TEXT)


SAFETY_MISSIONS = [
    RealMission(
        "t2.1", "Give git a name, without giving away your email",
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
        "t2.2", "Your product's first commit",
        "This folder becomes your real product. Every later stage of the course builds on it.",
        ["mkdir -p ~/my-product && cd ~/my-product", "git init", 'echo "# My product" > README.md',
         "git status      # read it: desk, box or shelf?", "git add README.md", 'git commit -m "Start"', "git rev-parse 'HEAD^{tree}'"],
        "Paste the long id the last command printed. (Your commit id is yours alone, but this one is the id of the CONTENT, "
        "so the game knows what it must be.)",
        equals(readme_tree(), "Not the id I expect. The commit must hold exactly one file, README.md, with the one line '# My product'. "
                               "Look with `git ls-tree HEAD` and `cat README.md`.")),
    RealMission(
        "t2.3", "Open the box",
        "Git stops being magic once you have seen that it is a folder of files.",
        ["cd ~/my-product && ls .git", "cat .git/HEAD      # which branch am I on? a text file knows",
         "cat .git/refs/heads/main      # a branch: one id, nothing else", "git log --oneline      # the same id, shortened (if a long log fills the screen: q closes it)",
         "git cat-file -p HEAD      # a commit, opened", 'echo "hello founder" | git hash-object --stdin',
         "Type that last line here in the game too, and compare the two ids."],
        "Paste the id of 'hello founder'",
        equals(blob_id(HELLO), "Different text gives a different id. Type exactly:  echo \"hello founder\" | git hash-object --stdin")),
    RealMission(
        "t2.4", "Fire drill: lose it, get it back",
        "The day you need this you will be scared. Do it once while nothing is at stake.",
        ["cd ~/my-product && git status      # must say 'working tree clean': this drill throws away unsaved work",
         'echo "one idea a day" > idea.txt && git add idea.txt && git commit -m "Add an idea"',
         "rm README.md && git status      # a file, gone", "git restore README.md      # and back",
         "git reset --hard HEAD~1 && ls      # the whole commit: gone?", "git reflog      # no: here it is",
         "git reset --hard 'HEAD@{1}' && ls      # back", "git reflog -1"],
        "Paste the output of the last command",
        matches(r"reset: moving to HEAD@\{1\}", "I expect a line ending in 'reset: moving to HEAD@{1}'. Look at `git reflog` to see where you are.")),
    RealMission(
        "t2.5", "A first page, on its own branch",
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
        "t2.6", "Lock the secrets out",
        "Keys often leak by accident, through `git add .`. Close that door before you have any keys.",
        ["cd ~/my-product", "printf '.env\\nnode_modules/\\n*.log\\n' > .gitignore", 'echo "TEST_KEY=not-a-real-key" > .env',
         "git status      # .gitignore shows up, .env does not", 'git add . && git commit -m "Ignore secrets and generated files"',
         "git check-ignore -v .env"],
        "Paste the output of the last command",
        matches(r"\.gitignore:\d+:\S*\.env\s+\S*\.env", "I expect something like:  .gitignore:1:.env   .env")),
    RealMission(
        "t2.7", "A copy that survives your laptop",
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
