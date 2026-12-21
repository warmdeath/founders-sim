"""Runs the game for the web UI.

The game engine was written for a terminal: a command prints as it goes
and may stop halfway to ask a question (an investor's question, "merge
anyway?", the nano editor). The browser works in request/response.

The bridge: every action is run in a worker thread. When the game asks
something, the worker pauses and the HTTP request returns the output so
far plus the question. The browser shows it; its answer is a second
request that wakes the worker up. No game code had to change.
"""
from __future__ import annotations

import io as _io
import queue
import threading
import traceback

from rich.console import Console
from rich.markup import escape
from rich.terminal_theme import MONOKAI
from rich.text import Text

from .. import save as savefile
from .. import sync
from ..ui.io import IO, THEME
from ..learn.profile import Profile

WAIT_SECONDS = 120          # an action that neither finishes nor asks within this time is reported as stuck


class WebIO(IO):
    """IO that records rich output as HTML and turns questions into
    'pending question' records for the browser."""

    interactive = False
    web = True

    def __init__(self):
        self.buffer = _io.StringIO()
        console = Console(file=self.buffer, record=True, width=88, theme=THEME, color_system="truecolor",
                          force_terminal=True, highlight=False, emoji=True)
        super().__init__(console)
        self.ask_hook = None            # set by the Runner: payload dict -> answer

    def take_html(self) -> str:
        # MONOKAI: colours chosen for a dark background, which is what the output panels use
        html = self.console.export_html(theme=MONOKAI, clear=True, inline_styles=True, code_format="{code}")
        self.buffer.seek(0)
        self.buffer.truncate()
        return html

    def _question(self, payload: dict):
        if self.ask_hook is None:
            return payload.get("default")
        return self.ask_hook(payload)

    def choose(self, title, options, default=0):
        answer = self._question({"kind": "choose", "title": Text.from_markup(title.strip()).plain,
                                 "options": list(options), "default": default})
        try:
            index = int(answer)
        except (TypeError, ValueError):
            index = default
        index = max(0, min(len(options) - 1, index))
        self.print(f"  [dim]→ {escape(options[index])}[/dim]", markup=True)
        return index

    def ask(self, prompt):
        answer = self._question({"kind": "ask", "title": Text.from_markup(prompt.strip()).plain, "default": ""})
        self.print(f"  [dim]→ {escape(str(answer))}[/dim]")
        return str(answer or "")

    def edit(self, text, title=""):
        answer = self._question({"kind": "edit", "title": title, "text": text, "default": None})
        return answer if isinstance(answer, str) else None


class Busy(Exception):
    pass


class Runner:
    """Holds the one game session of this server and runs actions on it."""

    def __init__(self):
        self.io = WebIO()
        self.io.ask_hook = self._ask
        self.session = None
        self.profile = Profile.load()
        self.question: dict | None = None
        self._answers: queue.Queue = queue.Queue()
        self._paused = threading.Event()      # set when the worker finished OR is waiting for an answer
        self._worker: threading.Thread | None = None
        self.ended = False                     # the current run just ended (debrief shown)
        self.lock = threading.Lock()

    # ------------------------------------------------------------- worker
    def _ask(self, payload: dict):
        """Called inside the worker thread when the game asks something."""
        self.question = payload
        self._paused.set()
        answer = self._answers.get()
        self.question = None
        return answer

    @property
    def busy(self) -> bool:
        return self._worker is not None and self._worker.is_alive()

    def run(self, action) -> dict:
        """Start `action()` in a worker and wait until it finishes or asks."""
        with self.lock:
            if self.busy:
                raise Busy("answer the open question first")
            self._paused.clear()

            def target():
                try:
                    action()
                except Exception:                       # never kill the server; show the error instead
                    self.io.print(f"[bad]Internal error[/bad]\n{escape(traceback.format_exc())}", markup=True)
                finally:
                    self._paused.set()

            self._worker = threading.Thread(target=target, daemon=True)
            self._worker.start()
        return self._collect()

    def answer(self, value) -> dict:
        if self.question is None or not self.busy:
            raise Busy("there is no open question")
        self._paused.clear()
        self._answers.put(value)
        return self._collect()

    def _collect(self) -> dict:
        """Wait until the worker asks something or finishes, then hand over its output."""
        self._paused.wait(WAIT_SECONDS)
        question = self.question
        if question is None and self._worker is not None:
            self._worker.join(timeout=5)               # finishing: let the thread end before the next action
        html = self.io.take_html()
        if question is None and self.busy:
            html += "<p>(Still working... this action is taking unusually long.)</p>"
        return {"html": html, "question": question, "ended": self.ended}

    # ------------------------------------------------------------ actions
    def command(self, line: str, recalled: bool = False) -> dict:
        """Run one shell command line exactly as if it had been typed (`recalled` = fetched with the Up arrow)."""
        if self.session is None:
            raise Busy("no game is running - start or continue one first")
        if self.ended:                             # saving now would bring a finished run back to life
            raise Busy("this run is over - start the next one")

        def action():
            from ..game import debrief
            s = self.session
            self.io.print(f"[bold green]founder@{s.game.company.lower()}[/]:[bold blue]{s.shell.prompt_path()}[/]$ "
                          f"{escape(line)}", markup=True, highlight=False)
            if recalled:
                s.on_use("up_arrow", True)
            s.shell.run_line(line)
            s.after_line(line)
            if s.game.ended and not self.ended:
                debrief.finish_run(s)
                savefile.delete_save()
                sync.push(self.io, f"finished run {s.game.run_number} ({s.game.ended})")
                self.ended = True
                return
            if s.shell.exit_requested:                 # `quit` / `exit` in the browser = save and sync
                s.shell.exit_requested = False
                savefile.save(s)
                self.io.print("[dim]Game saved. You can close this tab; `python3 -m founders_sim --web` "
                              "brings you back.[/dim]", markup=True)
                sync.push(self.io, f"quit in week {s.game.week} of {s.game.company}")
                return
            savefile.save(s)                           # the web app saves after every action
        return self.run(action)

    def start(self, mode: str, scenario: str | None = None, seed: int | None = None) -> dict:
        """mode = 'continue' (load the save) or 'new' (start a new run)."""
        from ..app import build_shell, intro, start_new
        from ..game.scenarios import SCENARIOS

        def action():
            self.ended = False
            self.profile = Profile.load()
            if mode == "continue" and savefile.has_save():
                loaded = savefile.load(self.io, self.profile)
                if loaded is not None:
                    self.session, state = loaded
                    build_shell(self.session, state)
                    self.io.print(f"[good]Continuing {self.session.game.company}, week {self.session.game.week}."
                                  "[/good]", markup=True)
                    return
                self.io.print("[bad]The save file could not be read; starting a new run.[/bad]", markup=True)
            chosen = "focusly" if self.profile.runs == 0 else (scenario if scenario in SCENARIOS else None)
            self.session = start_new(self.io, self.profile, chosen, seed)
            build_shell(self.session, None)
            intro(self.session)
            savefile.save(self.session)
        return self.run(action)

    def save(self) -> dict:
        def action():
            if self.session is not None and not self.ended:
                savefile.save(self.session)
                self.io.print(f"Saved to {savefile.save_path()}")
            sync.push(self.io, "saved from the web app")
        return self.run(action)
