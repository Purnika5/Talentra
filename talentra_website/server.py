#!/usr/bin/env python3
"""Talentra website. Reads the local MySQL database and shows it at http://127.0.0.1:8000

    python server.py --database talentra

Needs Python 3.9+ and mysql-connector-python. The password is asked for at a hidden prompt, or read from the
environment variable TALENTRA_DB_PASSWORD. It is never written to a file. The site only reads: every
connection is opened read-only, and the server answers to this computer only.
"""
from __future__ import annotations

import argparse
import getpass
import json
import mimetypes
import os
import sys
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

try:
    import mysql.connector  # noqa: F401
except ImportError:
    print("One package is missing. Install it with this command, then start again:\n")
    print(f'  "{sys.executable}" -m pip install mysql-connector-python')
    sys.exit(1)

from talentra_web import profiles, tools
from talentra_web.averages import Averages
from talentra_web.db import Database, Error, explain_error

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"


class BadRequest(Exception):
    pass


def number(q, name, default=None, top=2 ** 53):
    raw = q.get(name, "")
    if raw == "" and default is not None:
        return default
    if not raw.isascii() or not raw.isdigit() or int(raw) > top:
        raise BadRequest(f"“{name}” must be a number.")
    return int(raw)


class Site:
    """All the answers the pages ask for."""

    def __init__(self, db, averages):
        self.db, self.averages = db, averages

    def status(self, q):
        self.averages.refresh()
        p = self.averages.data.get("platform", {})
        return {"database": self.db.name, "people": p.get("people"), "companies": p.get("companies"), "averages": self.averages.state()}

    def search(self, q):
        text = q.get("q", "").strip()[:80]
        return {"results": profiles.search(self.db, text) if len(text) >= 2 else [], "q": text}

    def page(self, q):
        role, key = q.get("role", ""), q.get("id", "")
        if role not in profiles.PAGES:
            raise BadRequest("Unknown page.")
        avg = self.averages.data
        if not key:
            key = profiles.example_id(self.db, avg, role)
            if key is None:
                if role == "college" and self.averages.running:
                    raise profiles.NotFound("College numbers are still being worked out. This page fills in by itself when they are ready.")
                raise profiles.NotFound("There is nothing to show here yet. Load the sample data first (see README.md).")
        elif role != "college":
            key = number({"id": key}, "id")
        return {"id": key, "role": role, **profiles.PAGES[role](self.db, avg, key)}

    def platform(self, q):
        return {"data": self.averages.data.get("platform"), "averages": self.averages.state()}

    def jobs(self, q):
        text = q.get("q", "").strip()[:200]
        if not text:
            raise BadRequest("Type the job you want first.")
        return tools.jobs(self.db, text, number(q, "offset", 0, 100_000))

    def recruiter_check(self, q):
        return tools.recruiter_check(self.db, q.get("phone", "")[:30])

    def example_phone(self, q):
        return tools.example_phone(self.db, q.get("kind", ""))

    def salary_lists(self, q):
        m = self.db.masters()
        return {"roles": m["roles"], "cities": m["cities"]}

    def salary(self, q):
        return tools.salary(self.db, number(q, "role"), number(q, "city", 0) or None)

    def scam_sample(self, q):
        return tools.sample_message(self.db, q.get("kind", ""))

    def scam(self, q):
        return tools.scam(self.db, q.get("text", "")[:5000])


GET = {"/api/status": "status", "/api/search": "search", "/api/page": "page", "/api/platform": "platform", "/api/jobs": "jobs",
       "/api/recruiter-check": "recruiter_check", "/api/example-phone": "example_phone", "/api/salary-lists": "salary_lists",
       "/api/salary": "salary", "/api/scam-sample": "scam_sample"}
POST = {"/api/scam": "scam"}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"       # on Windows this would let two copies share one port


def make_handler(site, port):
    allowed = {f"localhost:{port}", f"127.0.0.1:{port}"}

    class Handler(BaseHTTPRequestHandler):
        server_version = "Talentra"
        sys_version = ""

        def send(self, code, body, kind="application/json; charset=utf-8", cache="no-store"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def answer(self, code, data):
            self.send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"))

        def call(self, name, q):
            try:
                self.answer(200, getattr(site, name)(q))
            except BadRequest as err:
                self.answer(400, {"error": str(err)})
            except profiles.NotFound as err:
                self.answer(404, {"error": str(err)})
            except Error as err:
                print("  database:", err, flush=True)
                self.answer(503, {"error": explain_error(err)})
            except (BrokenPipeError, ConnectionError):
                pass
            except Exception:
                traceback.print_exc()
                self.answer(500, {"error": "Something went wrong in the server. The details are in the black window."})

        def local(self):
            if self.headers.get("Host", "").lower() in allowed:       # stops other websites from reaching this server
                return True
            self.answer(403, {"error": "This site only answers on this computer."})
            return False

        def do_GET(self):
            if not self.local():
                return
            url = urlsplit(self.path)
            if url.path in GET:
                return self.call(GET[url.path], {k: v[0] for k, v in parse_qs(url.query).items()})
            path = (STATIC / (unquote(url.path).lstrip("/") or "index.html")).resolve()
            if STATIC not in path.parents or not path.is_file():
                return self.answer(404, {"error": "Page not found."})
            kind = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".woff2": "font/woff2",
                    ".svg": "image/svg+xml"}.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.send(200, path.read_bytes(), kind + ("; charset=utf-8" if kind.startswith("text/") else ""), "no-cache")

        do_HEAD = do_GET

        def do_POST(self):
            if not self.local():
                return
            size = self.headers.get("Content-Length", "0")
            if self.path not in POST or not size.isdigit() or int(size) > 50_000:
                return self.answer(404, {"error": "Not found."})
            try:
                q = json.loads(self.rfile.read(int(size)) or b"{}")
                q = {k: v for k, v in q.items() if isinstance(v, str)}
            except (ValueError, AttributeError):
                return self.answer(400, {"error": "The request was not valid."})
            self.call(POST[self.path], q)

        def log_message(self, *args):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Start the Talentra website.")
    ap.add_argument("--host", default="127.0.0.1", help="MySQL server (default 127.0.0.1)")
    ap.add_argument("--db-port", type=int, default=3306, help="MySQL port (default 3306)")
    ap.add_argument("--user", default="talentra_seed", help="MySQL user (default talentra_seed)")
    ap.add_argument("--database", default="talentra", help="talentra or talentra_smoke")
    ap.add_argument("--port", type=int, default=8000, help="website port (default 8000)")
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser")
    ap.add_argument("--refresh", action="store_true", help="work out all averages again")
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")

    password = os.environ.get("TALENTRA_DB_PASSWORD")
    if password is None:
        password = getpass.getpass(f"Password for MySQL user {a.user} (stays invisible while you type): ")
    try:
        db = Database(a.host, a.db_port, a.user, password, a.database)
        accounts = db.value("SELECT COALESCE(MAX(id),0) FROM user_account")
    except Error as err:
        print("\n" + explain_error(err))
        sys.exit(1)
    if not accounts:
        print(f"\nThe database {a.database} is empty. The site will start, but the pages stay empty until the sample data is loaded.")
    averages = Averages(db, HERE / ".cache", f"{a.host}_{a.db_port}")
    try:
        httpd = Server(("127.0.0.1", a.port), make_handler(Site(db, averages), a.port))
    except OSError:
        print(f"\nPort {a.port} is already in use. Close the other window, or start again with --port {a.port + 1}")
        sys.exit(1)
    averages.refresh(force=a.refresh)
    address = f"http://127.0.0.1:{a.port}"
    print(f"\nTalentra is running at {address}  (database: {a.database})\nKeep this window open. Press Ctrl+C to stop.\n", flush=True)
    if not a.no_browser:
        threading.Timer(0.6, webbrowser.open, (address,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
