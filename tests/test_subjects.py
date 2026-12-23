"""The two pillars (agents, startup) and the terminal library are labelled everywhere, and
game commands can't be mistaken for real Linux commands."""
from founders_sim.learn import missions, subjects
from founders_sim.learn.bash_lessons import LESSONS
from founders_sim.learn.terms import TERMS, TIERS
from founders_sim.web.state import glossary as web_glossary
from tests.helpers import make_session, run


def test_every_game_command_has_a_subject_and_a_real_life_equivalent():
    s = make_session()
    game = {c.name for c in s.shell.commands.values() if c.kind == "game"}
    assert game == set(subjects.COMMANDS)
    for name, (subject, real_life) in subjects.COMMANDS.items():
        assert subject in ("", "agents", "startup") and real_life, name


def test_man_and_which_tell_game_commands_from_real_ones():
    s = make_session()
    out = run(s, "man pitch", "agent --help", "save --help")
    assert "GAME COMMAND (STARTUP)" in out and "GAME COMMAND (AGENTS)" in out and out.count("IN REAL LIFE") == 3
    assert "GAME COMMAND" not in run(s, "man grep", "ls --help")
    assert run(s, "which grep").splitlines()[0] == "/usr/bin/grep"
    assert run(s, "which pitch").splitlines()[0] == "/opt/founders-sim/bin/pitch"
    assert "pitch is /opt/founders-sim/bin/pitch" in run(s, "type pitch")
    assert "/opt/founders-sim/bin" in run(s, "echo $PATH")


def test_a_curriculum_stage_never_mixes_subjects():
    for tier in TIERS:                                      # because a whole stage gets one label
        assert len({subjects.of_term(t) for t in TERMS.values() if t.tier == tier}) == 1, tier


def test_progress_is_counted_per_subject():
    s = make_session()
    p = s.profile
    total = p.by_subject()
    assert total["terminal"]["total"] == len(LESSONS)
    assert total["agents"]["total"] + total["startup"]["total"] == len(TERMS)
    p.credit("spec"); p.credit("spec")
    assert p.by_subject()["agents"]["mastered"] == 1 and p.by_subject()["startup"]["mastered"] == 0
    assert p.weakest_subject() == "startup"                 # never the library, however empty it is


def notebook_bars(s) -> str:
    from founders_sim.learn.notebook import subject_bars
    return subject_bars(s.profile).plain


def test_glossary_can_show_one_subject():
    s = make_session()
    out = run(s, "glossary")
    assert max(len(line) for line in notebook_bars(s).splitlines()) <= 76      # fits an 80-column panel
    assert all(x in out for x in ("AGENTS", "STARTUP", "Stage 1", "Stage 2")) and "Shell skills" not in out
    agents = run(s, "glossary agents")
    assert "Stage 2" in agents and "Stage 1" not in agents and "Shell skills" not in agents
    terminal = run(s, "glossary terminal")
    assert "Shell skills" in terminal and "Stage 2" not in terminal
    run(s, "glossary cooking")
    assert s.shell.last_status != 0


def test_popups_missions_and_tutor_carry_the_label():
    s = make_session(quiet=False)
    out = run(s, "pwd", "status")
    assert "Shell skill" not in out and "STARTUP · New concept" in out          # pwd goes quietly into the library
    assert "sh_pwd" in s.game.notebook and "TERMINAL · Shell skill" in run(s, "ls")
    s.learn("spec")
    assert "AGENTS · New concept: Spec" in run(s, "pwd")
    assert {m.subject for m in missions.MISSIONS} == set(subjects.PILLARS) and all(m.click for m in missions.MISSIONS)
    assert set(subjects.CORE_SHELL) < set(LESSONS)
    tutor = run(s, "tutor")
    assert tutor.index("AGENTS") < tutor.index("STARTUP") and "TERMINAL" not in tutor


def open_challenge(cid):
    s = make_session()
    s.game.challenges = {c.id: "done" for c in missions.CHALLENGES if c.id != cid}
    s.game.week = 12
    s.game.flags.update(runs=3, reviews=1)
    assert "AGENTS" in missions.maybe_issue_challenge(s)
    return s


def test_agent_challenges_are_solvable_from_the_files():
    s = open_challenge("a1")
    assert "It feels fast and modern" in run(s, "cat agents/practice/weak_spec.txt")
    run(s, "answer a1 goal")
    assert s.game.challenges["a1"] == "open" and s.profile.terms["acceptance_criteria"]["bad"] == 1
    run(s, "answer a1 acceptance tests")
    assert s.game.challenges["a1"] == "done" and s.profile.terms["spec"]["ok"] == 1

    s = open_challenge("a2")
    failing = run(s, "grep -l FAIL agents/practice/*_tests.log")
    assert "beta" in failing and "gamma" in failing and "alpha" not in failing
    claims = run(s, "grep -l 'All tests pass' agents/practice/*_report.txt")
    assert "gamma" in claims and "beta" not in claims         # so gamma is the only false claim
    run(s, "answer a2 gamma")
    assert s.game.challenges["a2"] == "done"

    s = open_challenge("a3")
    run(s, "answer a3 4")
    assert s.game.challenges["a3"] == "done" and s.profile.terms["prompt_injection"]["ok"] == 1


def test_web_state_carries_the_subjects():
    from founders_sim.web.runner import Runner
    from founders_sim.web.state import snapshot
    r = Runner()
    r.start("new", None, seed=4)
    r.command("pwd")
    state = snapshot(r.session, r)
    assert state["game_commands"]["pitch"] == "startup" and state["game_commands"]["nb"] == ""
    assert "grep" not in state["game_commands"] and state["guide"]["mission"]["subject"] == "startup"
    assert state["notebook"][0]["subject"] == "terminal" and set(state["profile"]["subjects"]) == set(subjects.SUBJECTS)
    assert [t["subject"] for t in web_glossary(r.session)["tiers"]].count("agents") == 1
