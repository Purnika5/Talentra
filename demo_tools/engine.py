"""Runs the real Talentra website code inside the visitor's browser.

The files of talentra_website are used unchanged. Only the database is different: MySQL is replaced by SQLite, and sqlglot
rewrites each MySQL statement. The rules that live in MySQL triggers are not here; the checks in the Python code are."""
import contextlib, datetime as dt, hashlib, ipaddress, json, math, re, sqlite3, statistics, sys, time, traceback, types
from pathlib import Path

# ---- the MySQL driver does not exist in a browser
class Error(Exception):
    def __init__(self, msg="", errno=None):
        super().__init__(msg)
        self.msg, self.errno = msg, errno
mysql, connector, pooling = types.ModuleType("mysql"), types.ModuleType("mysql.connector"), types.ModuleType("mysql.connector.pooling")
mysql.connector, connector.Error, connector.pooling, mysql.__path__, connector.__path__ = connector, Error, pooling, [], []
sys.modules.update({"mysql": mysql, "mysql.connector": connector, "mysql.connector.pooling": pooling})
if not hasattr(hashlib, "scrypt"):                       # good enough for a demo that never leaves the visitor's computer
    hashlib.scrypt = lambda password, *, salt, n=0, r=0, p=0, dklen=32, **_: hashlib.sha256(salt + password).digest()[:dklen]

import sqlglot
from sqlglot import exp
from talentra_web import db as base
import server
from talentra_web import auth, studio, vault

# ---- MySQL functions that SQLite does not have
def when(v):
    if v is None: return None
    v = str(v).replace("T", " ")
    try: return dt.datetime.fromisoformat(v)
    except ValueError: return None
def back(d, like=None):
    return None if d is None else d.date().isoformat() if like is not None and len(str(like)) == 10 and not (d.hour or d.minute or d.second) else d.isoformat(sep=" ", timespec="seconds")
def months(d, n):
    m = d.year * 12 + d.month - 1 + n
    y, m = divmod(m, 12)
    last = (dt.date(y + (m == 11), (m + 1) % 12 + 1, 1) - dt.timedelta(days=1)).day
    return d.replace(year=y, month=m + 1, day=min(d.day, last))
def shift(v, n, unit):
    d, unit = when(v), str(unit).upper().rstrip("S")
    if d is None or n is None: return None
    n = float(n)
    if unit in ("MONTH", "QUARTER", "YEAR"): return back(months(d, int(n) * {"MONTH": 1, "QUARTER": 3, "YEAR": 12}[unit]), v)
    return back(d + dt.timedelta(seconds=n * {"SECOND": 1, "MINUTE": 60, "HOUR": 3600, "DAY": 86400, "WEEK": 604800}[unit]), v)
def gap(unit, a, b):
    a, b, unit = when(a), when(b), str(unit).upper()
    if a is None or b is None: return None
    if unit in ("MONTH", "QUARTER", "YEAR"):
        sign, lo, hi = (1, a, b) if b >= a else (-1, b, a)
        n = (hi.year - lo.year) * 12 + hi.month - lo.month - ((hi.day, hi.time()) < (lo.day, lo.time()))
        return sign * (n // {"MONTH": 1, "QUARTER": 3, "YEAR": 12}[unit])
    return int((b - a).total_seconds() / {"SECOND": 1, "MINUTE": 60, "HOUR": 3600, "DAY": 86400, "WEEK": 604800}[unit])
def part(fn):
    return lambda v: None if when(v) is None else fn(when(v))
def nice(v, f):
    d = when(v)
    if d is None: return None
    m = {"Y": "%Y", "y": "%y", "m": "%m", "d": "%d", "H": "%H", "i": "%M", "s": "%S", "S": "%S", "M": "%B", "b": "%b", "W": "%A", "a": "%a", "p": "%p", "h": "%I", "I": "%I", "j": "%j", "T": "%H:%M:%S", "r": "%I:%M:%S %p", "u": "%V", "v": "%V", "x": "%G"}
    own = {"c": lambda: str(d.month), "e": lambda: str(d.day), "k": lambda: str(d.hour), "l": lambda: str(d.hour % 12 or 12), "f": lambda: f"{d.microsecond:06d}", "w": lambda: str(d.isoweekday() % 7), "%": lambda: "%",
           "D": lambda: f"{d.day}{'th' if 10 < d.day < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(d.day % 10, 'th')}"}
    return re.sub(r"%(.)", lambda h: own[h[1]]() if h[1] in own else d.strftime(m[h[1]]) if h[1] in m else h[1], f)
def like(pattern, value):
    if pattern is None or value is None: return None
    r = LIKES.get(pattern)
    if r is None:
        out, i, p = [], 0, str(pattern)
        while i < len(p):
            c = p[i]
            if c == "\\" and i + 1 < len(p): i += 1; out.append(re.escape(p[i]))
            else: out.append(".*" if c == "%" else "." if c == "_" else re.escape(c))
            i += 1
        r = LIKES[pattern] = re.compile("".join(out), re.I | re.S)
    return int(bool(r.fullmatch(str(value))))
LIKES = {}
nulls = lambda fn: lambda *a: None if any(x is None for x in a) else fn(*a)
text = lambda v: "" if v is None else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)
def piece(s, d, n):
    p = str(s).split(d)
    return d.join(p[:n] if n >= 0 else p[n:])
def dig(j, path):
    try:
        v = json.loads(j)
        for k in re.findall(r"\.\"?([^.\[\"]+)\"?|\[(\d+)\]", path): v = v[k[0]] if k[0] else v[int(k[1])]
        return json.dumps(v, ensure_ascii=False)
    except (TypeError, ValueError, KeyError, IndexError): return None
def bare(v):
    if isinstance(v, str) and v[:1] == '"':
        with contextlib.suppress(ValueError): return json.loads(v)
    return v
def rounded(v, n):
    try: v = float(v)
    except ValueError: v = float((re.match(r"\s*-?\d+(\.\d+)?", str(v)) or [0])[0])
    return math.copysign(math.floor(abs(v) * 10 ** n + .5 + 1e-9) / 10 ** n, v)
FUNCS = {
    ("LIKE", 2): like, ("REGEXP", 2): nulls(lambda p, v: int(bool(re.search(p, str(v), re.I)))), ("TSDIFF", 3): gap, ("DSHIFT", 3): shift, ("DATE_FORMAT", 2): nice, ("TIME_TEXT", 2): lambda v, f: None if when(v) is None else when(v).strftime(f),
    ("UTC_TIMESTAMP", 0): lambda: back(base.now()), ("UTC_DATE", 0): lambda: base.now().date().isoformat(), ("DATABASE", 0): lambda: "talentra_smoke (demo)", ("VERSION", 0): lambda: "SQLite " + sqlite3.sqlite_version + " (online demo)",
    ("NOW", 0): lambda: back(base.now()), ("SYSDATE", 0): lambda: back(base.now()), ("CURTIME", 0): lambda: base.now().time().isoformat(), ("USER", 0): lambda: "visitor", ("RAND", 0): lambda: __import__("random").random(), ("LEFT_OF", 2): nulls(lambda s, n: text(s)[:max(n, 0)]), ("RIGHT_OF", 2): nulls(lambda s, n: text(s)[-n:] if n > 0 else ""),
    ("LPAD", 3): nulls(lambda s, n, p: (p * n + text(s))[-n:] if len(text(s)) < n else text(s)[:n]), ("RPAD", 3): nulls(lambda s, n, p: (text(s) + p * n)[:n]), ("REVERSE", 1): nulls(lambda s: text(s)[::-1]), ("REPEAT", 2): nulls(lambda s, n: text(s) * n),
    ("SPACE", 1): nulls(lambda n: " " * n), ("CHAR_LENGTH", 1): nulls(lambda s: len(text(s))), ("LOCATE", 2): nulls(lambda a, b: text(b).lower().find(text(a).lower()) + 1), ("SUBSTRING_INDEX", 3): nulls(piece),
    ("CONCAT", -1): nulls(lambda *a: "".join(map(text, a))), ("CONCAT_WS", -1): lambda s, *a: None if s is None else s.join(text(x) for x in a if x is not None),
    ("GREATEST", -1): nulls(max), ("LEAST", -1): nulls(min), ("FIELD", -1): lambda v, *a: next((i for i, x in enumerate(a, 1) if v is not None and x is not None and text(x).lower() == text(v).lower()), 0),
    ("INET6_NTOA", 1): nulls(lambda b: str(ipaddress.ip_address(bytes(b)))), ("MD5", 1): nulls(lambda s: hashlib.md5(text(s).encode()).hexdigest()), ("SHA2", 2): nulls(lambda s, n: hashlib.new(f"sha{n or 256}", text(s).encode()).hexdigest()),
    ("JSON_EXTRACT", 2): nulls(dig), ("JSON_UNQUOTE", 1): bare, ("ISNULL", 1): lambda v: int(v is None), ("FORMAT_NUMBER", 2): nulls(lambda v, n: f"{float(v):,.{n}f}"), ("TRUNCATE_TO", 2): nulls(lambda v, n: math.trunc(v * 10 ** n) / 10 ** n),
    ("YEAR", 1): part(lambda d: d.year), ("MONTH", 1): part(lambda d: d.month), ("QUARTER", 1): part(lambda d: (d.month + 2) // 3), ("DAY", 1): part(lambda d: d.day), ("DAYOFMONTH", 1): part(lambda d: d.day), ("HOUR", 1): part(lambda d: d.hour), ("MINUTE", 1): part(lambda d: d.minute), ("SECOND", 1): part(lambda d: d.second),
    ("DAYOFWEEK", 1): part(lambda d: d.isoweekday() % 7 + 1), ("WEEKDAY", 1): part(lambda d: d.weekday()), ("DAYOFYEAR", 1): part(lambda d: d.timetuple().tm_yday), ("DAYNAME", 1): part(lambda d: d.strftime("%A")), ("MONTHNAME", 1): part(lambda d: d.strftime("%B")),
    ("DATEDIFF", 2): lambda a, b: None if when(a) is None or when(b) is None else (when(a).date() - when(b).date()).days, ("LAST_DAY", 1): part(lambda d: (months(d.replace(day=1), 1) - dt.timedelta(days=1)).date().isoformat()), ("TO_DAYS", 1): part(lambda d: d.toordinal() + 365), ("UNIX_TIMESTAMP", 1): part(lambda d: int(d.replace(tzinfo=dt.timezone.utc).timestamp())),
    ("CEILING_OF", 1): nulls(lambda v: math.ceil(v)), ("FLOOR_OF", 1): nulls(lambda v: math.floor(v)), ("POWER", 2): nulls(lambda a, b: float(a) ** b), ("SQRT", 1): nulls(lambda v: math.sqrt(v) if v >= 0 else None), ("SIGN", 1): nulls(lambda v: (v > 0) - (v < 0)), ("ROUND_TO", 2): nulls(lambda v, n: rounded(v, n)),
}
class Spread:
    def __init__(self): self.v = []
    def step(self, v):
        if v is not None: self.v.append(float(v))
class Pop(Spread):
    def finalize(self): return statistics.pstdev(self.v) if self.v else None
class Samp(Spread):
    def finalize(self): return statistics.stdev(self.v) if len(self.v) > 1 else None

# ---- MySQL to SQLite
def fix(n):
    call = lambda f, *a: exp.Anonymous(this=f, expressions=list(a))
    unit = lambda x: exp.Literal.string(x.args["unit"].name if x.args.get("unit") else "DAY")
    kind = type(n).__name__
    if kind in ("TimestampDiff", "DatetimeDiff"): return call("TSDIFF", unit(n), n.expression, n.this)
    if kind == "DateDiff": return call("DATEDIFF", n.this, n.expression)
    if kind in ("DateAdd", "DateSub", "TimestampAdd", "TimestampSub", "DatetimeAdd", "DatetimeSub"):
        by, u = n.expression, unit(n)
        if isinstance(by, exp.Interval): u, by = unit(by), by.this
        by = exp.Paren(this=by) if not isinstance(by, exp.Literal) else exp.Literal.number(by.name)
        return call("DSHIFT", n.this, exp.Neg(this=by) if kind.endswith("Sub") else by, u)
    if kind in ("Add", "Sub") and isinstance(n.expression, exp.Interval):
        i = n.expression
        by = exp.Literal.number(i.this.name) if isinstance(i.this, exp.Literal) else exp.Paren(this=i.this)
        return call("DSHIFT", n.this, exp.Neg(this=by) if kind == "Sub" else by, unit(i))
    if kind in ("CurrentTimestamp", "UtcTimestamp"): return call("UTC_TIMESTAMP")
    if kind in ("CurrentDate", "UtcDate"): return call("UTC_DATE")
    if kind == "TimeToStr": return call("TIME_TEXT", n.this, n.args["format"])
    if kind == "Trunc": return call("TRUNCATE_TO", n.this, n.args.get("decimals") or exp.Literal.number(0))
    if kind == "Extract": return call(n.this.name.upper(), n.expression)
    if kind == "Ceil": return call("CEILING_OF", n.this)
    if kind == "Floor": return call("FLOOR_OF", n.this)
    if kind == "Round": return call("ROUND_TO", n.this, n.args.get("decimals") or exp.Literal.number(0))
    if kind in ("Concat", "ConcatWs"): return call("CONCAT_WS" if kind == "ConcatWs" else "CONCAT", *n.expressions)
    if kind in ("Greatest", "Least"): return call(kind.upper(), n.this, *n.expressions)
    if kind in ("Left", "Right"): return call(kind.upper() + "_OF", n.this, n.expression)
    if kind in ("JSONExtract", "JSONExtractScalar"):
        path = n.expression
        return call("JSON_EXTRACT", n.this, exp.Literal.string(path.sql(dialect="mysql").strip("'") if path else "$"))
    if kind == "Year": return call("YEAR", n.this)
    if kind == "Month": return call("MONTH", n.this)
    if kind in ("Day", "DayOfMonth"): return call("DAY", n.this)
    if kind in ("DayOfWeek", "DayOfYear", "Quarter", "Hour", "Minute", "Second", "LastDay"): return call({"LastDay": "LAST_DAY"}.get(kind, kind.upper()), n.this)
    if kind == "Cast":
        to = n.to.sql().upper()
        if to == "JSON": return n.this
        if to == "DATE": return call("DATE", n.this)
        if to in ("DATETIME", "TIMESTAMP", "TIMESTAMPTZ"): return call("DATETIME", n.this)
        if to in ("BIGINT", "UBIGINT", "INT", "UINT"): return exp.Cast(this=call("ROUND_TO", n.this, exp.Literal.number(0)), to=exp.DataType.build("INTEGER")) if not getattr(n, "seen", False) else n
    if kind == "Lock": return None
    if kind == "RegexpLike": return call("REGEXP", n.expression, n.this)
    if kind == "Rand": return call("RAND")
    if kind in ("StddevPop", "Stddev", "StddevSamp"): return call("STDDEV_SAMP" if kind == "StddevSamp" else "STDDEV_POP", n.this)
    if kind == "IntDiv": return exp.Cast(this=exp.Paren(this=exp.Div(this=n.this, expression=n.expression)), to=exp.DataType.build("INTEGER"))
    if kind == "Length": return call("CHAR_LENGTH", n.this)
    if kind == "TsOrDsToDate" or kind == "Date": return exp.func("DATE", n.this)
    return n

SEEN = {      # the one statement that SQLite cannot express in the same shape
    "UPDATE licence_seat s JOIN subscription_licence l ON l.id=s.subscription_licence_id SET s.released_at=%s WHERE l.organisation_id=%s AND s.user_account_id=%s AND s.released_at IS NULL":
    "UPDATE licence_seat SET released_at=? WHERE subscription_licence_id IN (SELECT id FROM subscription_licence WHERE organisation_id=?) AND user_account_id=? AND released_at IS NULL"}
def translate(sql):
    if sql not in SEEN:
        marked = re.sub(r"\bSTRAIGHT_JOIN\b", "JOIN", sql.replace("%s", "?").replace("%%", "%"))
        formats = iter(re.findall(r"DATE_FORMAT\s*\((?:[^()']|\([^()]*\))*,\s*'([^']*)'", marked, re.I))
        marked = re.sub(r"\b(LEFT|RIGHT)\s*\(", r"\1_OF(", marked, flags=re.I)
        marked = re.sub(r"\bDATE_FORMAT\s*\(", "NICE_DATE(", marked, flags=re.I)
        try:
            tree = sqlglot.parse_one(marked, read="mysql")
        except sqlglot.errors.SqlglotError as err:
            e = (getattr(err, "errors", None) or [{}])[0]
            raise Error(f"There is a mistake in the query near '{e.get('highlight') or marked[:30]}'", 1064) from None
        for lock in list(tree.find_all(exp.Lock)):
            lock.pop()
        for node in reversed(list(tree.walk(bfs=True))):       # from the inside out, because functions stand inside functions
            new = fix(node)
            if new is not node:
                if node is tree: tree = new
                else: node.replace(new)
        SEEN[sql] = tree.sql(dialect="sqlite", comments=False).replace("NICE_DATE(", "DATE_FORMAT(")
    return SEEN[sql]

def value(v):
    if isinstance(v, dt.datetime): return v.isoformat(sep=" ")
    if isinstance(v, dt.date): return v.isoformat()
    if type(v).__name__ == "Decimal": return float(v)
    return v

class Cursor:
    def __init__(self, con): self.con, self.c = con, None
    def execute(self, sql, params=()):
        try:
            self.c = self.con.execute(translate(sql), [value(p) for p in params])
        except sqlite3.IntegrityError as err:
            raise Error(str(err), 1062 if "UNIQUE" in str(err) else 1048) from None
        except sqlite3.OperationalError as err:
            m = str(err)
            raise Error("Query execution was interrupted" if "interrupt" in m else m[0].upper() + m[1:], 3024 if "interrupt" in m else 1146 if "no such table" in m else 1064) from None
        except (sqlite3.Error, ValueError, TypeError, KeyError) as err:
            raise Error(str(err), 1064) from None
    def executemany(self, sql, rows):
        for r in rows: self.execute(sql, r)
    def fetchall(self):
        heads = [d[0] for d in self.c.description or []]
        return [dict(zip(heads, r)) for r in self.c.fetchall()]
    rowcount = property(lambda s: s.c.rowcount)
    lastrowid = property(lambda s: s.c.lastrowid)
    def close(self): pass

class Lite(base.Database):
    def __init__(self, path, name):
        import threading
        self.name, self._masters, self._masters_at, self._lock = name, None, 0.0, threading.Lock()
        self.con = sqlite3.connect(path, isolation_level=None)
        for (f, n), fn in FUNCS.items(): self.con.create_function(f, n, fn)
        for f, c in (("STDDEV_POP", Pop), ("STDDEV_SAMP", Samp)): self.con.create_aggregate(f, 1, c)
        self.con.execute("PRAGMA journal_mode=MEMORY"); self.con.execute("PRAGMA synchronous=OFF")
    def rows(self, sql, params=()):
        if "information_schema" in sql:                      # db.known() asks which tables and full-text indexes there are; here are no full-text indexes
            return [{"t": n} for n in KNOWN["tables"]] if "information_schema.tables" in sql else []
        cur = Cursor(self.con); cur.execute(sql, tuple(params))
        return [{k: base._clean(v) for k, v in r.items()} for r in cur.fetchall()]
    def read_only(self, sql, top, seconds=10):
        first = sql.strip().split(None, 2)
        if first[0].lower() in ("describe", "desc") and len(first) == 2 or first[0].lower() == "show" and re.match(r"show\s+columns\s+from\s+\S+$", sql.strip(), re.I):
            t = next((t for t in KNOWN["tables"].values() if t["name"] == sql.split()[-1].strip("`").lower()), None)
            if not t: raise Error(f"Table '{sql.split()[-1]}' doesn't exist", 1146)
            return ["Field", "Type", "Null", "Key"], [[c["name"], c["type"], "YES" if c["null"] else "NO", c["key"]] for c in t["columns"]], False
        if first[0].lower() == "show":
            if re.match(r"show\s+tables$", sql.strip(), re.I): return ["Tables_in_talentra_smoke"], [[n] for n in sorted(KNOWN["tables"])], False
            raise Error("The online demo knows SHOW TABLES and SHOW COLUMNS FROM a table", 1064)
        if first[0].lower() in ("explain", "desc", "describe"):
            sql, plan = re.sub(r"^\s*\w+(\s+analyze|\s+format\s*=\s*\w+)?", "", sql, flags=re.I), "EXPLAIN QUERY PLAN "
        else: plan = ""
        end = time.time() + seconds
        self.con.set_progress_handler(lambda: time.time() > end, 20000)
        self.con.execute("PRAGMA query_only=1")
        try:
            try:
                cur = self.con.execute(plan + translate(sql))
                rows = cur.fetchmany(top + 1)
            except sqlite3.OperationalError as err:
                m = str(err)
                raise Error(m[0].upper() + m[1:], 3024 if "interrupt" in m else 1146 if "no such table" in m else 1064) from None
            except sqlite3.Error as err: raise Error(str(err), 1064) from None
            heads = [d[0] for d in cur.description or []]
            return heads, [[base._show(v) for v in r] for r in rows[:top]], len(rows) > top
        finally:
            self.con.execute("PRAGMA query_only=0"); self.con.set_progress_handler(None, 0)
    depth = 0
    @contextlib.contextmanager
    def tx(self, actor=None, ip=None):
        self.con.execute("BEGIN")
        try:
            yield base.Tx(Cursor(self.con), actor, ip, self.masters)
            self.con.execute("COMMIT")
        except BaseException as err:
            self.con.execute("COMMIT" if getattr(err, "keep", False) else "ROLLBACK")
            raise

class Saved:
    """The averages were worked out before; the KPIs are worked out again after changes."""
    def __init__(self, db, data): self.db, self.data, self.running = db, data, False
    def refresh(self, force=False): pass
    def state(self): return {"running": False, "ready": list(self.data), "total": 7, "errors": {}}

KNOWN = {"tables": {}}
real_check = auth.check_password
auth.check_password = lambda password, stored: stored == "none" or real_check(password, stored)      # the sample accounts open with any password here
auth.SITE_KEY = b"online demo"
vault.ready = lambda: True
vault.lock = lambda v, candidate, kind: vault.MARK + v.encode()                                       # made-up contacts, readable in the demo
vault.unlock = lambda stored, candidate, kind: bytes(stored or b"")[3:].decode("utf-8", "replace") if bytes(stored or b"").startswith(vault.MARK) else None

class Demo:
    def __init__(self, folder):
        f = Path(folder)
        self.db = Lite(f / "demo.sqlite", "talentra_smoke (demo)")
        self.extra = json.loads((f / "extra.json").read_text("utf-8"))
        s = self.extra["structure"]
        KNOWN["tables"] = {t["name"]: t for t in s["tables"]}
        base.KNOWN.update(tables=set(KNOWN["tables"]), text=set())
        studio.structure = lambda db: {**s, "tables": [{**t, "rows": db.value(f"SELECT COUNT(*) FROM {t['name']}")} for t in s["tables"]]}
        self.site = server.Site(self.db, Saved(self.db, self.extra["averages"]))
        self.site.OPEN = {**self.site.OPEN, "demo": lambda site, me, q: {"rows": self.extra["accounts"]}}
        self.token = self.device = None
        self.clock = None
        real = base.now
        clock = lambda: self.clock or real()
        for m in list(sys.modules.values()):
            if getattr(m, "__name__", "").startswith("talentra_web") and getattr(m, "now", None) is real: m.now = clock
    def enter(self, email):
        """Open a sample account without a password."""
        with self.db.tx(None, b"\x7f\0\0\1") as tx:
            uid = tx.value("SELECT id FROM user_account WHERE email=%s", (email,))
            tx.actor = uid
            s = auth.open_session(tx, uid, None, self.agent, True, email)
        self.token, self.device = s["token"], s["device"]
    agent = ""
    def call(self, method, name, q, clock=None):
        self.clock = dt.datetime.fromisoformat(clock) if clock else None
        ip = b"\x7f\0\0\1"
        try:
            if name == "__as":
                self.token = None
                if q.get("email"): self.enter(q["email"])
                return 200, {"ok": True}
            if method == "GET":
                if name in ("performance", "performance-run"):
                    me = auth.person(self.db, self.token); self.site.allow(me, name, ip)
                    return 200, self.extra["performance"][name + (f"?id={q['id']}" if q.get("id") not in (None, "") else "")]
                if name == "kpis" and self.site.averages.data.get("kpis", {}).get("old"): self.site.averages.data["kpis"] = studio.work_out(self.db)
                return 200, self.site.read(name, q, self.token, ip)
            out, s = self.site.write(name, dict(q), self.token, self.device, self.agent, ip)
            if s: self.token, self.device = s["token"] or None, s["device"] or self.device
            if name != "sql-run": self.site.averages.data["kpis"]["old"] = True
            return 200, out
        except server.SiteError as err: return err.status, {"error": str(err).replace("MySQL says", "The database says"), "code": err.code, "field": err.field}
        except server.profiles.NotFound as err: return 404, {"error": str(err)}
        except Error as err:
            if err.errno == 1062: return 409, {"error": "This was saved already. Reload the page."}
            print("database:", err.errno, err.msg); return 503, {"error": "This did not work in the online demo."}
        except Exception:
            traceback.print_exc(); return 500, {"error": "Something went wrong in the online demo."}
        finally: self.clock = None
    def answer(self, text):
        a = json.loads(text)
        code, body = self.call(a["method"], a["name"], a.get("q") or {}, a.get("clock"))
        return json.dumps([code, body], ensure_ascii=False)
