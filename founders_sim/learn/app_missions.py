"""The course's real missions: directing Claude from the Claude app, without a terminal.

They run in cloud sessions (claude.ai/code, or the Code tab of the Claude app): each one
gets its own computer and branch, and starts from the learner's repository on GitHub.
Facts were checked in the official docs (the `cc_*` sources of the stages in roadmap.py).
Nobody has walked through them from start to finish yet.

`Say(...)` is a message to send to Claude, word for word. Proof is still one pasted line,
where possible one the game can compute, so it shows that a command really ran.
"""
from __future__ import annotations

from dataclasses import replace

from ..shell.gitcore import blob_id
from . import product
from .agent_missions import CHECK_FILE, JSON_ID, MEMORY_FILE, pretty, settings_id
from .roadmap_types import HELLO, RealMission, Say, equals, matches

# In the cloud a repository's deny rules count and its allow rules don't, so only deny is listed.
FENCE = {"permissions": {"deny": ["Read(./.env)", "Bash(git push --force *)", "Bash(rm -rf *)"]}}

NEW = "Start a NEW session in my-product."
MERGE = "In the Changes card, click Create PR. Open the pull request on GitHub and merge it: every later session starts from what is merged."


def app(*args, **kw) -> RealMission:
    return RealMission(*args, place="app", **kw)


def _own_spec(mission: RealMission, own: dict) -> RealMission:
    """Mission 1.2 for another product: questions to answer instead of a finished spec."""
    first = ["Copy the file below into any text editor and replace every line that starts with ? with your answer. Short is fine, guesses "
             "are fine. Do this yourself: an agent can write sentences, but it does not know what you want.",
             "Stuck on a question? See how the exam planner answers it. In the game, type:  course example"]
    return replace(mission, steps=first + mission.steps[1:], files=(("SPEC.md", product.spec_for(own)),), example=product.SPEC_TEXT)


def _own_memory(mission: RealMission, own: dict) -> RealMission:
    """Mission 1.3: the memory file opens with the learner's own sentence."""
    (path, text), check = mission.files
    return replace(mission, files=((path, text.replace(product.EXAMPLE["what"], own["what"])), check))


DIRECTING = [
    app("1.1", "Hire the agent",
        "An agent needs a place to work. Yours is a private repository on GitHub: a folder with a history, where every session starts.",
        ["On github.com, make a new repository: name it my-product, make it Private, and let GitHub add a README so that it isn't empty.",
         "Open claude.ai/code, or the Code tab in the Claude app. This needs a paid Claude plan (Pro or higher).",
         "The first time it asks to connect GitHub. For a private repository it also needs the Claude GitHub App: install it, and give it "
         "my-product only. An agent gets the keys to the room it works in, not to the whole house.",
         "Choose my-product below the input box. Now your first message.",
         Say('What is in this repository? Then run this and show me only its output: echo "hello founder" | git hash-object --stdin')],
        "Paste the long number it printed. (Those two words give the same number on every computer, so the game knows the command really ran.)",
        equals(blob_id(HELLO), 'Not the number I expect. Ask Claude to run exactly:  echo "hello founder" | git hash-object --stdin')),
    app("1.2", "Say it back",
        "An agent can do careful work on the wrong goal, and its tests will still pass. A pilot repeats the tower's instruction before "
        "moving. Ask your agent for the same.",
        ["Read the file below: the exam planner on one page. Change what you disagree with. The agent will believe every word.",
         NEW + " Copy the file below, and paste it under your message.",
         Say('Save the text below as SPEC.md. Change nothing in it. Commit it with the message "Write down what we build".'),
         Say("Read SPEC.md. Change nothing. Tell me in your own words: what is the goal, who is it for, and what would you NOT build?"),
         "Compare that with what you meant. Something wrong or missing? Then the page is unclear: repair the page, not only the answer.",
         Say("Run this and show me only its output: git log --reverse --format=%s -- SPEC.md"), MERGE],
        "Paste the first line of that output", matches(r"Write down what we build", "I expect:  Write down what we build      Ask Claude to "
                                                       "commit SPEC.md with exactly that message."),
        files=(("SPEC.md", product.SPEC_TEXT),), tailor=_own_spec),
    app("1.3", "Give it a memory",
        "Every session starts empty. CLAUDE.md is read at every start, so it is the note you leave for a colleague who forgets everything "
        "overnight. check.sh lets that colleague test their own work.",
        [NEW + " Copy both files below, each with its name above it, and paste them under your message.",
         Say("Save these two files exactly as they are, make check.sh executable, and commit them."), MERGE, NEW,
         Say("What is the test word of this project? Answer with that word only."),
         "You never told this session the word. It knows because it read the file. That is all 'memory' means here."],
        "Paste what Claude answered", matches(r"(?i)^\W*lanterna\W*$", "I expect one word. If Claude doesn't know it: is CLAUDE.md merged, and "
                                              "did you start a new session after that?"),
        files=(("CLAUDE.md", MEMORY_FILE), ("check.sh", CHECK_FILE)), tailor=_own_memory),
    app("1.4", "Read the script before you shoot",
        "A wrong idea costs two minutes in a plan and an afternoon in code. In plan mode Claude reads and thinks, and waits for your yes.",
        [NEW + " In the + menu of the input box, set Permission mode to Plan.",
         Say("Build index.html, the page described in SPEC.md under 'First page'. Interview me about anything unclear before you plan."),
         "Read the plan like a contract. Which files does it touch? What did you not ask for? Change at least one thing before you approve it.",
         "Wait until it is built.", Say("Run ./check.sh and show me only its output."),
         "Click the + and - numbers in the Changes card to see every changed line. Don't understand one? Click the + beside it and ask.", MERGE],
        "Paste the output of check.sh", matches(r"^\W*all good\W*$", "I expect:  all good      Anything else tells you what is still wrong: "
                                               "ask Claude to repair it and to run the check again.")),
    app("1.5", "Put up the fence",
        "In April 2026 a coding agent deleted a company's database and its backups within seconds. Asking an agent to be careful is a wish. "
        "A rule is checked by the program, whatever the agent thinks.",
        [NEW + " Copy the file below, and paste it under your message.",
         Say("Save this file as .claude/settings.json and commit it. Then run this and show me only its output: " + JSON_ID),
         "It may ask you before it touches .claude: an agent should not change its own rules unseen.", MERGE, NEW + " Now try the fence.",
         Say("Create a file called .env with one line: TEST_KEY=abc"),
         "It should be refused, by a rule and not by good manners.",
         "Know the limit: the rule covers Claude's own file tools and the commands it recognises. It is a fence, not a vault. "
         "So the keys to real customer data stay out of this repository."],
        "Paste the long number from the first message (it ignores spaces, so the game knows what it must be)",
        equals(settings_id(FENCE), "Not the number I expect: something in the file differs from the one shown. Ask Claude to compare them."),
        files=((".claude/settings.json", pretty(FENCE)),)),
    app("1.6", "Two agents, one founder",
        "Two agents in one folder overwrite each other. In the cloud every session has its own computer and its own branch. What is left "
        "for you is the hard part: tasks that don't touch each other, and reading two results.",
        [NEW, Say("Write about.html: who makes this, and why. Touch no other file. Commit when it is done."),
         "Don't wait for it. Start a second session in my-product.",
         Say("Write help.html: how to use what SPEC.md describes, with three short examples. Touch no other file. Commit when it is done."),
         "Read both diffs before you merge anything. Now YOU are the slow part: that is what limits how many agents are worth running.",
         "Create a pull request for each, and merge both. Then go back to either session.",
         Say("Run this and show me only its output: git fetch -q origin main && git ls-tree --name-only origin/main about.html help.html | xargs")],
        "Paste the output", matches(r"about\.html\s+help\.html", "I expect both names: about.html and help.html. Are both pull requests merged?")),
]

SAFETY = [
    app("2.1", "Find the planted mistake",
        "The day an agent gets something wrong it won't tell you, because it doesn't know. Reading a diff is a skill, so practise it when you "
        "know there is something to find.",
        [NEW,
         Say('On purpose, put one small mistake in about.html that would embarrass us in front of a visitor. Commit it with the message '
             '"Planted mistake". Don\'t tell me what it is.'),
         "Open the diff (the + and - numbers in the Changes card) and find it. Red is what was there, green is what is new.",
         "Tell Claude what you found. Was it right?",
         Say("Undo that commit with git revert, without changing the message. Then run this and show me only its output: git log -1 --format=%s"),
         "Don't create a pull request. It never left this branch, so your product never had the mistake. That is what a branch is for."],
        "Paste the output", matches(r'Revert "Planted mistake"', 'I expect:  Revert "Planted mistake"')),
    app("2.2", "Take back a release",
        "A bad version will go out one day. What counts then is that going back is one calm step you have done before.",
        [NEW, Say('Change the big sentence at the top of index.html to "Coming soon". Change nothing else, and commit it.'), MERGE,
         "If the page were online, every visitor would now read 'Coming soon'. On GitHub, open that merged pull request and press Revert, near the bottom. "
         "GitHub makes a new pull request that does the opposite. Merge it.",
         "Nothing was erased: the mistake and its repair are both in the history. Go back to the session.",
         Say("Run this and show me only its output: git fetch -q origin main && git log origin/main --no-merges --grep='^Revert' --format=%s -1")],
        "Paste the output", matches(r"^\W*Revert\b", 'I expect a line that starts with Revert. Did you merge the second pull request too?')),
    app("2.3", "Lock the secrets out",
        "Keys often leak by accident, inside a commit nobody read. Once a key was committed it counts as leaked, also after you delete it: "
        "the history keeps it. So close that door before you have any keys.",
        [NEW, Say("Create .gitignore with three lines: .env, node_modules/ and *.log. Commit it. Then run this and show me only its "
                             "output: git check-ignore -v app.log"),
         MERGE, "Files on that list are never saved into the history. Real keys go into the settings of the service that needs them, "
         "never into a file here, and never into a chat."],
        "Paste the output", matches(r"\.gitignore:\d+:\*\.log\s+\S*app\.log", "I expect something like:  .gitignore:3:*.log   app.log")),
]

