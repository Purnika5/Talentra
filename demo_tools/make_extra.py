"""What the demo cannot work out from SQLite: averages, table list, timings and the demo accounts. Run it after make_database.py.
Usage: python make_extra.py <docs/demo/data/admin.json> <averages cache file> <.demo.json> <target folder> <path of talentra_website>"""
import json, sys
from pathlib import Path
a, cache, demo, folder, site = sys.argv[1:]
out = Path(folder) / "extra.json"
sys.path.insert(0, site)
import engine
db, left = engine.Lite(Path(folder) / "demo.sqlite", "demo"), json.loads((Path(folder) / "views.json").read_text())
for _ in range(4):                       # a view may use another view
    again = []
    for v, sql in left:
        try:
            db.con.execute(f"CREATE VIEW {v} AS " + engine.translate(sql)); db.con.execute(f"SELECT * FROM {v} LIMIT 1")
        except Exception as err:
            db.con.execute(f"DROP VIEW IF EXISTS {v}"); again.append((v, sql)); print("later:", v, err)
    left = again
get = json.load(open(a, encoding="utf-8"))["get"]
views = [get[k] for k in get if k.startswith("table-view")]
tables = [{k: v[k] for k in ("name", "module", "rows", "exact", "bytes", "private", "columns")} for v in views]
perf = {k: get[k] for k in get if k.startswith("performance")}
json.dump({"averages": json.load(open(cache, encoding="utf-8"))["data"], "performance": perf, "accounts": json.load(open(demo, encoding="utf-8"))["talentra_smoke"],
           "structure": {"modules": get["schema-map"]["modules"], "links": get["schema-map"]["links"], "tables": sorted(tables, key=lambda t: t["name"])}}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
