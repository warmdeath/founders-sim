"""The web UI's backend: the runner (pause-for-a-question bridge), the state
snapshot and the HTTP server."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from founders_sim.game.state import Deal
from founders_sim.web.runner import Busy, Runner
from founders_sim.web.server import make_server
from founders_sim.web.state import glossary


def started(scenario=None):
    r = Runner()
    res = r.start("new", scenario, seed=4)
    assert r.session is not None and "Mission 1" in res["html"]
    r.session.game.guided = False
    return r


def test_commands_run_like_typed_and_return_html():
    r = started()
    res = r.command("interview maria")
    assert "founder@focusly" in res["html"] and "Interviewed Maria Conti" in res["html"]
    assert res["question"] is None and r.session.game.leads["maria"].interviewed
    res = r.command("ls customers/notes | wc -l")
    assert ">1<" in res["html"].replace(" ", "") or "1\n" in res["html"]


def test_a_question_pauses_the_command_until_answered():
    r = started()
    g = r.session.game
    g.idea = 0
    f = g.features["flashcards"]
    f.progress, f.quality = 1.0, 0.9
    g.reputation = 30
    res = r.command("launch")                      # low fit -> the game asks for confirmation
    q = res["question"]
    assert q and q["kind"] == "choose" and len(q["options"]) == 2
    with pytest.raises(Busy):
        r.command("status")                        # can't start another action meanwhile
    res = r.answer(1)                              # "wait"
    assert res["question"] is None and "hold the launch" in res["html"]
    assert g.flag("launches") == 0


def test_number_questions_and_edit_questions():
    r = started()
    g = r.session.game
    g.idea = 0
    g.features["flashcards"].progress = 1.0
    g.features["flashcards"].quality = 0.9
    g.deals["galli"] = Deal("galli", "Galli & Partners", "mid", 1400, "", 1, 1, "open", 0, 1)
    g.week = 5
    res = r.command("sales galli")
    assert res["question"]["kind"] == "ask" and "annual contract value" in res["question"]["title"]
    res = r.answer("16.8k")
    assert "Right" in res["html"] and r.session.profile.terms["acv"]["ok"] == 1
    res = r.command("nano reports/notes.txt")
    assert res["question"]["kind"] == "edit"
    r.answer("hello from the browser")
    assert r.session.fs.read("/home/founder/company/reports/notes.txt") == "hello from the browser\n"


def test_quit_in_the_browser_saves_instead_of_exiting(tmp_path):
    from founders_sim import save as savefile
    r = started()
    res = r.command("quit")
    assert "Game saved" in res["html"] and savefile.has_save() and not r.session.shell.exit_requested
    r2 = Runner()
    r2.start("continue")
    assert r2.session.game.company == "Focusly"


def test_glossary_covers_the_whole_curriculum():
    r = started()
    data = glossary(r.session)
    assert sum(len(t["terms"]) for t in data["tiers"]) >= 190 and len(data["lessons"]) >= 38


RUNNERS = {}


@pytest.fixture
def server():
    httpd = make_server(0)
    httpd.RequestHandlerClass.runner = RUNNERS["now"] = Runner()
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def call(base, path, body=None, header=True, host=None):
    req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                 method="POST" if body is not None else "GET")
    req.add_header("Content-Type", "application/json")
    if header:
        req.add_header("X-Founders", "1")
    if host:
        req.add_header("Host", host)
    with urllib.request.urlopen(req) as resp:
        ctype = resp.headers["Content-Type"]
        data = resp.read()
        return json.loads(data) if "json" in ctype else data.decode()


def test_http_api_end_to_end(server):
    assert "<title>" in call(server, "/")
    assert "function" in call(server, "/static/app.js")
    info = call(server, "/api/start-info")
    assert info["first_run"] and info["save"] is None
    res = call(server, "/api/start", {"mode": "new"})
    assert res["state"]["game"]["company"] == "Focusly"
    res = call(server, "/api/command", {"line": "interview maria luca"})
    assert res["state"]["kpi"]["customers"] == 0 and sum(l["interviewed"] for l in res["state"]["leads"]) == 2
    note = call(server, "/api/file?path=customers/notes/maria.md")
    assert "Interview: Maria Conti" in note["content"]
    assert "interview " in call(server, "/api/complete?text=inter")["options"]
    call(server, "/api/command", {"line": "idea pick 1"})
    call(server, "/api/command", {"line": "spec new flashcards"})
    call(server, "/api/file", {"path": "product/specs/flashcards.md", "content": "# Spec\nfeature: flashcards\n"})
    assert call(server, "/api/file?path=product/specs/flashcards.md")["content"].startswith("# Spec")
    assert "WHAT IT IS" in call(server, "/api/notebook?key=customer_interview")["text"]


def test_http_api_refuses_other_sites_and_hosts(server):
    with pytest.raises(urllib.error.HTTPError) as err:
        call(server, "/api/start", {"mode": "new"}, header=False)   # a cross-site form can't send the header
    assert err.value.code == 403
    with pytest.raises(urllib.error.HTTPError) as err:
        call(server, "/api/start-info", host="evil.example")         # DNS rebinding
    assert err.value.code == 403
    with pytest.raises(urllib.error.HTTPError) as err:
        call(server, "/static/../server.py")
    assert err.value.code == 404


def test_end_of_run_shows_the_debrief_and_starts_the_next_run():
    from founders_sim import save as savefile
    r = started()
    r.session.game.energy = 5
    res = r.command("crunch")                      # energy hits 0: burnout ends the run
    assert res["ended"] and "What went well" in res["html"] and not savefile.has_save()
    assert r.session.profile.runs == 1
    res = r.start("new", "ledgerly")               # run 2: the player picks the scenario
    assert r.session.game.company == "Ledgerly" and r.session.game.run_number == 2 and not res["ended"]


# ---------------------------------------------- bugs found in the review of the web UI
def test_brackets_in_a_command_are_text_not_colours():
    r = started()
    res = r.command("echo '[/x]' > reports/a.txt; cat reports/a.txt")
    assert res["html"].count("[/x]") == 2 and r.session.fs.read("/home/founder/company/reports/a.txt") == "[/x]\n"
    assert "[a-z]" in r.command("grep '[a-z]' product/ideas.md")["html"]
    assert r.command("course done 2.1")["question"]["kind"] == "ask"
    assert "Not yet" in r.answer("[/x]")["html"]


def test_a_finished_run_stays_finished(server):
    from founders_sim import save as savefile
    call(server, "/api/start", {"mode": "new"})
    r = RUNNERS["now"]
    r.session.game.energy = 5
    assert call(server, "/api/command", {"line": "crunch"})["ended"] and r.session.profile.runs == 1
    for path, body in (("/api/command", {"line": "status"}), ("/api/file", {"path": "reports/x.txt", "content": "x"})):
        with pytest.raises(urllib.error.HTTPError) as err:
            call(server, path, body)
        assert err.value.code == 409
    assert not savefile.has_save()


def test_reload_during_a_question_gets_it_back(server):
    call(server, "/api/start", {"mode": "new"})
    call(server, "/api/command", {"line": "nano reports/n.txt"})
    assert call(server, "/api/start-info")["question"]["kind"] == "edit"
    assert call(server, "/api/answer", {"value": "kept"})["state"] and call(server, "/api/start-info")["question"] is None


def test_buttons_work_after_cd():
    r = started()
    r.session.game.idea = 0
    for line in ("spec new flashcards", "cd customers", "spec new exam_planner --from product/specs/flashcards.md"):
        r.command(line)
    assert "Score" in r.command("spec check product/specs/flashcards.md")["html"]
    r.command("agent run product/specs/flashcards.md --agents 1 --model fast")
    assert len(r.session.game.runs) == 1


def test_tab_and_up_arrow_count_in_the_browser(server):
    call(server, "/api/start", {"mode": "new"})
    call(server, "/api/complete?text=inter")
    call(server, "/api/command", {"line": "pwd", "recalled": True})
    used = RUNNERS["now"].session.game.used
    assert used["tab"] and used["up_arrow"]
