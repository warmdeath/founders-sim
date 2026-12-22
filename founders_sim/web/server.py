"""A small local web server for the browser UI (`python3 -m founders_sim --web`).

Standard library only. It listens on 127.0.0.1, so only this computer
can reach it, and every request that changes something must carry the
header `X-Founders: 1` - a page from another website cannot add that
header, so it cannot drive your game behind your back.

API (all JSON):
    GET  /api/start-info              is there a save, scenarios, profile progress
    POST /api/start      {mode, scenario}   'continue' or 'new'
    GET  /api/state                   everything the UI shows (see state.py)
    POST /api/command    {line}       run a shell command line, exactly as typed
    POST /api/answer     {value}      answer the question the game is asking
    POST /api/save                    save (and git-sync, if set up)
    GET  /api/file?path=...           read a file from the virtual company folder
    POST /api/file       {path, content}   write a file (the spec editor)
    GET  /api/complete?text=...       Tab completion for the terminal
    GET  /api/notebook?key=...        one notebook entry
    GET  /api/glossary                the whole curriculum with mastery
"""
from __future__ import annotations

import json
import mimetypes
import platform
import shutil
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .. import save as savefile
from .. import sync
from ..vfs import COMPANY, VFSError
from .runner import Busy, Runner
from .state import glossary, media, snapshot, start_info

STATIC = Path(__file__).parent / "static"
ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


class Handler(BaseHTTPRequestHandler):
    runner: Runner          # set by make_server
    server_version = "FoundersSim/1"

    def log_message(self, format, *args):   # keep the terminal quiet
        pass

    # ----------------------------------------------------------- helpers
    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status: int = 200) -> None:
        self._send(status, json.dumps(data).encode(), "application/json")

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return host in ALLOWED_HOSTS          # blocks DNS-rebinding tricks

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > 2_000_000:
            raise ValueError("request too large")
        return json.loads(self.rfile.read(length) or b"{}")

    def _with_state(self, result: dict) -> dict:
        r = self.runner
        result["state"] = snapshot(r.session, r) if r.session is not None and not r.busy else None
        return result

    # ----------------------------------------------------------- routing
    def do_GET(self):
        if not self._host_ok():
            return self._send(403, b"forbidden host", "text/plain")
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        r = self.runner
        try:
            if url.path in ("/", "/index.html"):
                return self._static("index.html")
            if url.path.startswith("/static/"):
                return self._static(url.path[len("/static/"):])
            if url.path == "/api/start-info":
                return self._json(start_info(r))
            if r.session is None and url.path.startswith("/api/"):
                return self._json({"error": "no game running"}, 409)
            if url.path == "/api/state":
                if r.busy:
                    return self._json({"busy": True, "question": r.question})
                return self._json(snapshot(r.session, r))
            if url.path == "/api/media":
                return self._json(media())
            if url.path == "/api/file":
                path = query.get("path", "")
                return self._json({"path": path, "content": r.session.fs.read(path, COMPANY)})
            if url.path == "/api/complete":
                from ..shell.completion import ShellCompleter
                if not r.busy:
                    r.session.on_use("tab", True)      # the skill counts here as it does in the terminal
                fragment, options = ShellCompleter(r.session.shell).candidates(query.get("text", ""))
                return self._json({"fragment": fragment, "options": options[:60]})
            if url.path == "/api/notebook":
                return self._json({"text": notebook_text(r.session, query.get("key", ""))})
            if url.path == "/api/glossary":
                return self._json(glossary(r.session))
            return self._json({"error": "not found"}, 404)
        except VFSError as exc:
            return self._json({"error": f"{exc.path}: {exc.reason}"}, 404)

    def do_POST(self):
        if not self._host_ok() or self.headers.get("X-Founders") != "1":
            return self._send(403, b"forbidden", "text/plain")
        url = urlparse(self.path)
        r = self.runner
        try:
            body = self._body()
            if url.path == "/api/start":
                return self._json(self._with_state(r.start(body.get("mode", "continue"), body.get("scenario"))))
            if url.path == "/api/command":
                line = str(body.get("line", "")).strip()[:2000]
                return self._json(self._with_state(r.command(line, bool(body.get("recalled")))))
            if url.path == "/api/answer":
                return self._json(self._with_state(r.answer(body.get("value"))))
            if url.path == "/api/save":
                return self._json(self._with_state(r.save()))
            if url.path == "/api/file":
                if r.session is None or r.busy or r.ended:
                    return self._json({"error": "not now"}, 409)
                s = r.session
                path = s.fs.normalize(str(body.get("path", "")), COMPANY)
                if not path.startswith(COMPANY + "/"):
                    return self._json({"error": "files can only be written inside ~/company"}, 400)
                s.fs.write(path, str(body.get("content", "")))
                s.shell.on_file_written(path)
                savefile.save(s)
                return self._json({"ok": True, "path": path})
            return self._json({"error": "not found"}, 404)
        except Busy as exc:
            return self._json({"error": str(exc), "question": r.question}, 409)
        except VFSError as exc:
            return self._json({"error": f"{exc.path}: {exc.reason}"}, 400)
        except (ValueError, TypeError) as exc:
            return self._json({"error": str(exc)}, 400)

    def _static(self, name: str):
        path = (STATIC / name).resolve()
        if STATIC.resolve() not in path.parents or not path.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        return self._send(200, path.read_bytes(), ctype)


def notebook_text(s, key: str) -> str:
    from ..learn.bash_lessons import LESSONS
    from ..learn.notebook import lesson_text, term_text
    from ..learn.terms import TERMS
    if key.startswith("sh_") and key[3:] in LESSONS:
        return lesson_text(LESSONS[key[3:]])
    if key in LESSONS and key not in TERMS:
        return lesson_text(LESSONS[key])
    if key in TERMS:
        if key not in s.game.notebook:
            return f"{TERMS[key].name}\n\nYou haven't met this term in the current run yet. It unlocks when the situation arises, or when you start a drill about it in the course."
        return term_text(s, TERMS[key])
    return "No such entry."


def make_server(port: int = 8765, runner: Runner | None = None) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"runner": runner or Runner()})
    for candidate in range(port, port + 20):           # if the port is taken, try the next ones
        try:
            return ThreadingHTTPServer(("127.0.0.1", candidate), handler)
        except OSError:
            continue
    raise OSError(f"no free port between {port} and {port + 19}")


def open_browser(url: str) -> None:
    """Open the default browser. In WSL, Linux has no browser of its own, so
    ask Windows to open the address (localhost is shared with Windows)."""
    if "microsoft" in platform.release().lower() and shutil.which("explorer.exe"):
        subprocess.Popen(["explorer.exe", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    try:
        webbrowser.open(url)
    except webbrowser.Error:
        pass


def serve(port: int = 8765, open_page: bool = True) -> int:
    from ..ui.io import TerminalIO
    console_io = TerminalIO()            # sync messages (and a conflict question) appear in this terminal
    sync.pull(console_io)
    runner = Runner()
    httpd = make_server(port, runner)
    url = f"http://localhost:{httpd.server_address[1]}/"
    print(f"Founder's Sim is running at {url}\nOpen it in your browser. Press Ctrl+C here to stop (your game is saved).")
    if open_page:
        threading.Timer(0.5, open_browser, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        httpd.server_close()
        if runner.session is not None and not runner.ended and not runner.busy:
            savefile.save(runner.session)
        sync.push(console_io, "closed the web app")
        print("Saved." + (" Synced." if sync.enabled() else ""))
    return 0
