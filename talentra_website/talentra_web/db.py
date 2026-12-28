"""Database access. Pages read through read-only connections; every change goes through one transaction (`tx`).
All values are passed as parameters, and all times are UTC."""
from __future__ import annotations

import contextlib
import datetime as dt
import decimal
import json
import math
import random
import re
import threading
import time

import mysql.connector
from mysql.connector import pooling

from .core import Bad


def _clean(value):
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (dt.datetime, dt.date)):
        return value.isoformat(sep=" ") if isinstance(value, dt.datetime) else value.isoformat()
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("utf-8", "replace")
    return value


def _show(value):
    """Like _clean, but bytes that are not text are shown as 0x…, and very long texts are cut."""
    if isinstance(value, (bytes, bytearray)):
        try:
            value = bytes(value).decode("utf-8")
            if not value.isprintable():
                raise ValueError
        except ValueError:
            return "0x" + bytes(value if isinstance(value, (bytes, bytearray)) else value.encode()).hex()[:80]
    value = _clean(value)
    if isinstance(value, int) and abs(value) > 2 ** 53:
        return str(value)
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if value is not None and not isinstance(value, (int, float, str)):
        value = str(value)
    return value[:500] + "…" if isinstance(value, str) and len(value) > 500 else value


class Database:
    def __init__(self, host, port, user, password, database):
        self.name = database
        self._slots = threading.BoundedSemaphore(8)
        self._pool = pooling.MySQLConnectionPool(
            pool_name="talentra_web", pool_size=8, host=host, port=port, user=user, password=password,
            database=database, charset="utf8mb4", collation="utf8mb4_0900_ai_ci", autocommit=True,
            connection_timeout=10)
        self._address = dict(host=host, port=port, user=user, password=password, database=database, charset="utf8mb4", collation="utf8mb4_0900_ai_ci", connection_timeout=10, use_pure=True)
        self._studio = threading.BoundedSemaphore(3)
        self._masters = None
        self._masters_at = 0.0
        self._lock = threading.Lock()

    def rows(self, sql, params=()):
        """Run one SELECT and return a list of dicts."""
        with self._slots:                       # wait for a free connection instead of failing
            conn = self._pool.get_connection()
            try:
                cur = conn.cursor(dictionary=True)
                cur.execute("SET SESSION TRANSACTION READ ONLY")
                cur.execute("SET time_zone='+00:00'")
                cur.execute(sql, tuple(params))
                out = [{k: _clean(v) for k, v in r.items()} for r in cur.fetchall()]
                cur.close()
                return out
            finally:
                conn.close()

    def row(self, sql, params=()):
        r = self.rows(sql, params)
        return r[0] if r else None

    def value(self, sql, params=()):
        r = self.row(sql, params)
        return next(iter(r.values())) if r else None

    @contextlib.contextmanager
    def _alone(self, seconds):
        """A connection of its own for the data studio. It can only read, and MySQL stops a statement after the given seconds."""
        if not self._studio.acquire(timeout=15):
            raise Bad("Other queries are still running. Please try again in a moment.")
        try:
            conn = mysql.connector.connect(**self._address)
            try:
                cur = conn.cursor()
                cur.execute("SET SESSION sql_mode='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES', time_zone='+00:00', information_schema_stats_expiry=0, group_concat_max_len=100000")
                cur.execute(f"SET SESSION max_execution_time={int(seconds * 1000)}")
                cur.execute("SET SESSION TRANSACTION READ ONLY")
                cur.execute("START TRANSACTION READ ONLY")
                yield conn, cur
            finally:
                conn.shutdown()                 # drops the connection at once, also when rows are left
        finally:
            self._studio.release()

    def read_only(self, sql, top, seconds=10):
        """Column names, at most `top` rows, and whether there were more."""
        with self._alone(seconds) as (conn, cur):
            cur.execute(f"SET SESSION sql_select_limit={int(top) + 1}")
            cur.execute(sql)
            rows = cur.fetchmany(top + 1) if cur.description else []
            heads = [d[0] for d in cur.description or []]
            return heads, [[_show(v) for v in r] for r in rows[:top]], len(rows) > top

    def measure(self, sql, args, runs, seconds):
        """Run a query several times. Returns the times in milliseconds and the plan."""
        with self._alone(10) as (conn, cur):
            cur.execute(sql, args[0])           # warm up, not counted
            cur.fetchall()
            ms, end = [], time.perf_counter() + seconds
            for i in range(runs):
                start = time.perf_counter()
                cur.execute(sql, args[i % len(args)])
                cur.fetchall()
                ms.append((time.perf_counter() - start) * 1000)
                if time.perf_counter() > end:
                    break
            cur.execute("EXPLAIN FORMAT=TRADITIONAL " + sql, args[0])
            heads = [d[0] for d in cur.description]
            return ms, [dict(zip(heads, r)) for r in cur.fetchall()]

    @contextlib.contextmanager
    def tx(self, actor=None, ip=None):
        """One transaction: everything inside is saved together, or nothing is.
        An error with `keep = True` still saves what was written, so that refused attempts stay in the logs."""
        with self._slots:
            conn = self._pool.get_connection()
            try:
                cur = conn.cursor(dictionary=True)
                cur.execute("SET SESSION TRANSACTION READ WRITE")
                cur.execute("SET time_zone='+00:00', @talentra_app=1")        # the website writes its own audit rows
                conn.start_transaction(isolation_level="READ COMMITTED")       # the pool's connections commit by themselves otherwise
                try:
                    yield Tx(cur, actor, ip, self.masters)
                    conn.commit()
                except BaseException as err:
                    if getattr(err, "keep", False):
                        conn.commit()
                    else:
                        conn.rollback()
                    raise
                finally:
                    cur.close()
            finally:
                conn.close()

    def random_id(self, table, where="1=1", params=(), column="id"):
        """A random row id without sorting the whole table."""
        lim = self.row(f"SELECT MIN(id) lo, MAX(id) hi FROM {table}")
        if not lim or lim["lo"] is None:
            return None
        start = random.randint(int(lim["lo"]), int(lim["hi"]))
        sql = f"SELECT {column} v FROM {table} WHERE id >= %s AND {where} ORDER BY id LIMIT 1"
        got = self.value(sql, (start, *params))
        return got if got is not None else self.value(sql, (0, *params))

    def masters(self):
        """Cities, job roles, skills and types. Read again after five minutes."""
        with self._lock:
            if self._masters and time.time() - self._masters_at < 300:
                return self._masters
        m = {
            "cities": self.rows("SELECT c.id, c.name, co.country_code cc FROM city c JOIN state s ON s.id=c.state_id "
                                "JOIN country co ON co.id=s.country_id WHERE c.is_active ORDER BY c.name"),
            "roles": self.rows("SELECT id, role_name name FROM job_role WHERE is_active ORDER BY role_name"),
            "skills": self.rows("SELECT id, skill_name name FROM skill WHERE is_active ORDER BY skill_name"),
            "employment": self.rows("SELECT id, code, display_name name FROM employment_type WHERE is_active"),
            "work": self.rows("SELECT id, code, display_name name FROM work_type WHERE is_active"),
        }
        with self._lock:
            if m["cities"] and m["roles"]:      # do not remember an empty, not yet loaded database
                self._masters, self._masters_at = m, time.time()
        return m


class Tx:
    """Statements inside one transaction."""

    def __init__(self, cur, actor, ip, masters):
        self.cur, self.actor, self.ip, self.masters = cur, actor, ip, masters

    def rows(self, sql, params=()):
        self.cur.execute(sql, tuple(params))
        return [{k: _clean(v) for k, v in r.items()} for r in self.cur.fetchall()]

    row = Database.row
    value = Database.value

    def run(self, sql, params=()):
        self.cur.execute(sql, tuple(params))
        return self.cur.rowcount

    def insert(self, table, **values):
        """Add one row, with who created it, and return its id."""
        values.setdefault("created_by", self.actor)
        values.setdefault("updated_by", self.actor)
        values = {k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in values.items()}
        self.cur.execute(f"INSERT INTO {table} ({','.join(values)}) VALUES ({marks(values)})", tuple(values.values()))
        return self.cur.lastrowid

    def update(self, table, row_id, **values):
        values["updated_by"] = self.actor
        self.cur.execute(f"UPDATE {table} SET {','.join(k + '=%s' for k in values)} WHERE id=%s", (*values.values(), row_id))

    def audit(self, action, entity, entity_id=None, outcome="success", **details):
        self.insert("audit_event", actor_user_id=self.actor, action_code=action, entity_name=entity, entity_id=entity_id,
                    ip_address=self.ip, outcome=outcome, event_time=now(), details=details or None)


def now():
    """The current time in UTC, the way the database stores it."""
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)


def marks(items):
    """'%s,%s,%s' for an IN (...) list."""
    return ",".join(["%s"] * len(items))


KNOWN = {}                                      # what the database has: tables, and tables with a full-text index


def known(db, table, kind="tables"):
    """UPGRADE_DATABASE.bat adds tables and full-text indexes. The site also works before it has run, without what they offer."""
    if table not in KNOWN.get(kind, ()):
        KNOWN["tables"] = {r["t"] for r in db.rows("SELECT table_name t FROM information_schema.tables WHERE table_schema=DATABASE()")}
        KNOWN["text"] = {r["t"] for r in db.rows("SELECT DISTINCT table_name t FROM information_schema.statistics WHERE table_schema=DATABASE() AND index_type='FULLTEXT'")}
    return table in KNOWN[kind]


# Words that a full-text index leaves out, besides words of one or two letters.
NOT_INDEXED = set("about an are as at be by com de en for from how in is it la of on or that the this to was what when where who will with und www".split())


def starts(db, table, column, text):
    """A condition and its values: some word in the column starts with the text. The full-text index finds the rows, LIKE keeps the exact ones.
    Short words, signs and other scripts are not in the index in a form we can rely on, so for them LIKE does all the work."""
    t = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    sql, args = f"({column} LIKE %s OR {column} LIKE %s)", [t + "%", "% " + t + "%"]
    words = [w for w in text.lower().split() if len(w) >= 3 and w not in NOT_INDEXED]
    if words and re.fullmatch(r"[A-Za-z0-9 ]+", text) and known(db, table, "text"):
        sql, args = f"(MATCH({column}) AGAINST(%s IN BOOLEAN MODE) AND {sql})", [" ".join(f"+{w}*" for w in words), *args]
    return sql, args


def explain_error(err):
    """A plain sentence for the errors people actually meet."""
    code = getattr(err, "errno", None)
    if code == 1644:                            # a rule of docket/talentra_docket_upgrade.sql refused the change
        return f"The database refused this: {err.msg}."
    return {
        1142: "The website's MySQL user may not do this. Run setup_website.bat again (error 1142).",
        1143: "The website's MySQL user may not do this. Run setup_website.bat again (error 1143).",
        1205: "The database is busy with this record. Please try again (error 1205).",
        1045: "MySQL refused the login: wrong user name or password (error 1045). If you have not run setup_website.bat yet, run it first.",
        1044: "This MySQL user has no access to that database (error 1044). Run setup_website.bat for it first.",
        1049: "That database does not exist on this MySQL server (error 1049).",
        1146: "A Talentra table is missing. Load the schema file first (error 1146).",
        2003: "MySQL is not running or not reachable. Start the MySQL80 service (error 2003).",
        2013: "The connection to MySQL was lost (error 2013).",
    }.get(code, f"MySQL error {code or ''}: {getattr(err, 'msg', err)}")


Error = mysql.connector.Error
