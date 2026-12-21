"""The course, its real-laptop missions, the git drills, and the product's code repository."""
from founders_sim.game import agents, codebase
from founders_sim.learn import roadmap
from founders_sim.learn.bash_lessons import LESSONS
from founders_sim.learn.missions import BY_ID
from founders_sim.learn.profile import Profile
from founders_sim.learn.sources import SOURCES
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
    assert [st.n for st in roadmap.STAGES] == list(range(1, 10))
    covered = [x for st in roadmap.STAGES for x in st.lessons]
    assert sorted(covered) == sorted(LESSONS)                                   # every lesson has its stage, once
    for st in roadmap.STAGES:
        assert all(BY_ID[d].setup for d in st.drills) and all(x in SOURCES for x in st.sources)
        assert st.picture and st.goal and st.lasts and st.state in ("ready", "sim only", "planned")
    assert set(gitcmd.LESSON_OF.values()) | {"git_conflict"} == {x for x in LESSONS if x.startswith("git_")}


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
    done("2.1", "git --version")
    done("2.2", "mkdir -p ~/my-product && cd ~/my-product", "git init", 'echo "# My product" > README.md', "git add README.md",
         'git commit -m "Start"', "git rev-parse 'HEAD^{tree}'")
    done("2.3", 'echo "hello founder" | git hash-object --stdin')
    done("2.4", 'echo "one idea a day" > idea.txt && git add idea.txt && git commit -m "Add an idea"', "rm README.md", "git restore README.md",
         "git reset --hard HEAD~1 && ls", "git reset --hard 'HEAD@{1}' && ls", "git reflog -1")
    assert s.fs.is_file(HOME + "/my-product/idea.txt") and s.fs.is_file(HOME + "/my-product/README.md")
    done("2.5", "git switch -c home-page", "echo hi > index.html", 'git add index.html && git commit -m "Add home page"', "git switch main",
         "git merge --no-ff --no-edit home-page", "git log --merges --oneline -1")
    done("2.6", "printf '.env\\nnode_modules/\\n*.log\\n' > .gitignore", 'echo "TEST_KEY=not-a-real-key" > .env', "git add . && git commit -m ignore",
         "git check-ignore -v .env")
    s.io.answers = ["## main...origin/main [ahead 2]", "## main...origin/main"]
    assert "Not yet" in run(s, "course done 2.7") and "done" in run(s, "course done 2.7")
    assert "last mission" in s.io.output()
    assert Profile.load().course == p.course                                    # remembered for the next run


def test_missions_reject_wrong_proof():
    p = Profile()
    for m in roadmap.MISSIONS.values():
        assert roadmap.finish(p, m, "yes I did it") and roadmap.finish(p, m, "")
    assert "too old" in roadmap.MISSIONS["2.1"].check("git version 2.17.1") and p.course == []


def test_course_screens():
    s = make_session()
    assert "2  The safety net" in run(s, "course") and "course drill g4" in run(s, "course 2") and "planned" in run(s, "course 5")
    for i in range(1, 10):
        assert run(s, f"course {i}").startswith(f"Stage {i}")
    assert "no such drill" in run(s, "course drill zz") and "no such mission" in run(s, "course done 9.9")
    assert "course" in run(s, "tutor") and "2.1" in s.shell.entity_completers["course"]()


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
    assert "course 2" in run(s, "git push") and s.shell.last_status == 128
    assert "same object ids" in run(s, "man git")
    run(s, CODE)
    assert "main" in s.shell.entity_completers["git"]()


def test_course_in_the_browser_data():
    r = Runner()
    r.start("new", None, seed=4)
    data = snapshot(r.session, r)["course"]
    assert data["next"] == "2.1" and len(data["stages"]) == 9 and len(data["stages"][1]["missions"]) == 7
