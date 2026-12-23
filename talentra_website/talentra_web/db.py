"""Database access. Every connection is read-only and every query takes its values as parameters."""
from __future__ import annotations

import datetime as dt
import decimal
import random
import threading
import time

import mysql.connector
from mysql.connector import pooling


def _clean(value):
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (dt.datetime, dt.date)):
        return value.isoformat(sep=" ") if isinstance(value, dt.datetime) else value.isoformat()
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("utf-8", "replace")
    return value


class Database:
    def __init__(self, host, port, user, password, database):
        self.name = database
        self._slots = threading.BoundedSemaphore(8)
        self._pool = pooling.MySQLConnectionPool(
            pool_name="talentra_web", pool_size=8, host=host, port=port, user=user, password=password,
            database=database, charset="utf8mb4", collation="utf8mb4_0900_ai_ci", autocommit=True,
            connection_timeout=10)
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


def marks(items):
    """'%s,%s,%s' for an IN (...) list."""
    return ",".join(["%s"] * len(items))


def explain_error(err):
    """A plain sentence for the errors people actually meet."""
    code = getattr(err, "errno", None)
    return {
        1045: "MySQL refused the login: wrong user name or password (error 1045).",
        1044: "This MySQL user has no access to that database (error 1044).",
        1049: "That database does not exist on this MySQL server (error 1049).",
        1146: "A Talentra table is missing. Load the schema file first (error 1146).",
        2003: "MySQL is not running or not reachable. Start the MySQL80 service (error 2003).",
        2013: "The connection to MySQL was lost (error 2013).",
    }.get(code, f"MySQL error {code or ''}: {getattr(err, 'msg', err)}")


Error = mysql.connector.Error
