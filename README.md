# Founder's Sim

A startup-founder simulator you play inside a **simulated bash shell**.

You are an 18-year-old solo founder. Your company is a folder: emails, customer interviews, term sheets
and metrics are files you read with real commands (`ls`, `cat`, `grep`, pipes). You build the product by
directing AI agents, find customers, raise money (or don't), and try not to run out of cash or energy.

It is a learning tool first and a game second. By the end of a few runs you will know:

- **the terminal**: about 50 real bash commands and shell features (pipes, redirection, wildcards,
  quoting, scripts, permissions) and how to combine them - 51 lessons in all, 13 of them on git and what is inside `.git`
- **agentic AI**: specs, context, tool use, review, tests, evals, parallel agents, guardrails, technical debt
- **startups, venture capital and corporate finance**: 215 terms, each explained when it first matters,
  with your own company's numbers, and saved in an in-game notebook. Every entry says how long it stays true
  (a lasting principle, current practice, or law & numbers to re-check); researched entries show their sources
  and the month they were checked
- **how it really works in Italy and the EU**: Partita IVA and the flat-rate regime, SRL/SRLS, startup
  innovativa, VAT, e-invoicing, GDPR, the EU AI Act, Italian SAFEs, Smart&Start - amounts are in euro

Nothing you type in the game can touch your real computer: every command works on a virtual filesystem.

---

## Lesson 0: setting up — your first real terminal commands

**On a Mac?** Go to [On a Mac](#on-a-mac). The steps below are for Windows.

The game runs in Linux. On Windows you get Linux through **WSL** (Windows Subsystem for Linux): a real
Ubuntu running inside Windows. Everything below is typed, not clicked — that is the point. Each step
tells you what the command does, so by the end of the setup you will already have used `pwd`, `ls`,
`cd`, `python3`, `pip`, `venv` and `git clone`.

Budget about 30–45 minutes, most of it waiting for downloads. You need an internet connection and an
administrator account on the PC.

### 0. Check your Windows version

WSL 2 needs **Windows 11**, or **Windows 10 version 2004 (build 19041) or newer**.
Press `Win + R`, type `winver`, press Enter. The window that opens shows your version and build.
If it is older, run Windows Update first.

### 1. Install WSL with Ubuntu

1. Click Start, type `PowerShell`, right-click **Windows PowerShell**, choose **Run as administrator**,
   and click **Yes** when Windows asks for permission.
2. Type this and press Enter:

   ```powershell
   wsl --install
   ```

   This turns on WSL and downloads Ubuntu (a popular Linux). It can take several minutes and may look
   stuck at times — let it finish. **Restart the computer** when it asks.
3. After the restart an Ubuntu window opens by itself (if it doesn't, click Start and open **Ubuntu**).
   It finishes installing, then asks you to **create a username and password** for Linux.
   - Use lowercase letters only for the username, e.g. `sara`.
   - While you type the password **nothing appears on screen — not even dots**. That is normal in
     Linux. Type it, press Enter, type it again.
   - Write the password down: you will need it for `sudo` in step 4.

**If something goes wrong**

| What you see | What to do |
|---|---|
| `wsl` is "not recognized" | Your Windows is too old — see step 0. |
| Error `0x80370102`, or "Please enable the Virtual Machine Platform" | Virtualization is turned off in your PC's firmware (BIOS/UEFI). Search the web for your PC model + "enable virtualization" (the setting is called Intel VT-x, Intel Virtualization Technology, AMD-V or SVM), turn it on, restart, and run `wsl --install` again. |
| It only printed help text, or Ubuntu is missing | Run `wsl --install -d Ubuntu` in the administrator PowerShell. |
| You forgot the Linux password | In PowerShell: `wsl -u root`, then `passwd yourname` to set a new one, then `exit`. |

### 2. Install Windows Terminal

Windows 11 already has it. On Windows 10, open the **Microsoft Store**, search for **Windows Terminal**
and install it. Open it, click the small arrow `⌄` next to the tab, and choose **Ubuntu**.
(Tip: in Terminal's Settings → Startup → Default profile, choose Ubuntu so it always opens there.)

You now see a *prompt*, something like:

```
sara@PC:~$
```

`sara` is your user, `PC` is the machine, `~` is the folder you are in (`~` means "my home folder"),
and `$` means "ready for a command". The game's prompt looks the same on purpose.

**Four keys that work differently in a terminal** — learn them now, they will save you a lot of confusion:

| Key | In the terminal |
|---|---|
| `Ctrl+C` | **Stops** the running program (it does not copy!). Use it whenever something seems stuck. |
| `Ctrl+Shift+C` / `Ctrl+Shift+V` | Copy / paste. Right-clicking also pastes in Windows Terminal. |
| `↑` (up arrow) | Brings back the previous command, so you never retype a long one. |
| `Tab` | Completes a command or file name. Type `cd fou` and press Tab. |

### 3. Your first commands

Type each line, press Enter, and read what comes back.

```bash
pwd
```

**p**rint **w**orking **d**irectory: shows which folder you are in (`/home/sara`).

```bash
ls
```

**l**i**s**t: shows what is in this folder. A fresh home folder is empty, so it prints nothing —
in Linux, "no output" usually means "it worked".

```bash
python3 --version
```

Runs the program `python3` and asks for its version. `--version` is a *flag*: an option that changes what a
command does. The game needs **Python 3.10 or newer**; current Ubuntu has it (Ubuntu 22.04 has 3.10,
24.04 has 3.12). If you see 3.8 or older, your Ubuntu is old: run `wsl --install -d Ubuntu-24.04` in
PowerShell and use that one.

### 4. Install the tools the game needs

```bash
sudo apt update
```

`apt` is Ubuntu's app store for the terminal; `update` refreshes its catalogue. `sudo` means "do this as
administrator" — it asks for the Linux password you created (again, nothing appears while you type).

```bash
sudo apt install -y git python3-venv python3-pip
```

Installs three things: `git` (downloads and tracks code), `python3-venv` (private Python environments) and
`pip` (installs Python packages). `-y` answers "yes" to the confirmation. Lots of text scrolls past; it
is done when you get your `$` prompt back.

### 5. Download the game

```bash
cd ~
```

Makes sure you are in your Linux home folder (`~`). Keep projects here rather than under `/mnt/c/...`
(your Windows drive): it is much faster and avoids permission problems.

```bash
git clone https://github.com/warmdeath/founders-sim.git
```

`git clone` copies a project ("repository") from GitHub to your computer, into a new folder.
If it asks for a username and password, the repository is private: ask its owner for access, or
download it as a ZIP from GitHub instead.

```bash
ls
```

Now `ls` shows `founders-sim`.

```bash
cd founders-sim
```

**c**hange **d**irectory: step into the folder. Your prompt changes to `~/founders-sim$`.
(`cd ..` goes back up one level; `cd` alone goes home.)

```bash
ls
```

You should see `README.md`, `founders_sim`, `tests` and a few other files.

> If the folder only contains a README, the game is still on a development branch. Run
> `git switch claude/startup-founder-simulator-fe2mgp` and `ls` again.

Want to see these files in Windows? Type `explorer.exe .` (the dot means "this folder") and a normal
Explorer window opens on them.

### 6. Create a virtual environment and install the game's packages

```bash
python3 -m venv .venv
```

Creates a *virtual environment*: a private folder (`.venv`) for this project's Python packages, so they
don't mix with the rest of the system. Its name starts with a dot, which makes it hidden: `ls` won't show
it, `ls -a` will.

```bash
source .venv/bin/activate
```

Switches this terminal to that environment. Your prompt now starts with `(.venv)`.
**You need to run this line again every time you open a new terminal.**

```bash
pip install -r requirements.txt
```

`pip` installs the packages listed in the file `requirements.txt` (`-r` = "read the list from this file").

> If you see `error: externally-managed-environment`, the environment is not active: run the `source`
> line above and try again. New Ubuntu versions refuse `pip install` outside a virtual environment on
> purpose, to protect the system's own Python.

### 7. Play

Maximise the terminal window first: the game needs at least about 110 characters of width.

```bash
python3 -m founders_sim
```

The first run is a guided tutorial. `quit` saves and leaves; the game also saves every week.

Next time, the whole routine is three commands:

```bash
cd ~/founders-sim
```

```bash
source .venv/bin/activate
```

```bash
python3 -m founders_sim
```

To get the newest version of the game later, run `git pull` inside the folder.

### On a Mac

Your Mac already has a terminal and a shell very much like Ubuntu's. Two things are missing: `git` and a newer Python.
Budget about 20 minutes. (These steps follow the official documentation; they have not been tried on a real Mac yet.)

1. Press `Cmd+Space`, type `Terminal`, press Enter. Copy is `Cmd+C`, paste is `Cmd+V`. `Ctrl+C` (not Cmd) stops a running program.
2. Install Apple's command line tools, which contain `git`. A window opens; click **Install** and wait until it is done.

   ```bash
   xcode-select --install
   ```

3. Install Python from [python.org/downloads](https://www.python.org/downloads/): download the macOS installer and click through it.
   Then open the new **Python** folder in Applications and double-click **Install Certificates.command**.
   (macOS has a `python3` of its own, but that one is for Apple's tools and too old for the game. Leave it where it is.)
4. Open a **new** terminal window and check. You need 3.10 or newer; 3.9 means you are still seeing Apple's.

   ```bash
   python3 --version
   ```

5. Download the game into your home folder:

   ```bash
   cd ~ && git clone https://github.com/warmdeath/founders-sim.git
   ```

   ```bash
   cd founders-sim
   ```

6. Create the virtual environment and install the packages (what these lines do: step 6 of the Windows part):

   ```bash
   python3 -m venv .venv
   ```

   ```bash
   source .venv/bin/activate
   ```

   ```bash
   pip install -r requirements.txt
   ```

7. Make the window wide, and [play](#7-play).

Once you play, `course 1.1` sets up the rest of your computer.

## Playing

| Key / command | What it does |
|---|---|
| `tutor` | what to do or learn next (your best friend) |
| `help`, `man <command>` | list commands / manual for one command |
| `status`, `metrics`, `dash` | how the company is doing (`dash` is full screen, `q` to leave) |
| `goals` | the three ways to win this run, and how far you are |
| `map` | the Founder's map: how the real journey works, phase by phase, and where you are (`map sources` lists every source) |
| `lab` | 18 concept labs: guess, then see the idea move (`lab churn` finds the one about churn; the animations play in the browser) |
| `videos` | hand-picked videos and interactive pages (`videos safe`, `videos pipe`) |
| `growth` | where customers come from and why they leave |
| `next` | end the week |
| `course`, `course 2`, `course 2.1` | the nine-stage course: lessons and drills here, missions on your own laptop, Windows or Mac (stages 1, your computer, 2, git, and 3, directing agents with Claude Code, are complete; the others are marked as planned) |
| `course product`, `course example` | what you are building in the course (your own idea, or the exam planner as practice), and the example's finished one-page spec |
| `cd ~/company/product/code`, `git log --oneline --graph` | your product's code: a git repository where every agent run is a branch |
| `notebook`, `glossary` | everything you have learned / the whole curriculum, with a progress bar per subject (`glossary agents` shows one) |
| `challenges` | puzzles from your mentor: combine shell commands, or judge an AI agent's work |
| `quit` | save and leave (the game also autosaves every week) |
| Tab | complete a command, path or name; press again for a menu |
| ↑ / Ctrl+R | previous commands / search your history |
| → | accept the grey suggestion |

You train three subjects at the same time, and every lesson, mission and challenge says which one:

| Label | What it is | Does it work outside the game? |
|---|---|---|
| **TERMINAL** | real bash: `ls`, `grep`, pipes, scripts | Yes, the same on any Linux computer |
| **AGENTS** | agentic engineering: writing specs, reviewing and testing what AI agents do | The habits yes; the commands (`agent`, `review`) belong to the game |
| **STARTUP** | customers, money, investors | The knowledge yes; the commands (`pitch`, `price`) belong to the game |

Not sure whether a command is real? `which pitch` shows a game folder (`/opt/founders-sim/bin`), and the end of
`man pitch` says what you would do in real life.

A run is one company, 60–72 weeks, roughly 3–5 hours. You win by becoming **profitable**, closing a
**priced funding round**, or being **acquired**. You lose by running out of **cash** or **energy**.

After each run you get a debrief, and the next run becomes harder and steers you toward what you have not
practised yet (a different business model, debt, B2B sales, acquisitions...). Mastering the whole
curriculum takes about 4–6 runs.

Other ways to start:

```bash
python3 -m founders_sim --new
```

Abandon the saved run and start a new one.

```bash
python3 -m founders_sim --profile
```

Show your learner profile (curriculum progress across all runs).

Your profile, save file and command history live in `~/.founders_sim/` on your real disk — the only real
files the game writes.

## Playing in your browser

Prefer windows, buttons and charts? The same game runs as a web app on your own computer:

```bash
python3 -m founders_sim --web
```

It opens `http://localhost:8765` in your browser (on WSL it asks Windows to open it). Leave the terminal
window running while you play; press `Ctrl+C` there to stop - the game is saved.

The app has the same company in four workspaces:

| Tab | What's there |
|---|---|
| **Company** | dashboard and charts, the three ways to win, customers and pricing, the sales pipeline, investors, term sheets, cap table, loans, team, inbox |
| **Agents** | the roadmap, a spec editor with `spec check`, running agents, their reports and test logs, review and merge, workflow upgrades |
| **Terminal** | the real simulated shell over the same company folder |
| **Learn** | the Founder's map (the real journey of a solo founder, and where you are), the tutor, your progress in the three subjects, practice quiz, challenges, the Founder's Notebook and the whole curriculum. Two more pages: **Concept lab** (18 playable animations) and **Videos** |

Every button runs a real shell command, and the app shows you which one ("You ran `interview maria`"),
so the terminal keeps teaching you while you click. Terminal and web share one save: you can switch
between `python3 -m founders_sim` and `--web` whenever you like, and git sync works the same way.

`--port 9000` picks another port; `--no-browser` skips opening the browser.

## Playing on two computers (desktop and laptop)

Your save and your learner profile live in `~/.founders_sim/`. The game can keep that folder in sync
through a **private** GitHub repository: it runs `git pull` when it starts and `git commit` + `git push`
when you `save`, `quit`, or finish a run. Set it up once per computer:

**1. Create an empty private repository** on github.com (New repository → name it e.g.
`founders-sim-saves` → **Private** → don't add a README). Copy its HTTPS address, e.g.
`https://github.com/yourname/founders-sim-saves.git`.

**2. Let git log in to GitHub from Ubuntu** (once per computer). The simplest way is the GitHub CLI:

```bash
sudo apt install -y gh
```

```bash
gh auth login
```

Choose GitHub.com → HTTPS → "Login with a web browser", and follow the code it shows you.

```bash
gh auth setup-git
```

This tells `git` to use that login, so pushing never asks for a password.
(On Ubuntu 22.04 `apt` may not have `gh`; see https://github.com/cli/cli#installation.)

**3. Connect the save folder** - on the computer whose save you want to keep first:

```bash
python3 -m founders_sim --sync-setup https://github.com/yourname/founders-sim-saves.git
```

Then run the same command on the other computer. It downloads the save; if that computer already had
one, it is moved to `~/.founders_sim/backup-<date>/`, not deleted.

From then on it is automatic. Good to know:

- **Leave with `quit`** (or `save`) so the save is pushed. The weekly autosave stays on the computer
  until then. If you just close the window, the save is pushed the next time you quit on that computer.
- **Played on both without syncing?** At start the game asks which save to keep; the other copy goes
  to `~/.founders_sim/conflict-backup/`.
- **No internet?** You play with the local save and it is pushed later.
- Your shell history (↑ and Ctrl+R) stays separate on each computer.
- To switch sync off for one session: `FOUNDERS_SIM_SYNC=off python3 -m founders_sim`.
- Keep the repository **private**: it contains your save and learner profile.

## Running the tests

```bash
python3 -m pytest
```

## More

- `REVIEW.md` — how the code is organised, which files to read first, design decisions, simplifications,
  and the full curriculum.
- `SPEC.md` — the original brief.
- `CLAUDE.md` — notes for AI coding agents working on this repository.
