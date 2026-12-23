"""Library shelf t1: the learner's own computer, set up so that work goes fast. Optional.

Whoever plays this already has a terminal that works (the README got them here), so
nothing here installs a system. Each mission puts one tool within reach.

Steps wrapped in On(...) are for one kind of computer only. Mission t1.1 finds out which
one it is; until then both are shown, with a label (see roadmap_types.steps_for).
"""
from __future__ import annotations

from ..shell.gitcore import blob_id
from .roadmap_types import On, RealMission, equals, machine_of, matches

PLAY = "cd ~/founders-sim && source .venv/bin/activate && python3 -m founders_sim"

GREET_FILE = """#!/bin/bash
# Greets everyone you name, for example:  ./greet.sh Ada Linus
for name in "$@"; do
  echo "Hello, $name"
done
"""
OWN_LINE = "That was everybody"
GREETED = f"Hello, Ada\nHello, Linus\nHello, Grace\n{OWN_LINE}\n"


def _known_machine(text: str) -> str:
    return "" if machine_of(text) else "I expect a line that starts with Linux or Darwin. Type:  uname -sr"


def _shortcut(settings: str) -> list[str]:
    """The same steps for the two shells: only the name of the settings file differs."""
    return [f"touch {settings} && cp {settings} {settings}.backup      # a copy first: this file matters",
            f"echo \"alias play='{PLAY}'\" >> {settings}      # >> adds a line at the end; a single > would wipe the file",
            f"source {settings}      # read it again now; every new window does so by itself"]


WORKBENCH_MISSIONS = [
    RealMission(
        "t1.1", "Which computer is this?",
        "Windows with Ubuntu and a Mac are close cousins, not twins. Once the game knows which one you have, "
        "the missions show only the steps you need.",
        [On("mac", "echo 'setopt interactive_comments' >> ~/.zshrc && source ~/.zshrc"),
         On("mac", "That line lets your Mac's shell skip the notes after a # in these missions. Without it, a copied line with a note fails."),
         "uname -sr      # name and version of the system under your terminal",
         "Linux with 'microsoft' in it is Ubuntu inside Windows. Darwin is the core of macOS.",
         "echo $SHELL      # the program that reads what you type: bash on Ubuntu, zsh on a Mac. They agree on nearly everything here"],
        "Paste the output of:  uname -sr", _known_machine),
    RealMission(
        "t1.2", "The emergency brake",
        "Sooner or later a program hangs, or an agent runs something that never ends. You should know the brake before you need it.",
        ["Copy and paste work differently here. Windows Terminal: Ctrl+Shift+C and Ctrl+Shift+V. Mac: Cmd+C and Cmd+V.",
         "Press the up arrow: your last command is back. Ctrl+R and a few letters finds an older one (Ctrl+C leaves the search).",
         "git help git      # a long text fills the screen; the space bar turns the page, q leaves",
         "sleep 1000      # this program does nothing for 1000 seconds. The terminal looks frozen",
         "Press Ctrl+C, on a Mac too (not Cmd). That stops the program that is running.",
         "echo $?      # how did the last program end? 0 = fine, 130 = stopped with Ctrl+C"],
        "Paste the output of the last command",
        matches(r"^130$", "I expect 130. Type  echo $?  right after you stopped sleep: every new command replaces the number.")),
    RealMission(
        "t1.3", "The toolbox",
        "A package manager is an app store you type into: one command installs a tool, one updates them all. "
        "Agents will ask to use it, so know what it does.",
        [On("ubuntu", "sudo apt update      # refresh the catalogue. sudo = as administrator: it wants your Linux password, and shows nothing while you type"),
         On("ubuntu", "apt show tmux      # look before you install: what is it?"),
         On("ubuntu", "sudo apt install -y tmux"),
         On("ubuntu", "sudo apt upgrade      # do this now and then: it updates everything apt installed"),
         On("mac", "Open brew.sh in your browser and copy the install line from that page, never from somewhere else: "
                   "it downloads a program and runs it at once."),
         On("mac", "It first says what it will do, then waits for you. At the end it prints 'Next steps': run those lines too, "
                   "or your terminal won't find brew."),
         On("mac", "brew info tmux      # look before you install: what is it?"),
         On("mac", "brew install tmux"),
         On("mac", "brew upgrade      # do this now and then: it updates everything brew installed"),
         On("mac", "An Intel Mac, or a macOS older than 15? Homebrew no longer fully supports those, and plans to stop running on Intel "
                   "in or after September 2027. MacPorts (macports.org) is the other way: there it is  sudo port install tmux"),
         "tmux -V      # you need this one in mission t1.7"],
        "Paste the output of:  tmux -V", matches(r"^tmux \S*\d", "I expect something like:  tmux 3.4      ('command not found' means it is not installed yet)")),
    RealMission(
        "t1.4", "An editor, and a place for your projects",
        "Agents change many files at once. An editor shows old and new side by side, and reading that will be most of your work.",
        [On("windows", "Install VS Code in Windows, not inside Ubuntu: code.visualstudio.com. Leave 'Add to PATH' ticked."),
         On("windows", "Open it once, go to Extensions and install the one called WSL, by Microsoft. Then open a new Ubuntu window."),
         On("linux", "Install VS Code from code.visualstudio.com, then open a new terminal window."),
         On("mac", "Download VS Code from code.visualstudio.com and drag it into Applications. Open it, press Cmd+Shift+P, type  shell command  "
                   "and choose the line that installs 'code' in PATH. If it offers Copilot as well, you don't need that here. Open a new terminal window."),
         "mkdir -p ~/workbench && cd ~/workbench      # ~ is your home folder. Projects live here",
         On("windows", "Keep projects out of /mnt/c. That is the Windows side, and Linux tools are slow there."),
         On("mac", "Keep projects out of Desktop and Documents. iCloud may be copying those, and a project has thousands of small files that keep changing."),
         "code .      # opens this folder; the dot means 'here'. The first time can take a minute",
         "It asks whether you trust the folder. You made it, so yes. In a folder from a stranger, look inside first.",
         "In VS Code make a new file hello.txt, type a line, and save it (Ctrl+S, on a Mac Cmd+S).",
         "cat hello.txt      # the same file, seen from the terminal",
         "When a later mission says nano, you may type code instead. nano is for a quick edit without leaving the terminal: "
         "Ctrl+O and Enter saves, Ctrl+X leaves.",
         "code --version | head -1"],
        "Paste the output of the last command",
        matches(r"^\d+\.\d+\.\d+", "I expect only a number, like 1.99.0. 'command not found'? Open a new terminal window first, then check the 'PATH' step.")),
    RealMission(
        "t1.5", "One word to start",
        "Your shell reads a settings file every time it starts. What you write there once, you never type again.",
        ["Is the game in another folder than ~/founders-sim? Then change that in the line with 'alias' below.",
         *(On("ubuntu", x) for x in _shortcut("~/.bashrc")), *(On("mac", x) for x in _shortcut("~/.zshrc")),
         "alias play      # what does the word stand for?",
         "Now open a new window and type  play  to see it work."],
        "Paste the output of:  alias play",
        matches(r"play=.*founders_sim", "I expect a line with  play='cd ... founders_sim'. Did the 'source' line run without an error?")),
    RealMission(
        "t1.6", "Your first tool",
        "A script is a list of commands in a file. Once it exists, you or an agent can run it a thousand times without a typing mistake.",
        ["cd ~/workbench && code greet.sh      # paste the file below and save it",
         "./greet.sh Ada      # refused: permission denied. A new file may be read, not run",
         "chmod +x greet.sh && ls -l greet.sh      # the x means: may be run",
         "./greet.sh Ada Linus",
         f"Now change it yourself. Under the last line, add one that prints exactly:  {OWN_LINE}",
         "./greet.sh Ada Linus Grace      # three greetings, then your own line",
         "./greet.sh Ada Linus Grace | git hash-object --stdin"],
        "Paste the id the last command printed (it is made from what your script says, so the game knows what it must be)",
        equals(blob_id(GREETED), f"Not the id I expect. The output must be three greetings and then your line, letter for letter:  {OWN_LINE}"),
        files=(("greet.sh", GREET_FILE),)),
    RealMission(
        "t1.7", "Work that goes on without you",
        "Close a window and the program in it stops. tmux keeps it running in the background, so an agent can work on while you do something else.",
        ["tmux new -s work      # a bar appears at the bottom: you are inside",
         "for i in $(seq 1000); do echo $i; sleep 1; done      # something that takes a while",
         "Press Ctrl+B, let go, then press D. You are outside again, and the counting goes on without you.",
         On("windows", "Keep one Ubuntu window open, for example the one with this game. When none is left, Windows switches Ubuntu off "
                       "after a moment, and tmux with it."),
         "Close the window you did this in, and open a new one.",
         "tmux attach -t work      # still counting",
         "Stop it with Ctrl+C. Try Ctrl+B and then % : two panes. Ctrl+B and an arrow key moves between them. Leave with Ctrl+B and then D.",
         "Know the limit: tmux survives a closed window, not a computer that is switched off.",
         "tmux ls      # what is still open? When you are done with it:  tmux kill-session -t work"],
        "Paste the output of:  tmux ls",
        matches(r"(?m)^work: \d+ window", "I expect a line that starts with  work: 1 windows      ('no server running' means the session is gone: start again)")),
]
