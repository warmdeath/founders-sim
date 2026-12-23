"""The course, its real-laptop missions, the git drills, and the product's code repository."""
import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta

import pytest

from founders_sim.game import agents, codebase
from founders_sim.learn import agent_drills, agent_missions, app_missions, current, product, roadmap, workbench_missions
from founders_sim.learn.bash_lessons import LESSONS
from founders_sim.learn.missions import BY_ID
from founders_sim.learn.profile import Profile
from founders_sim.learn.roadmap_types import Say, machine_of
from founders_sim.learn.sources import SOURCES
from founders_sim.learn.terms import TERMS
from founders_sim.shell import gitcmd
from founders_sim.vfs import COMPANY, HOME
from founders_sim.web.runner import Runner
from founders_sim.web.state import snapshot
from .helpers import make_session, run

CODE = "cd ~/company/product/code"


def with_run(**kw):
    s = make_session(seed=4, **kw)
    run(s, "idea pick 1", "spec new flashcards", "agent run product/specs/flashcards.md --agents 3")
    return s, s.game.runs[0]


# ------------------------------------------------------------------- course
def test_course_data_is_complete():
    assert [st.n for st in roadmap.STAGES] == list(range(1, 9)) and [st.n for st in roadmap.LIBRARY] == ["t1", "t2", "t3"]
    every = roadmap.STAGES + roadmap.LIBRARY
    assert sorted(x for st in every for x in st.lessons) == sorted(LESSONS)          # every lesson has its place, once
    drills = [d for st in every for d in st.drills]
    assert sorted(drills) == sorted(BY_ID)                                           # and so has every challenge
    for st in every:
        assert all(x in SOURCES for x in st.sources) and st.picture and st.goal and st.lasts and st.state in ("ready", "planned")
        assert all(x in TERMS for x in st.ideas) and [m.id for m in st.missions] == [f"{st.n}.{i}" for i in range(1, len(st.missions) + 1)]
    assert all(st.yours and st.example and st.pillar in roadmap.PILLARS for st in roadmap.STAGES)
    assert set(gitcmd.LESSON_OF.values()) | {"git_conflict"} == {x for x in LESSONS if x.startswith("git_")}


def test_the_course_needs_no_terminal():
    """The rule of the two pillars: what is asked of the learner happens in the Claude app or by clicking in the game."""
    assert all(m.place == "app" for m in roadmap.COURSE_MISSIONS.values()) and len(roadmap.COURSE_MISSIONS) == 9
    assert not any(BY_ID[d].subject == "terminal" or d == "d5" for st in roadmap.STAGES for d in st.drills)
    assert all(st.pillar == "terminal" and all(m.place == "terminal" for m in st.missions) for st in roadmap.LIBRARY)


def test_app_mission_proofs_match_what_git_really_prints(tmp_path):
    """Every command a mission lets Claude run, run here: a repository with a `server`, like a cloud session has."""
    env = {"HOME": str(tmp_path), "PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1"}
    repo = tmp_path / "my-product"
    M = roadmap.MISSIONS

    def sh(line, cwd=repo):
        return subprocess.run(["bash", "-c", line], cwd=cwd, env=env, capture_output=True, text=True).stdout

    def said(mid):
        """The command inside a message for Claude."""
        text = next(x for x in reversed(M[mid].steps) if isinstance(x, Say) and "only its output: " in x)
        return text.split("only its output: ")[1]
    sh("git config --global user.name x; git config --global user.email x@example.com; git config --global init.defaultBranch main; "
       "git init -q --bare server; git clone -q server my-product 2>&1", cwd=tmp_path)
    assert M["1.1"].check(sh(said("1.1"))) == ""

    (repo / "SPEC.md").write_text(product.SPEC_TEXT)
    sh('git add . && git commit -qm "Write down what we build" && echo more >> SPEC.md && git commit -qam "Later change"')
    assert M["1.2"].check(sh(said("1.2")).splitlines()[0]) == ""

    (repo / "index.html").write_text("<title>x</title>")
    for path, text in M["1.3"].files:
        (repo / path).write_text(text)
    assert M["1.4"].check(sh("chmod +x check.sh; ./check.sh")) == ""

    (repo / ".claude").mkdir()
    (repo / ".claude/settings.json").write_text(M["1.5"].files[0][1])
    assert M["1.5"].check(sh(said("1.5"))) == ""

    sh("echo a > about.html; git add .; git commit -qm a; git push -q origin main")
    assert M["1.6"].check(sh(said("1.6")))                                           # only one of the two merged
    sh("echo h > help.html; git add .; git commit -qm h; git push -q origin main")
    assert M["1.6"].check(sh(said("1.6"))) == ""

    sh('echo b > about.html; git commit -qam "Planted mistake"; git revert --no-edit HEAD')
    assert M["2.1"].check(sh(said("2.1"))) == ""
    assert M["2.2"].check(sh(said("2.2")))                                           # not merged yet
    sh("export GIT_COMMITTER_DATE='2030-01-01 10:00'; git switch -qc back; git commit -q --allow-empty -m 'Revert \"Coming soon\"'; git switch -q main; "
       "git merge -q --no-ff back -m 'Merge pull request #9 from someone/revert' -m 'Revert \"Coming soon\"'; git push -q origin main")
    assert sh(said("2.2")).strip() == 'Revert "Coming soon"' and M["2.2"].check(sh(said("2.2"))) == ""    # and no user name in it
    (repo / ".gitignore").write_text(".env\nnode_modules/\n*.log\n")
    assert M["2.3"].check(sh(said("2.3"))) == ""


def test_the_fence_does_what_the_mission_says():
    p = app_missions.FENCE["permissions"]
    assert agent_drills.decide(p, "Read", ".env") == "deny" and agent_drills.decide(p, "Bash", "git push --force x") == "deny"
    assert agent_drills.decide(p, "Bash", "git push origin main") != "deny"
    assert "allow" not in p                                                          # a cloud session would ignore it


def test_an_old_profile_keeps_its_finished_missions(monkeypatch, tmp_path):
    monkeypatch.setenv("FOUNDERS_SIM_HOME", str(tmp_path))
    Profile(course=["1.1", "2.5"], machine="windows").save()
    path = next(tmp_path.glob("profile*.json"))
    data = json.loads(path.read_text())
    del data["course_v"]
    path.write_text(json.dumps(data))
    p = Profile.load()
    assert p.course == ["t1.1", "t2.5"] and roadmap.next_mission(p).id == "1.1" and product.chosen(p) == "example"
    p.save()
    assert Profile.load().course == ["t1.1", "t2.5"]                                 # only once


def test_whats_current_says_how_old_it_is():
    assert all(p.sources and all(x in SOURCES for x in p.sources) and all(x in TERMS for x in p.terms) for p in current.PRACTICES)
    named = {x for p in current.PRACTICES for x in p.terms}
    assert named >= {t.id for t in TERMS.values() if t.category == "ai" and t.shelf != "principle"}   # every fast-changing agent term is there
    then = datetime.strptime(current.CHECKED, "%B %Y").date()
    assert "treat" not in current.freshness(then) and "4 months ago" in current.freshness(then + timedelta(days=123))
    out = run(make_session(), "course current")
    assert "Lasts" in out and "https://code.claude.com" in out and current.CHECKED in out


def test_real_missions_accept_what_git_really_prints():
    """Do each mission's git steps (in the simulated git, which test_git.py compares with the real one)."""
    s = make_session()
    p = s.profile

    def done(mid, *lines):
        out = run(s, *lines).strip().splitlines()[-1]
        s.io.answers = [out]
        assert mid not in p.course
        assert "done" in run(s, f"course done {mid}"), (mid, out)
        assert mid in p.course
    done("t2.1", "git --version")
    done("t2.2", "mkdir -p ~/my-product && cd ~/my-product", "git init", 'echo "# My product" > README.md', "git add README.md",
         'git commit -m "Start"', "git rev-parse 'HEAD^{tree}'")
    done("t2.3", 'echo "hello founder" | git hash-object --stdin')
    done("t2.4", 'echo "one idea a day" > idea.txt && git add idea.txt && git commit -m "Add an idea"', "rm README.md", "git restore README.md",
         "git reset --hard HEAD~1 && ls", "git reset --hard 'HEAD@{1}' && ls", "git reflog -1")
    assert s.fs.is_file(HOME + "/my-product/idea.txt") and s.fs.is_file(HOME + "/my-product/README.md")
    done("t2.5", "git switch -c home-page", "echo hi > index.html", 'git add index.html && git commit -m "Add home page"', "git switch main",
         "git merge --no-ff --no-edit home-page", "git log --merges --oneline -1")
    done("t2.6", "printf '.env\\nnode_modules/\\n*.log\\n' > .gitignore", 'echo "TEST_KEY=not-a-real-key" > .env', "git add . && git commit -m ignore",
         "git check-ignore -v .env")
    s.io.answers = ["## main...origin/main [ahead 2]", "## main...origin/main"]
    assert "Not yet" in run(s, "course done t2.7") and "done" in run(s, "course done t2.7")
    assert Profile.load().course == p.course                                    # remembered for the next run


def test_missions_reject_wrong_proof():
    p = Profile()
    for m in roadmap.MISSIONS.values():
        assert roadmap.finish(p, m, "yes I did it") and roadmap.finish(p, m, "")
    assert "too old" in roadmap.MISSIONS["t2.1"].check("git version 2.17.1") and p.course == []


def test_course_screens():
    s = make_session()
    out = run(s, "course")
    assert out.index("WORKING WITH AI") < out.index("Directing agents") < out.index("STARTUP KNOW-HOW") < out.index("LIBRARY, optional")
    assert "course drill d2" in run(s, "course 1") and "planned" in run(s, "course 4") and "course drill g4" in run(s, "course t2")
    for i in range(1, 9):
        assert run(s, f"course {i}").startswith(f"Stage {i}")
    assert "git restore" in run(s, "course library") and run(s, "course t1").startswith("Library t1")
    assert "Claude app" in run(s, "course 1.1") and "Say to Claude:" in run(s, "course 1.1") and "REAL terminal" in run(s, "course t1.1")
    assert "no such drill" in run(s, "course drill zz") and "no such mission" in run(s, "course done 9.9")
    assert "too young" in run(s, "course drill c6") and "Count the inbox" in run(s, "next", "next", "course drill c1")
    assert "course 1.1" in run(s, "tutor") and {"2.1", "t2.1", "current"} <= set(s.shell.entity_completers["course"]())


# ----------------------------------------------------- the learner's computer
WINDOWS, MAC, LINUX = "Linux 6.6.87.2-microsoft-standard-WSL2", "Darwin 25.1.0", "Linux 6.8.0-49-generic"


def commands(mission) -> list[str]:
    """The lines of a mission that are typed into a terminal."""
    return [x for x in mission.steps if re.match(r"[a-z.]", x)]


def test_the_missions_follow_the_learners_computer():
    assert [machine_of(x) for x in (WINDOWS, MAC, LINUX, "Windows 11", "")] == ["windows", "mac", "linux", "", ""]
    s = make_session()
    both = run(s, "course t1.3")
    assert "In Ubuntu:  sudo apt install -y tmux" in both and "On a Mac:  brew install tmux" in both and "course t1.1" in both
    s.io.answers = [MAC]
    assert "Your computer: Mac" in run(s, "course done t1.1") and Profile.load().machine == "mac"
    out = run(s, "course t1.3")
    assert "brew install tmux" in out and "apt" not in out and "On a Mac" not in out
    assert "open index.html" in " ".join(roadmap.tailored(s.profile, roadmap.MISSIONS["t2.5"]).steps)
    s.io.answers = [WINDOWS]                                                              # a new computer: do 1.1 again
    run(s, "course done t1.1")
    out = run(s, "course t1.3")
    assert "apt install" in out and "brew" not in out and s.profile.course == ["t1.1"]
    assert "/mnt/c" in run(s, "course t1.4") and "explorer.exe" in " ".join(roadmap.tailored(s.profile, roadmap.MISSIONS["t2.5"]).steps)
    s.profile.machine = "linux"
    out = run(s, "course t1.3", "course t1.4")
    assert "apt install" in out and "/mnt/c" not in out and "brew" not in out


def test_nobody_is_sent_back_to_an_earlier_stage():
    def following(*done):
        found = roadmap.next_mission(Profile(course=list(done)))
        return found and found.id
    assert following() == "1.1" and following("1.1") == "1.2" and following("t1.1", "t3.7") == "1.1"      # the library doesn't count
    assert following("2.1") == "2.2"
    assert following(*(m for m in roadmap.COURSE_MISSIONS if m[0] != "1")) == "1.1"        # all the rest done: then the ones you skipped
    assert following(*roadmap.COURSE_MISSIONS) is None


def test_workbench_proofs():
    right = {"t1.1": MAC, "t1.2": "130", "t1.3": "tmux t3.4", "t1.4": "1.107.1", "t1.7": "work: 1 windows (created Tue Dec 22 11:44:51 2026)"}
    wrong = {"t1.1": "zsh: command not found: uname", "t1.2": "0", "t1.3": "tmux: command not found", "t1.4": "code: command not found",
             "t1.5": "bash: alias: play: not found", "t1.7": "no server running on /tmp/tmux-1000/default"}
    for mid, text in right.items():
        assert roadmap.MISSIONS[mid].check(text) == "", mid
    for mid, text in wrong.items():
        assert roadmap.MISSIONS[mid].check(text), mid


@pytest.mark.parametrize("shell, machine", [("bash", "windows"), ("zsh", "mac")])
def test_workbench_lines_work_in_the_real_shell(tmp_path, shell, machine):
    """Missions 1.1, 1.5 and 1.6 in the shell the learner has: a fresh home folder, lines typed as they are shown, notes included."""
    if not shutil.which(shell):
        pytest.skip(f"no {shell} here")
    env = {"HOME": str(tmp_path), "ZDOTDIR": str(tmp_path), "PATH": "/usr/bin:/bin", "TERM": "dumb"}
    me = Profile(machine=machine)

    def typed(*lines):
        done = subprocess.run([shell, "-i"], input="\n".join(lines) + "\n", env=env, cwd=tmp_path, capture_output=True, text=True, timeout=20)
        return done.stdout, done.stderr

    def steps(mid):
        return commands(roadmap.tailored(me, roadmap.MISSIONS[mid]))
    typed(*steps("t1.1"))
    typed(*steps("t1.5"))
    out, _ = typed("alias play      # it's still there in a new window")
    line = next(x for x in out.splitlines() if "play=" in x)
    assert roadmap.MISSIONS["t1.5"].check(line[line.index("play="):]) == "" and workbench_missions.PLAY in line

    (tmp_path / "workbench").mkdir()
    script = tmp_path / "workbench/greet.sh"
    script.write_text(workbench_missions.GREET_FILE)
    out, err = typed("cd ~/workbench", "./greet.sh Ada")
    assert "permission denied" in (out + err).lower()
    script.write_text(workbench_missions.GREET_FILE + "echo That was everybody")              # no line break at the end: fine
    out, _ = typed("cd ~/workbench", *(x for x in steps("t1.6") if x.startswith(("chmod", "./greet.sh Ada Linus"))))
    ids = re.findall(r"\b[0-9a-f]{40}\b", out)
    assert len(ids) == 1 and roadmap.MISSIONS["t1.6"].check(ids[0]) == ""


def test_every_line_for_a_mac_is_good_zsh(tmp_path):
    if not shutil.which("zsh"):
        pytest.skip("no zsh here")
    for m in roadmap.MISSIONS.values():
        for line in commands(roadmap.tailored(Profile(machine="mac"), m)):
            if "<" not in line:                                                               # "<the address GitHub shows>" is for you to fill in
                (tmp_path / "line").write_text(line + "\n")
                done = subprocess.run(["zsh", "-n", str(tmp_path / "line")], capture_output=True, text=True)
                assert done.returncode == 0, (m.id, line, done.stderr)


# ------------------------------------------------------ the learner's product
MINE = {"name": "Boat Club [beta]", "who": "small rowing clubs", "what": "Members book a boat, and nobody books the same one twice."}


def test_the_course_asks_once_and_then_talks_about_your_product():
    s = make_session()
    assert "building" not in run(s, "course t2.1").split("Why")[0] and not s.io.asked      # no question before it is needed
    s.io.answers = ["idea of my own", *MINE.values()]
    out = run(s, "course t2.5")
    assert "Boat Club [beta]" in out and "Mission t2.5" in out and len(s.io.asked) == 4
    assert "# Boat Club [beta]\n\nMembers book" in out and "## Who it is for\nsmall rowing clubs\n?" in out
    assert "exam planner answers it" in out and "letter" not in out                        # the example is offered, not pushed
    assert MINE["what"] in run(s, "course t3.2") and "seal a letter" not in run(s, "course t3.2")
    assert len(s.io.asked) == 4 and Profile.load().product == MINE                         # asked once, remembered in the next run
    assert "Boat Club [beta]" in run(s, "course") and "rowing clubs" in run(s, "course product")
    assert run(s, "course example") == product.SPEC_TEXT


def test_no_idea_yet_practises_with_the_planner_and_can_switch():
    s = make_session(answers=[1])
    assert "The sealed letter" in run(s, "course t2.5") and len(s.io.asked) == 1
    assert product.chosen(s.profile) == "example" and product.SPEC_TEXT in run(s, "course t2.5")
    s.profile.course += ["t2.5", "t3.2"]
    s.io.answers = [0, *MINE.values()]
    out = run(s, "course product change")
    assert "SPEC.md" in out and "CLAUDE.md" in out and s.profile.course == ["t2.5", "t3.2"]
    assert product.chosen(s.profile) == "own"


def test_stopping_halfway_changes_nothing():
    s = make_session(answers=[0, "Boat Club", "  "])
    assert "Nothing saved" in run(s, "course t2.5") and s.shell.last_status == 1 and s.profile.product == {}
    product.use_own(s.profile, MINE)
    s.io.answers = [0, "Other", ""]
    run(s, "course product change")
    assert s.profile.product == MINE


def test_a_learner_who_started_with_the_planner_loses_nothing():
    old = Profile(course=["t2.1", "t2.2", "t2.3", "t2.4", "t2.5"])                              # a profile from before the question existed
    s = make_session(profile=old)
    assert "seal a letter" in run(s, "course t3.2") and product.SPEC_TEXT in run(s, "course t2.5") and not s.io.asked
    assert "The sealed letter" in run(s, "course product") and len(old.course) == 5


def test_the_example_stays_out_of_missions_about_your_own_product():
    p = Profile(product=dict(MINE))
    for m in roadmap.MISSIONS.values():
        mine = roadmap.tailored(p, m)
        text = " ".join([mine.title, mine.why, mine.ask, *mine.steps, *(c for _, c in mine.files)])
        assert "letter to" not in text and "seal" not in text, m.id
        assert mine.check is m.check                                                       # the proof does not depend on the product
    for st in roadmap.STAGES:
        assert not any(w in st.yours for w in ("exam", "letter", "planner", "student")), st.n


def test_open_questions_in_the_spec_can_be_found_with_grep(tmp_path):
    text = product.spec_for(MINE)
    assert not any(w in text for w in ("NAME", "WHAT", "WHO"))
    (tmp_path / "SPEC.md").write_text(text)
    line = next(x.split("      #")[0] for x in roadmap.tailored(Profile(product=dict(MINE)), roadmap.MISSIONS["t2.5"]).steps if x.startswith("grep"))
    s = make_session()
    s.fs.write(HOME + "/SPEC.md", text)
    real = subprocess.run(["bash", "-c", line], cwd=tmp_path, capture_output=True, text=True).stdout
    assert run(s, "cd ~", line).strip() == real.strip() and real.count("\n") == text.count("\n?") > 8


# ------------------------------------------------------------------- drills
def test_drills_can_be_solved_with_git():
    s = make_session()
    practice = "~/company/agents/practice"
    run(s, "course drill g1", f"cd {practice}/shop")
    log = run(s, "git log --oneline -- cart.py")
    bad = next(line.split()[0] for line in log.splitlines() if "Tidy" in line)
    assert "+    amount = amount + discount" in run(s, f"git show {bad}")
    assert "Not yet" in run(s, "answer g1 1234567") and "Correct" in run(s, f"answer g1 {bad}")

    assert "Not yet" in run(s, "course drill g2", "answer g2")
    assert "Correct" in run(s, f"cd {practice}/lost", "git reflog", "git reset --hard HEAD@{1}", "answer g2")

    assert "KEY = " in run(s, "course drill g3", f"cd {practice}/leak", "git log -p -- send.py | grep live")
    assert "Correct" in run(s, "answer g3 mk_live_EXAMPLE_7731")

    out = run(s, "course drill g4", f"cd {practice}/prices", "git merge agent/longer-trial", "answer g4")
    assert "CONFLICT" in out and "Not yet" in out
    s.fs.write(f"{COMPANY}/agents/practice/prices/prices.py", 'PLAN = "Basic"\nPRICE = 12\nTRIAL_DAYS = 30\n')
    assert "Correct" in run(s, "git add prices.py && git commit --no-edit", "answer g4")
    assert s.profile.bash_status("git_conflict") == "mastered"
    assert "sh_git_conflict" in s.game.notebook
    run(s, "course drill g4")                                                   # starting over from inside the folder is fine
    assert s.fs.is_dir(s.shell.cwd)


def test_agent_drills_say_what_is_wrong_until_it_is_right():
    s = make_session()
    practice = f"{COMPANY}/agents/practice"

    # d1: the reasons come one by one, the most dangerous first
    assert "secret" in run(s, "course drill d1", "answer d1")
    mem = practice + "/memory/CLAUDE.md"
    text = s.fs.read(mem)
    text = "".join(x for x in text.splitlines(True) if "sk_live" not in x)
    s.fs.write(mem, text)
    assert "stopped being true" in run(s, "answer d1")
    s.fs.write(mem, "# Tidy\n- Test: ./check.sh\n- Database: Postgres\n")
    assert "prices.py" in run(s, "answer d1")
    s.fs.write(mem, "# Tidy\n- Test: ./check.sh\n- prices.py: ask first\n- Work on a branch\n" + "- be nice\n" * 20)
    assert "12" in run(s, "answer d1")
    s.fs.write(mem, "# Tidy\n- Test: ./check.sh\n- prices.py: ask first\n- Work on a branch\n")
    assert "Correct" in run(s, "answer d1") and s.profile.terms["agents_md"]["ok"] == 1

    assert "Not yet" in run(s, "course drill d2", "answer d2 3") and "Correct" in run(s, "answer d2 step 5")

    # d3: the rules are tried out
    rules = practice + "/rules/.claude/settings.json"
    assert "git push origin main" in run(s, "course drill d3", "answer d3")
    s.fs.write(rules, '{"permissions": {"allow": ["Bash"],}}')
    assert "not valid JSON" in run(s, "answer d3")
    s.fs.write(rules, json.dumps({"permissions": {"allow": ["Bash"], "ask": ["Bash(git push *)", "Bash(npm *)"],
                                                  "deny": ["Read(./.env)", "Bash(rm -rf *)", "Bash(git push --force *)"]}}))
    assert "curl" in run(s, "answer d3")                                        # what nobody thought of must not run by itself
    s.fs.write(rules, json.dumps({"permissions": {"allow": ["Bash(./check.sh)", "Bash(git diff *)"],
                                                  "deny": ["Read(./.env)", "Bash(rm -rf *)", "Bash(git push --force *)"]}}))
    assert "Correct" in run(s, "answer d3")

    # d4: the script is run
    assert "only 2 stops" in run(s, "course drill d4", "answer d4")
    run(s, f"cd {practice}/guard", "sed -i 's/exit 1/exit 2/' guard.sh")
    assert "isn't told why" in run(s, "answer d4")
    run(s, "sed -i 's/founder.\"/founder.\" >\\&2/' guard.sh")
    assert "--force" in run(s, "answer d4")
    run(s, "sed -i \"s/grep -q 'rm -rf'/grep -qE 'rm -rf|--force'/\" guard.sh")
    assert "2" in run(s, "./guard.sh < call_1.json", "echo $?")
    assert "Correct" in run(s, "answer d4"), s.fs.read(practice + "/guard/guard.sh")
    assert not s.shell.exit_requested

    # d5: a second desk
    assert "still says 90" in run(s, "course drill d5", "answer d5")
    run(s, f"cd {practice}/desks", "git worktree add ../quickfix main", "cd ../quickfix", "sed -i 's/90 euro/9 euro/' page.html")
    assert "still says 90" in run(s, "answer d5")                               # not committed yet
    assert "Correct" in run(s, "git commit -am 'Right price'", "answer d5")
    assert s.profile.bash_status("git_worktree") != "unseen"
    run(s, "cd ../desks", "git worktree remove ../quickfix", "course drill d5")  # and it can be done again
    s.fs.write(practice + "/desks/checkout.py", "x\n")
    assert "half-finished" in run(s, "answer d5")

    assert "one of the four" in run(s, "course drill d6", "answer d6 275")
    assert "every time" in run(s, "answer d6 200")
    assert "Correct" in run(s, "answer d6 1100")
    for text in ("1,100", "1.100", "1.1M", "1100000", "1100 thousand"):
        assert agent_drills.why_not_bill(s, text) == ""
    assert roadmap.progress(s.profile, roadmap.STAGES[0])["drills"] == 5         # d5 is in the library


def test_the_settings_a_mission_gives_do_what_it_says():
    p = agent_missions.RULES["permissions"]
    assert agent_drills.decide(p, "Read", ".env") == "deny" and agent_drills.decide(p, "Bash", "./check.sh") == "allow"
    assert agent_drills.decide(p, "Bash", "git push origin main") == "ask" and agent_drills.decide(p, "Bash", "git push --force x") == "deny"


def test_agent_mission_files_work_in_real_bash_and_here(tmp_path):
    """The files the learner pastes on a real computer, tried in both worlds."""
    M = agent_missions
    s = make_session()
    run(s, "mkdir -p ~/my-product/.claude/hooks", "cd ~/my-product")
    (tmp_path / ".claude/hooks").mkdir(parents=True)
    for m in M.AGENT_MISSIONS:
        for path, text in m.files:
            mode = 0o755 if path.endswith(".sh") else 0o644
            s.fs.write(f"{HOME}/my-product/{path}", text, mode=mode)
            (tmp_path / path).write_text(text)
            (tmp_path / path).chmod(mode)

    def real(line):
        return subprocess.run(["bash", "-c", line], cwd=tmp_path, capture_output=True, text=True).stdout
    for line in ("echo '<title>x</title>' > index.html; ./check.sh; echo $?", "echo TODO >> index.html; ./check.sh; echo $?",
                 "echo hi > index.html; ./check.sh; echo $?", M.GUARD_TRY):
        assert run(s, line).strip() == real(line).strip(), line
    assert roadmap.MISSIONS["t3.5"].check(real(M.GUARD_TRY)) == ""
    settings = tmp_path / ".claude/settings.json"
    settings.write_text(M.pretty(M.RULES).replace("\n", "\n\n") + "   ")          # pasted with other spaces: still the same id
    assert roadmap.MISSIONS["t3.4"].check(real(M.JSON_ID)) == ""
    settings.write_text(M.pretty(M.RULES).replace("deny", "allow"))
    assert roadmap.MISSIONS["t3.4"].check(real(M.JSON_ID))
    assert "cd ~/my-product" in run(s, "course t3.5") and "\n#!/bin/bash\n" in run(s, "course t3.5")          # not indented


def test_agent_missions_check_the_proof():
    right = {"t3.1": "2.1.354 (Claude Code)", "t3.2": "Lanterna.", "t3.3": "a1b2c3d Merge branch 'questions'",
             "t3.6": "a1b2c3d Merge branch 'worktree-help' b2c3d4e Merge branch 'worktree-about' ", "t3.7": "41.5k 18k"}
    for mid, text in right.items():
        assert roadmap.MISSIONS[mid].check(text) == "", mid
    assert "BEFORE" in roadmap.MISSIONS["t3.7"].check("18k 41k") and roadmap.MISSIONS["t3.1"].check("command not found")


# ------------------------------------------------------- the product's code
def test_every_bug_is_visible_code():
    texts = {t for group in agents.BUG_TEXTS.values() for t in group}
    assert texts == set(codebase.BUGS)
    for bad, good in codebase.BUGS.values():
        assert bad != good
        for text in (bad, good):
            compile(text.replace("{n}", "_2"), "bug", "exec")


def test_agent_run_is_a_branch_and_merge_releases_it():
    s, r = with_run()
    bad = codebase.BUGS[r.bugs[0].text][0].replace("{n}", "")
    patch = s.fs.read(f"{COMPANY}/agents/runs/{r.id}/diff.patch")
    assert "+" + bad.splitlines()[0] in patch
    assert run(s, CODE, f"git diff main...agent/{r.id}").strip() in "\n".join(x.rstrip() for x in patch.splitlines()) + "\n"
    assert "src/flashcards" not in run(s, "git ls-files")                       # main is untouched until the merge
    found = [b for b in r.bugs]
    for b in found:
        b.found = True
    codebase.commit_fixes(s, r, found)
    repo = codebase.open_code(s)
    fixed = repo.blob(repo.snapshot(repo.branch(f"agent/{r.id}"))["src/flashcards/core.py"][1])
    assert all(codebase.BUGS[b.text][0].replace("{n}", "") not in fixed for b in found)
    assert "merged into main" in run(s, f"merge {r.id}")
    assert "src/flashcards/core.py" in run(s, "git ls-files") and "working tree clean" in run(s, "git status")
    assert run(s, "git branch").strip() == "* main" and "Merge branch" in run(s, "git log --oneline")


def test_merging_by_hand_is_not_releasing():
    s, r = with_run()
    out = run(s, CODE, f"git merge agent/{r.id}")
    assert "merging is not releasing" in out and not r.merged
    assert "Merged" in run(s, "cd", f"merge {r.id}") and r.merged


def test_git_trouble_never_stops_the_game():
    s, r = with_run()
    s.fs.write(f"{COMPANY}/product/code/src/flashcards.txt", "x")
    run(s, CODE, "rm -rf .git", f"review {r.id}", f"merge {r.id}")
    assert r.merged
    run(s, "cd ~/company", "agent run product/specs/flashcards.md")            # the repository is created again
    assert "agent/run_002" in run(s, CODE, "git branch")
    s.fs.lookup(f"{COMPANY}/product/code/.git/refs/heads/main").content = "nonsense\n"
    run(s, "review run_002")
    assert "Merged" in run(s, "merge run_002")

    s, r = with_run()                                                           # a file in the way: released, but git asks you to tidy up
    s.fs.mkdir(f"{COMPANY}/product/code/src/flashcards")
    s.fs.write(f"{COMPANY}/product/code/src/flashcards/core.py", "mine\n")
    assert "could not merge" in run(s, f"merge {r.id}") and r.merged
    assert s.fs.read(f"{COMPANY}/product/code/src/flashcards/core.py") == "mine\n"


def test_your_own_commits_survive_a_clash_with_the_agent():
    s, r = with_run()
    run(s, "merge run_001", "agent run product/specs/flashcards.md", CODE)
    run(s, "echo '# mine' >> src/flashcards/core.py", "git commit -am 'My own line'")
    out = run(s, "merge run_002")
    assert s.game.runs[1].merged and "kept both versions" in out
    core = run(s, "cat src/flashcards/core.py")
    assert "# mine" in core and "<<<<" not in core and core.count("def ") > 3


def test_discard_deletes_the_branch():
    s, r = with_run()
    assert "git branch -D" in run(s, f"agent discard {r.id}") and "agent/" not in run(s, CODE, "git branch")


def test_git_messages_for_the_simulator():
    s = make_session()
    assert "not a git repository" in run(s, "cd ~", "git status")
    assert "course t2" in run(s, "git push") and s.shell.last_status == 128
    assert "same object ids" in run(s, "man git")
    run(s, CODE)
    assert "main" in s.shell.entity_completers["git"]()


def test_course_in_the_browser_data():
    r = Runner()
    r.start("new", None, seed=4)
    data = snapshot(r.session, r)["course"]
    assert data["next"] == "1.1" and len(data["stages"]) == 8 and len(data["library"]) == 3 and data["current"]["rows"]
    hire, spec = data["stages"][0]["missions"][:2]
    assert data["product"] == {"kind": ""} and spec["asks_product"] and not hire["asks_product"]
    assert [x["say"] for x in hire["steps"]] == [False] * 4 + [True] and hire["place"] == "app"
    r.session.profile.product = dict(MINE)
    data = snapshot(r.session, r)["course"]
    spec = data["stages"][0]["missions"][1]
    assert data["product"]["name"] == MINE["name"] and not spec["asks_product"]
    assert spec["example"] == product.SPEC_TEXT and "small rowing clubs" in spec["files"][0]["content"]


def test_drills_can_be_done_with_buttons():
    """In the browser every drill of the course shows its files: read them and answer, or edit them and check."""
    r = Runner()
    r.start("new", None, seed=4)
    for d in [d for st in roadmap.STAGES for d in st.drills]:
        r.command(f"course drill {d}")
        card = next(c for c in snapshot(r.session, r)["challenges"] if c["id"] == d)
        assert card["files"] and not card["terminal"], d
        assert all(r.session.fs.is_file(f"{COMPANY}/{f}") for f in card["files"]), d
