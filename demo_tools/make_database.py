"""Copies the small sample database from MySQL into one SQLite file for the online demo.

Usage: set TALENTRA_ADMIN_PASSWORD, then: python make_database.py talentra_smoke <target.sqlite> [<path of talentra_website>]
Contact details are made up. They are stored readable here, because the demo has no secret key."""
import datetime as dt, decimal, os, sqlite3, sys
from pathlib import Path
import mysql.connector

name, target = sys.argv[1], Path(sys.argv[2])
site = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parents[2] / "talentra_website"
sys.path.insert(0, str(site))
from talentra_web import vault  # noqa: E402

con = mysql.connector.connect(host="127.0.0.1", user=os.environ.get("TALENTRA_ADMIN", "root"), password=os.environ["TALENTRA_ADMIN_PASSWORD"], database=name)
cur = con.cursor()
cur.execute("SET time_zone='+00:00'")
def ask(sql, *a):
    cur.execute(sql, a)
    return cur.fetchall()
text = lambda v: v.decode() if isinstance(v, (bytes, bytearray)) else v
target.unlink(missing_ok=True)
db = sqlite3.connect(target)
db.execute("PRAGMA page_size=4096")
KIND = {"bigint": "INTEGER", "int": "INTEGER", "smallint": "INTEGER", "tinyint": "INTEGER", "decimal": "REAL", "varbinary": "BLOB"}

def put(v):
    if isinstance(v, decimal.Decimal): return float(v)
    if isinstance(v, dt.datetime): return v.isoformat(sep=" ")
    if isinstance(v, dt.date): return v.isoformat()
    if isinstance(v, dt.timedelta): return str(v)
    if isinstance(v, bytearray): return bytes(v)
    return v

tables = [text(r[0]) for r in ask("SELECT table_name FROM information_schema.tables WHERE table_schema=%s AND table_type='BASE TABLE' ORDER BY 1", name)]
for t in tables:
    cols = [[text(x) for x in r] for r in ask("SELECT column_name, data_type, is_nullable, column_default, extra FROM information_schema.columns WHERE table_schema=%s AND table_name=%s ORDER BY ordinal_position", name, t)]
    keys = {}
    for k, u, c in ask("SELECT index_name, non_unique, column_name FROM information_schema.statistics WHERE table_schema=%s AND table_name=%s AND column_name IS NOT NULL ORDER BY index_name, seq_in_index", name, t):
        keys.setdefault((text(k), u), []).append(text(c))
    main, body = keys.pop(("PRIMARY", 0), []), []
    for c, kind, null, default, extra in cols:
        line = f'"{c}" {KIND.get(kind, "TEXT COLLATE NOCASE")}'
        if [c] == main and "auto_increment" in extra:
            line += " PRIMARY KEY AUTOINCREMENT"
        elif null == "NO":
            line += " NOT NULL"
        if default is not None:
            line += " DEFAULT CURRENT_TIMESTAMP" if default.upper().startswith("CURRENT_TIMESTAMP") else f" DEFAULT {default}" if kind in KIND else " DEFAULT '" + default.replace("'", "''") + "'"
        body.append(line)
    if not any("PRIMARY KEY" in b for b in body) and main:
        body.append("PRIMARY KEY (" + ",".join(main) + ")")
    db.execute(f'CREATE TABLE "{t}" ({", ".join(body)})')
    for (k, u), cs in keys.items():
        db.execute(f'CREATE {"" if u else "UNIQUE "}INDEX "{t}__{k}" ON "{t}" ({",".join(cs)})')
    names = [c[0] for c in cols]
    rows = [[put(v) for v in r] for r in ask(f"SELECT * FROM `{t}`")]
    if t == "candidate_contact":
        i, j, k = names.index("contact_value_encrypted"), names.index("candidate_profile_id"), names.index("contact_type")
        for r in rows:
            v = vault.unlock(r[i], r[j], r[k])
            r[i] = b"v1:" + v.encode() if v else r[i]
    if t == "credential":
        i = names.index("password_hash")
        for r in rows:
            r[i] = "none"
    db.executemany(f'INSERT INTO "{t}" VALUES ({",".join("?" * len(cols))})', rows)
views = [(text(a), text(b)) for a, b in ask("SELECT table_name, view_definition FROM information_schema.views WHERE table_schema=%s", name)]
import json  # noqa: E402
target.with_name("views.json").write_text(json.dumps([[v, q.replace(f"`{name}`.", "")] for v, q in views]))
db.commit(); db.execute("ANALYZE"); db.commit(); db.execute("VACUUM"); db.close()
print(len(tables), "tables,", target.stat().st_size, "bytes")
