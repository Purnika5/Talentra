#!/usr/bin/env python3
"""Talentra website. Runs on the local MySQL database, at http://127.0.0.1:8000

    python server.py --database talentra

Needs Python 3.9+ and mysql-connector-python. The password is asked for at a hidden prompt, or read from the
environment variable TALENTRA_DB_PASSWORD. It is never written to a file. The server answers to this computer only.
Every request passes three checks before anything happens: who is asking, whether the database gives their role the
permission, and inside each function whether the record belongs to them.
"""
from __future__ import annotations

import argparse
import getpass
import ipaddress
import json
import mimetypes
import os
import secrets
import sys
import threading
import traceback
import webbrowser
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

try:
    import mysql.connector  # noqa: F401
except ImportError:
    print("One package is missing. Install it with this command, then start again:\n")
    print(f'  "{sys.executable}" -m pip install mysql-connector-python')
    sys.exit(1)

from talentra_web import admin, auth, campus, candidate, common, company, consultant, gigs, insight, jobs, people, profiles, studio  # noqa: F401  (they register their routes)
from talentra_web.averages import Averages
from talentra_web.core import ROUTES, Bad, Forbidden, NeedLogin, NotFound, SiteError
from talentra_web.db import Database, Error, explain_error

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"
SESSION, DEVICE = "talentra_session", "talentra_device"


class Site:
    """Takes a request, applies the rules, and calls the function that is registered for the address."""

    def __init__(self, db, averages):
        self.db, self.averages = db, averages
        insight.AVERAGES = averages

    # ---- addresses that do not need a permission
    def me(self, me, q):
        base = {"name": me.name, "id": me.id, "roles": sorted(me.roles), "perms": sorted(me.perms), "org": me.org, "candidate": me.candidate, "gig": me.gig, "lang": me.lang, "staff": me.staff,
                "pages": insight.own_pages(me)}
        return {**base, "unread": common.unread(self.db, me.id) if me.id else 0}

    def status(self, me, q):
        self.averages.refresh()
        return {"database": self.db.name, "averages": self.averages.state()}

    def lists(self, me, q):
        m = self.db.masters()
        r = self.db.rows
        return {**m, "languages": r("SELECT id, language_code code, language_name name FROM language WHERE is_active ORDER BY id"),
                "countries": r("SELECT country_code code, name, phone_code phone FROM country WHERE is_active ORDER BY id"),
                "industries": r("SELECT id, industry_name name FROM industry WHERE is_active ORDER BY industry_name"),
                "qualifications": r("SELECT id, qualification_name name FROM qualification WHERE is_active ORDER BY qualification_name"),
                "tax": {c: {k: v[0] for k, v in t.items()} for c, t in auth.TAX.items()}}

    def words(self, me, q):
        """The English text of every label with its translation. A label without one stays English, and is never shown as a key."""
        code = q.get("lang") or "en"
        if code == "en":
            return {"words": {}}
        return {"words": {r["en"]: r["t"] for r in self.db.rows(
            "SELECT e.translated_text en, t.translated_text t FROM ui_translation e JOIN language le ON le.id=e.language_id AND le.language_code='en' JOIN ui_translation t ON t.translation_key=e.translation_key "
            "JOIN language lt ON lt.id=t.language_id AND lt.language_code=%s WHERE e.is_active AND t.is_active ORDER BY e.translation_key LIKE 'web.%%'", (code,))}}

    def demo(self, me, q):
        """The demo accounts that setup_website.bat prepared, without their password."""
        try:
            d = json.loads((HERE / ".demo.json").read_text("utf-8"))
        except (OSError, ValueError):
            return {"rows": []}
        return {"rows": d.get(self.db.name, [])}

    OPEN = {"me": me, "status": status, "lists": lists, "words": words, "demo": demo}

    # ---- everything else
    def allow(self, me, name, ip):
        """The central permission check. The codes come from the tables role_permission and permission. A refusal is logged."""
        r = ROUTES[name]
        if r["open"]:
            return r
        if not me.id:
            raise NeedLogin("Please log in first.")
        if r["perm"] and not me.can(*r["perm"]):
            with self.db.tx(me.id, ip) as tx:
                tx.audit("access.denied", "permission", None, "rejected", page=name, needs=list(r["perm"]))
            raise Forbidden("Your role does not allow this.")
        return r

    def read(self, name, q, token, ip):
        me = auth.person(self.db, token)
        if name in self.OPEN:
            return self.OPEN[name](self, me, q)
        if name not in ROUTES or ROUTES[name]["write"]:
            raise NotFound("Not found.")
        return self.allow(me, name, ip)["fn"](me, q, self.db)

    def write(self, name, q, token, device, agent, ip):
        """Runs in one transaction. Returns the answer and the cookies to set."""
        if name in ("login", "register"):
            q["agent"] = agent
            with self.db.tx(None, ip) as tx:
                if name == "login":
                    s = auth.login(tx, q, device)
                else:
                    kind = auth.REGISTER.get(q.get("kind") or "")
                    if not kind:
                        raise Bad("Choose the kind of account.")
                    s = auth.open_session(tx, kind(tx, q), device, agent, address=auth.email(q))
            return {"ok": True}, s
        if name not in ROUTES or not ROUTES[name]["write"]:
            raise NotFound("Not found.")
        me = auth.person(self.db, token)
        fn = self.allow(me, name, ip)["fn"]
        for last in (False, True):
            try:
                with self.db.tx(me.id, ip) as tx:
                    out = fn(me, q, tx)
                break
            except Error as err:
                if err.errno != 1213 or last:             # two people changed the same rows: one more try
                    raise
        return out, {"token": "", "device": None} if out.pop("clear", False) else None


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"       # on Windows this would let two copies share one port


def ip_of(handler):
    """The address as the 4 or 16 bytes that the audit tables store."""
    return ipaddress.ip_address(handler.client_address[0]).packed


def site_key():
    """A secret of this installation, made once. It turns tax numbers into tokens that nobody can turn back."""
    f = HERE / ".site_key"
    if not f.exists():
        f.write_text(secrets.token_hex(32))
        try:
            f.chmod(0o600)
        except OSError:
            pass
    return bytes.fromhex(f.read_text().strip())


def make_handler(site, port):
    allowed = {f"localhost:{port}", f"127.0.0.1:{port}"}

    class Handler(BaseHTTPRequestHandler):
        server_version = "Talentra"
        sys_version = ""

        def send(self, code, body, kind="application/json; charset=utf-8", cache="no-store", cookies=()):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            for c in cookies:
                self.send_header("Set-Cookie", c)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def answer(self, code, data, cookies=()):
            self.send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), cookies=cookies)

        def cookie(self, name):
            try:
                c = SimpleCookie(self.headers.get("Cookie", "")).get(name)
            except CookieError:
                return None
            return c.value if c else None

        def call(self, work):
            """Runs the work and turns every kind of failure into an answer the page can show."""
            try:
                data, session = work()
                cookies = []
                if session:
                    keep = "HttpOnly; SameSite=Strict; Path=/"
                    cookies.append(f"{SESSION}={session['token']}; {keep}" + ("" if session["token"] else "; Max-Age=0"))
                    if session["device"]:
                        cookies.append(f"{DEVICE}={session['device']}; {keep}; Max-Age=31536000")
                self.answer(200, data, cookies)
            except SiteError as err:
                self.answer(err.status, {"error": str(err), "code": err.code, "field": err.field})
            except profiles.NotFound as err:
                self.answer(404, {"error": str(err)})
            except Error as err:
                if err.errno == 1062:
                    return self.answer(409, {"error": "This was saved already. Reload the page."})
                print("  database:", err, flush=True)
                self.answer(409 if err.errno == 1644 else 503, {"error": explain_error(err)})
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
            if url.path.startswith("/api/"):
                q = {k: v[0] for k, v in parse_qs(url.query).items()}
                return self.call(lambda: (site.read(url.path[5:], q, self.cookie(SESSION), ip_of(self)), None))
            path = (STATIC / (unquote(url.path).lstrip("/") or "index.html")).resolve()
            if STATIC not in path.parents or not path.is_file():
                return self.answer(404, {"error": "Page not found."})
            kind = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".woff2": "font/woff2",
                    ".svg": "image/svg+xml"}.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.send(200, path.read_bytes(), kind + ("; charset=utf-8" if kind.startswith("text/") else ""), "no-cache")

        do_HEAD = do_GET

        def do_POST(self):
            """Changes are only accepted from the site's own pages: JSON, with a matching Origin."""
            if not self.local():
                return
            size, origin = self.headers.get("Content-Length", "0"), self.headers.get("Origin", "")
            if not self.path.startswith("/api/") or not size.isdigit() or int(size) > 200_000:
                self.close_connection = True
                return self.answer(404, {"error": "Not found."})
            body = self.rfile.read(int(size))
            if origin.removeprefix("http://").lower() not in allowed or not self.headers.get("Content-Type", "").startswith("application/json"):
                return self.answer(403, {"error": "This request did not come from the Talentra pages."})
            try:
                q = json.loads(body or b"{}")
                if not isinstance(q, dict):
                    raise ValueError
            except ValueError:
                return self.answer(400, {"error": "The request was not valid."})
            self.call(lambda: site.write(self.path[5:], q, self.cookie(SESSION), self.cookie(DEVICE), self.headers.get("User-Agent", ""), ip_of(self)))

        def log_message(self, *args):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Start the Talentra website.")
    ap.add_argument("--host", default="127.0.0.1", help="MySQL server (default 127.0.0.1)")
    ap.add_argument("--db-port", type=int, default=3306, help="MySQL port (default 3306)")
    ap.add_argument("--user", default="talentra_app", help="MySQL user (default talentra_app, made by setup_website.bat)")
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
    auth.SITE_KEY = site_key()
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
