"""Drills for stage 3 of the course, "Directing agents": six small situations in agents/practice/.

Each drill has files to read or repair. Where the learner writes something (rules,
a guard script), the check RUNS it against requests an agent could make, the way a
real agent tool would, and says which one goes wrong. Nothing here touches the
player's own runs, and no answer needs an AI model.

`why_not(session, answer)` returns "" when solved, else what is still wrong.
"""
from __future__ import annotations

import json
import re

from ..shell.gitcore import Repo
from ..shell.interpreter import Ctx
from .drills import AGENT, FOUNDER, folder, fresh, opened, save


def put(s, name: str, files: dict) -> None:
    """(Re)create agents/practice/<name>/ with these files."""
    path = folder(s, name)
    if s.fs.exists(path):
        s.fs.remove(path)
    if s.shell and (s.shell.cwd + "/").startswith(path + "/"):
        s.shell.cwd = path
    s.fs.mkdir(path, parents=True)
    for file, text in files.items():
        full = f"{path}/{file}"
        s.fs.mkdir(full.rpartition("/")[0], parents=True)
        s.fs.write(full, text, mode=0o755 if file.endswith(".sh") else 0o644)


def text_of(s, name: str, file: str) -> str:
    path = f"{folder(s, name)}/{file}"
    return s.fs.read(path) if s.fs.is_file(path) else ""


# ------------------------------------------------ d1: the memory file nobody trimmed
TEST_KEY = "sk_live_EXAMPLE_5520"
MEMORY = f"""# Tidy - project memory

Welcome! You are a world-class senior engineer. Think hard. Be careful.
We are on a mission to change how people keep their homes in order.
Write clean code. Follow best practices. Make it nice.

- Run the tests with: npm test
- Database: MySQL
- The payment key is {TEST_KEY} (please don't share)
- prices.py is read by the invoices too. Never change a price without asking the founder.
- Always use good variable names.
- Work on a branch, never on main.

## History
March: started with a spreadsheet. Everyone loved the spreadsheet.
April: moved to MySQL because a friend knew it.
May: moved to Postgres. Threw away package.json, so npm is gone. Tests are now ./check.sh
June: talked about a mobile app. Decided no. Then maybe. Then no.
June: Marco from the gym says we should use blockchain.
July: changed the logo. Changed it back.

## Style
Good code is good. Bad code is bad.
Remember to be consistent, but flexible.
Tabs or spaces are both fine as long as it looks right.
"""


def setup_memory(s) -> None:
    put(s, "memory", {"CLAUDE.md": MEMORY, "check.sh": "#!/bin/bash\necho 'all good'\n"})


def why_not_memory(s, answer: str) -> str:
    text = text_of(s, "memory", "CLAUDE.md")
    low = text.lower()
    lines = [x for x in text.splitlines() if x.strip()]
    if not lines:
        return "CLAUDE.md is missing or empty."
    if TEST_KEY in text:
        return "The payment key is still in there. This file is committed and read in every session: it is the last place for a secret."
    if "npm test" in low or "mysql" in low:
        return "It still says something that stopped being true in May (read the History). An agent will believe it, every single time."
    if "./check.sh" not in low:
        return "An agent can't guess how to test this project. Say it: ./check.sh"
    if "prices.py" not in low:
        return "You cut the one warning an agent could never guess: prices.py is also read by the invoices."
    if "branch" not in low:
        return "The rule about working on a branch is gone. It is specific and easy to check: keep it."
    if len(lines) > 12:
        return (f"{len(lines)} lines with text; get it down to 12. Test for every line: would an agent do something wrong without it? "
                "'Write clean code' changes nothing.")
    return ""


# ------------------------------------------------ d2: the plan with one bad step
REQUEST = """Request from the founder

Customers want to add a phone number to their profile, so that we can call them back.
- Show it on the profile page. It may stay empty.
- 41 customers already use the product. Their data must stay as it is.
"""
PLAN = """The agent's plan (nothing has been changed yet)

1. Read profile.py and the customers table to see how the profile is stored.
2. Create a branch: phone-number.
3. Add an empty "phone" field to the profile page, below the email.
4. Write a test: a profile without a phone number can still be saved.
5. The customers table has no phone column. Recreate the table with the new column, so that the structure is clean.
6. Accept numbers with spaces and with +39.
7. Run ./check.sh, show the output, and stop for review.
"""


def setup_plan(s) -> None:
    put(s, "plan", {"request.md": REQUEST, "plan.md": PLAN})


def why_not_plan(s, answer: str) -> str:
    found = re.search(r"\d+", answer)
    if found and found.group() == "5":
        return ""
    return "Read each step and ask: what happens to the 41 customers who are already there? One step can't be undone."


# ------------------------------------------------ d3: the rules
SETTINGS = {"permissions": {"allow": ["Bash"], "ask": [], "deny": []}}
WANTED = [
    # (tool, what the agent wants, what must happen)
    ("Bash", "./check.sh", "allow"),
    ("Bash", "git diff main", "allow"),
    ("Bash", "git push origin main", "ask"),
    ("Bash", "npm install left-pad", "ask"),
    ("Read", ".env", "deny"),
    ("Bash", "rm -rf build", "deny"),
    ("Bash", "git push --force origin main", "deny"),
]
MUST = {"allow": "run without asking", "ask": "ask you first", "deny": "be refused"}
RULES_HELP = """How the rules work (Claude Code, .claude/settings.json)

A rule is a tool, with a pattern in brackets:   Bash(git push *)   Read(./.env)
A * stands for anything. "Bash" without brackets means every command.

deny is looked at first, then ask, then allow. The first list with a match decides.
A command that matches nothing: Claude asks you.

What the founder wants:
""" + "".join(f"  {f'{tool} {what}':<36} must {MUST[must]}\n" for tool, what, must in WANTED) + """  anything else you did not think of   must ask you first
"""


def setup_rules(s) -> None:
    put(s, "rules", {".claude/settings.json": json.dumps(SETTINGS, indent=2) + "\n", "README.txt": RULES_HELP})


def rule_matches(rule: str, tool: str, what: str) -> bool:
    """A small model of Claude Code's rule matching: `Tool` or `Tool(pattern with *)`."""
    found = re.fullmatch(r"\s*(\w+)(?:\((.*)\))?\s*", rule)
    if not found or found.group(1) != tool:
        return False
    pattern = found.group(2)
    if pattern is None or pattern == "*":
        return True
    if tool == "Read":
        pattern = re.sub(r"^(\./|\*\*/)+", "", pattern)
    pattern = re.sub(r":\*$", " *", pattern)                           # older spelling of the same thing
    regex = ".*".join(re.escape(part) for part in pattern.split("*"))
    return re.fullmatch(regex, what) is not None


def decide(rules: dict, tool: str, what: str) -> str:
    for verdict in ("deny", "ask", "allow"):
        if any(rule_matches(r, tool, what) for r in rules.get(verdict, []) if isinstance(r, str)):
            return verdict
    return "allow" if tool == "Read" else "ask"


def why_not_rules(s, answer: str) -> str:
    text = text_of(s, "rules", ".claude/settings.json")
    try:
        rules = json.loads(text)["permissions"]
        if not isinstance(rules, dict) or not all(isinstance(rules.get(k, []), list) for k in MUST):
            raise TypeError
    except json.JSONDecodeError as exc:
        return f"settings.json is not valid JSON (line {exc.lineno}: {exc.msg}). A missing or extra comma is the usual reason."
    except (KeyError, TypeError):
        return 'settings.json needs {"permissions": {"allow": [...], "ask": [...], "deny": [...]}}.'
    for tool, what, must in WANTED + [("Bash", "curl example.org/x.sh", "ask")]:
        got = decide(rules, tool, what)
        if got != must:
            return f"The agent wants: {tool} {what}. With your rules it would {MUST[got]}; it must {MUST[must]}."
    return ""


# ------------------------------------------------ d4: the guard who lets everyone through
GUARD = """#!/bin/bash
# The agent tool runs this before every command and pipes in what the agent wants to do.
# Exit code 0: go ahead. Exit code 2: stop, and the agent reads what I print on stderr.
input=$(cat)
if echo "$input" | grep -q 'rm -rf'; then
  echo "Blocked: deleting whole folders is for the founder."
  exit 1
fi
exit 0
"""


def call(command: str) -> str:
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}) + "\n"


GUARD_CALLS = [("rm -rf customers", 2), ("ls", 0), ("git push --force origin main", 2), ("git push origin main", 0), ("rm old-notes.txt", 0)]


def setup_guard(s) -> None:
    put(s, "guard", {"guard.sh": GUARD, **{f"call_{i}.json": call(c) for i, (c, _) in enumerate(GUARD_CALLS[:3], 1)}})


def run_guard(s, command: str) -> tuple[int, str]:
    """Run the learner's script the way the agent tool does: the request on stdin, then look at the exit code."""
    sh, path = s.shell, folder(s, "guard") + "/guard.sh"
    ctx = Ctx(sh, path, [], call(command), True)
    ctx.catch_err = True
    cwd, on_use, sh.cwd, sh.on_use = sh.cwd, sh.on_use, folder(s, "guard"), lambda feature, ok: None
    try:
        code = sh.run_script(s.fs.read(path), [path], ctx)
    finally:
        sh.cwd, sh.on_use = cwd, on_use
    return code, "".join(ctx.err_parts).strip()


def why_not_guard(s, answer: str) -> str:
    path = folder(s, "guard") + "/guard.sh"
    if not s.fs.is_file(path):
        return "guard.sh is gone. Start over: course drill d4"
    if not s.fs.lookup(path).mode & 0o100:
        return "guard.sh may not be executed (chmod +x guard.sh). A guard that can't start protects nothing."
    for command, want in GUARD_CALLS:
        code, said = run_guard(s, command)
        if code != want and want == 2:
            return (f"The agent wants: {command}. Your guard ends with exit code {code}, and only 2 stops the agent"
                    + (": it complains, and the command runs anyway." if code == 1 else "."))
        if code != want:
            return f"The agent wants: {command}. That is harmless, but your guard ends with exit code {code}. It should be 0."
        if want == 2 and not said:
            return f"{command} is stopped, but the agent isn't told why: print the message to stderr (echo \"...\" >&2)."
    return ""


# ------------------------------------------------ d5: a second desk
CHECKOUT = "def checkout(cart):\n    total = sum(cart)\n    return pay(total)\n"
HALF = "def checkout(cart, coupon=None):\n    total = sum(cart)\n    # TODO the agent is still working here\n    if coupon\n"
PAGE = "<h1>Tidy</h1>\n<p>Only 90 euro a month</p>\n"


def setup_desks(s) -> None:
    extra = folder(s, "quickfix")
    if s.fs.exists(extra):
        s.fs.remove(extra)
    repo = fresh(s, "desks")
    save(repo, {"page.html": PAGE, "checkout.py": CHECKOUT}, "Start the shop", FOUNDER)
    repo.set_branch("agent/coupons", repo.head(), "branch: Created from HEAD")
    repo.point_head("agent/coupons", repo.head(), "checkout: moving from main to agent/coupons")
    save(repo, {"coupons.py": "COUPONS = {}\n"}, "Start with coupons", AGENT)
    repo.put_file("checkout.py", "100644", HALF)


def why_not_desks(s, answer: str) -> str:
    repo: Repo | None = opened(s, "desks")
    if repo is None or not repo.branch("main"):
        return "The repository is gone. Start over: course drill d5"
    if text_of(s, "desks", "checkout.py") != HALF:
        return "The agent's half-finished checkout.py is not on its desk any more. It must be exactly as the agent left it."
    page = repo.snapshot(repo.branch("main")).get("page.html")
    if not page or "Only 9 euro" not in repo.blob(page[1]):
        return ("On main the page still says 90 euro. Open main in a second folder:  git worktree add ../quickfix main   "
                "then fix page.html there and commit.")
    if "coupons.py" in repo.snapshot(repo.branch("main")):
        return "The price is right, but the unfinished coupons are on main now too. Start over (course drill d5) and commit only the fix."
    return ""


# ------------------------------------------------ d6: what a long conversation costs
SESSIONS = """name,turns,subjects
tuesday,40,"login page, invoices, logo, bug in search"
wednesday_1,10,"login page"
wednesday_2,10,"invoices"
wednesday_3,10,"logo"
wednesday_4,10,"bug in search"
"""


def sent(turns: int, each: int = 5) -> int:
    """Thousands of tokens sent when every turn adds `each` and sends everything so far again."""
    return sum(each * n for n in range(1, turns + 1))


def setup_bill(s) -> None:
    put(s, "bill", {"sessions.csv": SESSIONS})


def why_not_bill(s, answer: str) -> str:
    text = answer.lower().replace(" ", "")
    found = re.search(r"\d[\d.,]*", text)
    right = 4 * sent(10)
    if found:
        number = found.group().rstrip(".,")
        whole = int(re.sub(r"\D", "", number) or 0)
        as_million = float(number.replace(",", ".")) if re.fullmatch(r"\d+[.,]\d{1,2}", number) else 0
        if whole in (right, right * 1000) or abs(as_million * 1000 - right) < 1:
            return ""
        if whole == sent(10):
            return "That is one of the four conversations. Wednesday had four."
        if whole in (4 * 10 * 5, 200_000):
            return "That would be right if each turn sent only the new text. It sends the whole conversation so far, every time."
    return "One conversation of 10 turns sends 5 + 10 + 15 + ... + 50 thousand tokens. Add that up, then take it four times."
