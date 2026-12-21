"""Concept labs and videos: the data must be complete, and match the browser code."""
import re
from pathlib import Path

from founders_sim.learn import media
from founders_sim.learn.bash_lessons import LESSONS
from founders_sim.learn.terms import TERMS
from founders_sim.web.state import media as media_json
from tests.helpers import make_session, run

STATIC = Path("founders_sim/web/static")


def test_every_lab_is_complete_and_has_an_animation():
    code = "".join(f.read_text() for f in STATIC.glob("labs-*.js"))
    drawn = set(re.findall(r'^LAB\("(\w+)"', code, re.M))
    assert drawn == set(media.LABS)
    for lab in media.LABS.values():
        assert lab.group in media.GROUPS and 0 <= lab.answer < len(lab.options) and len(set(lab.options)) == len(lab.options)
        assert lab.why and lab.challenge and lab.takeaway and lab.simplified      # always say what is left out
        assert lab.terms or lab.lessons


def test_media_refers_to_real_entries_and_safe_links():
    for item in [*media.LABS.values(), *media.VIDEOS.values()]:
        assert set(item.terms) <= set(TERMS) and set(item.lessons) <= set(LESSONS), item.id
    urls = [v.url for v in media.VIDEOS.values()]
    assert len(set(urls)) == len(urls)
    for v in media.VIDEOS.values():
        assert v.url.startswith("https://") and " " not in v.url
        assert v.kind in ("video", "interactive", "article") and v.who and v.why and v.terms + v.lessons


def test_the_answers_to_the_guesses_are_right():
    assert round(40 / 0.10) == 400                              # bucket: new / churn
    assert round(1000 * 0.05 * 0.40 * 0.25) == 5                # funnel
    assert abs((1 - 0.20) * 1.25 - 1) < 1e-9                    # price
    cash, revenue, month = 30000, 1000, 0                       # runway: revenue passes costs in month 12
    while revenue < 3000:
        cash, revenue, month = cash + revenue - 3000, revenue * 1.1, month + 1
    assert month == 12 and cash > 0
    rate, n = 0.08 / 12, 60                                     # loan: more than half is owed at half time
    pay = 10000 * rate / (1 - (1 + rate) ** -n)
    left = 10000 * (1 + rate) ** 30 - pay * ((1 + rate) ** 30 - 1) / rate
    assert 5400 < left < 5600


def test_waterfall_lab_agrees_with_the_game():
    """The guess in the lab (€2M in, 1x, sold for €2M: founders get nothing) must match the game's own rules."""
    from founders_sim.game import funding
    from founders_sim.game.state import Holder
    g = make_session().game
    g.loans, g.safes = [], []
    g.holders = [Holder("You", "founder", 80, 0, 0, False), Holder("Fund", "investor", 20, 2e6, 1.0, False)]
    assert dict(funding.waterfall(g, 2e6))["You"] == 0
    assert dict(funding.waterfall(g, 20e6))["You"] == 16e6      # big exit: the investors convert


def test_lab_and_videos_commands():
    s = make_session()
    out = run(s, "lab")
    assert "The leaky bucket" in out and "--web" in out
    out = run(s, "lab churn")
    assert "Guess first: lab bucket" in out and "KEEP THIS" not in out          # the answer is not given away
    assert "Right." in run(s, "lab bucket 2") and "Not quite: it is 2" in run(s, "lab bucket 1")
    assert "no lab about" in run(s, "lab banana") and "usage" in run(s, "lab bucket 9").lower()
    assert "Kirsty Nathoo" in run(s, "videos safe")
    assert run(s, "videos | grep -c https").strip().startswith(str(len(media.VIDEOS)))
    assert "nothing about" in run(s, "videos banana")
    assert s.game.hours == s.game.hours_max                                      # free: learning costs no hours here


def test_notebook_entries_point_to_labs_and_videos():
    s = make_session(quiet=False)
    s.learn("churn")
    assert "play: lab bucket" in run(s, "cat notebook/*_churn.md")
    assert "WATCH & PLAY" in run(s, "nb pipe") or "WATCH & PLAY" in run(s, "ls | wc -l", "nb pipe")


def test_api_gives_the_browser_a_name_for_every_chip():
    data = media_json()
    for lab in data["labs"]:
        assert all(t in data["names"] for t in lab["terms"] + ["sh_" + x for x in lab["lessons"]])
