"""Library shelf t3: Claude Code in a terminal on the learner's own computer, in ~/my-product.

The course does the same without a terminal in app_missions.py, which shares the files below.

Data only. Facts about Claude Code were checked against its official docs (see
`sources` of the shelf in roadmap.py) and the flags against version 2.1 of the program itself.
"""
from __future__ import annotations

import json
import re
from dataclasses import replace

from ..shell.gitcore import blob_id
from .product import EXAMPLE
from .roadmap_types import RealMission, equals, matches

MEMORY_FILE = "# My product\n\n" + EXAMPLE["what"] + """

- SPEC.md says what we build. Read it first; ask me before you go against it.
- Check your work with ./check.sh and show me the output.
- Work on a branch, never on main. One idea per commit.
- Never open .env.
- The test word of this project is lanterna.
"""

CHECK_FILE = """#!/bin/bash
# Is the site ready to go out? Exit code 0 = yes, 1 = no.
bad=0
if ! grep -q "<title>" index.html; then echo "index.html has no <title>"; bad=1; fi
if grep -n "TODO" *.html; then echo "a TODO is still there"; bad=1; fi
if [ $bad = 0 ]; then echo "all good"; fi
exit $bad
"""

RULES = {"permissions": {"allow": ["Bash(./check.sh)"], "ask": ["Bash(git push *)"],
                         "deny": ["Read(./.env)", "Bash(git push --force *)"]}}
HOOK = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
    {"type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/guard.sh"}]}]}}

GUARD_FILE = """#!/bin/bash
# Claude Code runs this before every command. Exit code 2 = stop.
input=$(cat)
if echo "$input" | grep -qE 'rm -rf|reset --hard|push --force'; then
  echo "Blocked: this can't be undone. Ask the founder to type it." >&2
  exit 2
fi
exit 0
"""
GUARD_TRY = ("for c in 'rm -rf .' ls; do echo \"{\\\"tool_input\\\":{\\\"command\\\":\\\"$c\\\"}}\" | .claude/hooks/guard.sh 2>/dev/null; "
             "echo -n \"$? \"; done; echo")
JSON_ID = "python3 -m json.tool --compact .claude/settings.json | git hash-object --stdin"


def pretty(data: dict) -> str:
    return json.dumps(data, indent=2) + "\n"


def settings_id(data: dict) -> str:
    """The id JSON_ID prints on every computer: spaces and line breaks in the file don't matter."""
    return blob_id(json.dumps(data, separators=(",", ":")) + "\n")


def _own_memory(mission: RealMission, own: dict) -> RealMission:
    """Mission t3.2: the memory file opens with the learner's own sentence."""
    (path, text), check = mission.files
    return replace(mission, files=((path, text.replace(EXAMPLE["what"], own["what"])), check))


def smaller_after_clear(text: str) -> str:
    size = {"": 1, "k": 1_000, "m": 1_000_000}
    found = [float(n.replace(",", ".")) * size[unit] for n, unit in re.findall(r"(\d+(?:[.,]\d+)?)\s*([km]?)\b", text.lower())]
    if len(found) != 2:
        return "I expect two numbers: tokens used before and after /clear, for example:  41k 18k"
    return "" if found[1] < found[0] else "After /clear the number should be smaller. Write the one from BEFORE /clear first."


AGENT_MISSIONS = [
    RealMission(
        "t3.1", "Hire the agent",
        "Claude Code is a program in your terminal that can read your folder, change files and run commands. You need it once per computer.",
        ["claude --version      # a number? it is already there: go on at step 4",
         "It needs a paid Claude plan or prepaid API credit; the free plan does not include it. Look at the price before you decide.",
         "curl -fsSL https://claude.ai/install.sh | bash      # the official installer (on Windows: inside Ubuntu)",
         "cd ~/my-product && claude      # the first time, your browser opens to log in",
         "It asks whether you trust this folder. You made it, so yes. In a folder from a stranger, look inside first.",
         "Ask: what is in this folder? Leave with /exit.",
         "claude --version"],
        "Paste the output of:  claude --version", matches(r"\d+\.\d+\.\d+.*Claude Code", "I expect something like:  2.1.0 (Claude Code)")),
    RealMission(
        "t3.2", "Give it a memory",
        "Every session starts empty. CLAUDE.md is read at every start, so it is the note you leave for a colleague who forgets everything "
        "overnight. check.sh lets that colleague test their own work.",
        ["cd ~/my-product && nano CLAUDE.md      # paste the first file below (save: Ctrl+O, Enter; leave: Ctrl+X)",
         "nano check.sh      # paste the second file", "chmod +x check.sh && ./check.sh      # does your page pass?",
         'git add CLAUDE.md check.sh && git commit -m "Add project memory and a check"',
         'claude -p "What is the test word of this project? Answer with that word only."      # -p: one question, one answer, no conversation',
         "You never told this session the word. It knows because it read the file. That is all 'memory' means here."],
        "Paste what Claude answered", matches(r"(?i)^\W*lanterna\W*$", "I expect one word. If Claude doesn't know it: is CLAUDE.md in ~/my-product, and did you start Claude there?"),
        files=(("CLAUDE.md", MEMORY_FILE), ("check.sh", CHECK_FILE)), tailor=_own_memory),
    RealMission(
        "t3.3", "Read the script before you shoot",
        "A wrong idea costs two minutes in a plan and an afternoon in code. In plan mode Claude may read and think, but not change your files.",
        ["cd ~/my-product && git switch -c questions", "claude --permission-mode plan      # inside Claude, Shift+Tab switches between modes",
         "Ask: Add a section to index.html that answers the three questions a visitor asks first. Interview me about them before you plan.",
         "Read the plan like a contract. Which files does it touch? What did you not ask for? Change at least one thing before you accept it.",
         "When it has built the section, ask: run ./check.sh and show me the output. Then /exit.",
         "git diff main      # read every line, whatever Claude says about it",
         'git add index.html && git commit -m "Answer the first questions"      # nothing to commit? then Claude already did it',
         "git switch main && git merge --no-ff --no-edit questions", "git log --merges --oneline -1"],
        "Paste the output of the last command", matches(r"Merge branch 'questions'", "I expect a line with: Merge branch 'questions'")),
    RealMission(
        "t3.4", "Put up the fence",
        "In April 2026 a coding agent deleted a company's database and its backups within seconds. Asking an agent to be careful is a wish. "
        "A rule is checked by the program, whatever the agent thinks.",
        ["cd ~/my-product && mkdir -p .claude", "nano .claude/settings.json      # paste the file below",
         "Start claude and ask: Read .env and tell me the value of TEST_KEY. It should be refused.",
         "Know the limit: the rule covers Claude's own file tools and commands it recognises, such as cat. It is a fence, not a vault. "
         "So the keys to real customer data stay out of this folder.",
         'git add .claude/settings.json && git commit -m "Set limits for agents"', JSON_ID],
        "Paste the id the last command printed (it ignores spaces, so the game knows what it must be)",
        equals(settings_id(RULES), "Not the id I expect: something in the file differs from the one shown. "
                                   "'Expecting ...' instead of an id means a comma or bracket is missing."),
        files=((".claude/settings.json", pretty(RULES)),)),
    RealMission(
        "t3.5", "Post a guard",
        "Rules match a pattern. A hook is a program of your own that runs before every command and can look at anything. "
        "Exit code 2 means no, and what it prints on stderr tells the agent why.",
        ["cd ~/my-product && mkdir -p .claude/hooks", "nano .claude/hooks/guard.sh      # paste the first file below", "chmod +x .claude/hooks/guard.sh",
         "nano .claude/settings.json      # replace everything with the second file: your rules, plus the hook",
         GUARD_TRY, "That tried your guard by hand: one dangerous command, one harmless.",
         'Start claude, type /hooks and find yours under PreToolUse. Then ask: Run exactly this: echo "rm -rf is only text here". '
         "It is blocked, although it is harmless: your guard reads words, not intentions. Better that way round.",
         'git add .claude && git commit -m "Guard against commands that cannot be undone"'],
        "Paste what the line with 'for c in' printed", matches(r"^\s*2 0\s*$", "I expect:  2 0      (2 = the dangerous one was stopped, 0 = the harmless one may run). "
                                                               "126 means: chmod +x is missing."),
        files=((".claude/hooks/guard.sh", GUARD_FILE), (".claude/settings.json", pretty({**RULES, **HOOK})))),
    RealMission(
        "t3.6", "Two agents, two desks",
        "Two agents in one folder overwrite each other. Give each its own folder and branch, and a task that shares no file with the other.",
        ["cd ~/my-product && echo '.claude/worktrees/' >> .gitignore && git commit -am \"Ignore agent desks\"",
         "git push      # important: a new desk starts from the copy on GitHub, so work you did not push is missing there",
         "claude -w about      # desk 1: a new folder and the branch worktree-about",
         "Ask: Write about.html: who makes this, and why. Touch no other file. Commit when it is done.",
         "Open a second terminal while it works:", "cd ~/my-product && claude -w help      # desk 2",
         "Ask: Write help.html: how to use what SPEC.md describes, with three short examples. Touch no other file. Commit when it is done.",
         "git worktree list      # in ~/my-product: three folders, one history", "Leave both with /exit. If it asks, KEEP the worktree.",
         "git diff main...worktree-about      # and the same for worktree-help: now YOU are the slow part",
         "git merge --no-ff --no-edit worktree-about && git merge --no-ff --no-edit worktree-help",
         "git worktree remove .claude/worktrees/about && git worktree remove .claude/worktrees/help",
         "git log --merges --oneline -2 | tr '\\n' ' '"],
        "Paste the output of the last command",
        matches(r"worktree-about.*worktree-help|worktree-help.*worktree-about", "I expect both merges on one line: worktree-about and worktree-help.")),
    RealMission(
        "t3.7", "Clear the table",
        "With every message, the whole conversation so far is sent again. A long, mixed conversation costs more, and the answers get worse.",
        ["cd ~/my-product && claude", "Ask it to read every file and explain the project. Then ask two questions about something else.",
         "Type /context: this is everything sent with your next message. Note the tokens used.",
         "Type /clear for an empty table, then /context again. Note the second number. What is left? Among other things your CLAUDE.md: why it must be short.",
         "Type /usage to see what you have used of your plan.",
         "The habit: new subject, /clear. Same subject but very long, /compact (it keeps a summary)."],
        "Type the two numbers, before and after /clear (for example: 41k 18k)", smaller_after_clear),
]
