"""Puts the browser version of the website together. Usage: python build_engine.py <talentra_website> <docs/demo> <pyodide folder from npm> <sqlglot wheel> <folder with demo.sqlite and extra.json>
Run it again after every change of the website's Python or JavaScript files."""
import gzip, re, shutil, sys, zipfile
from pathlib import Path
site, demo, pyodide, wheel, data = map(Path, sys.argv[1:])
here, out = Path(__file__).resolve().parent, demo / "engine"
out.mkdir(exist_ok=True)
for f in ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"): shutil.copy(pyodide / f, out / f)
shutil.copy(here / "worker.js", out); shutil.copy(here / "demo.js", demo); shutil.copy(data / "extra.json", out)
(out / "database.bin").write_bytes(gzip.compress((data / "demo.sqlite").read_bytes(), 9, mtime=0))
with zipfile.ZipFile(out / "site.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(here / "engine.py", "engine.py"); z.write(site / "server.py", "server.py")
    for f in sorted((site / "talentra_web").glob("*.py")): z.write(f, f"talentra_web/{f.name}")
    with zipfile.ZipFile(wheel) as w:
        for n in w.namelist():
            if n.startswith("sqlglot/") and n.endswith(".py") or n.endswith(("LICENSE", "METADATA")): z.writestr(n, w.read(n))
for f in ("theme.js", "app.js", "ui.js", "insight.js", "studio.js", "pages.js"):
    t = (site / "static" / f).read_text("utf-8")
    for a, b in (("Click one, then type the demo password from the setup window.", "Click one, then log in. Any password works in this demo."), ("f.elements.password.focus();", 'f.elements.password.value = "demo"; f.elements.password.focus();'),
                 ("timed on this computer with", "timed on MySQL 8 with")): t = t.replace(a, b)
    (demo / f).write_text(t, "utf-8", newline="\n")
css = (site / "static/style.css").read_text("utf-8") + """
/* Bar of the demo */
.demobar{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;justify-content:center;background:#dff57a;color:#00382f;padding:7px 16px;font-size:15px;font-weight:600}
.demobar select,.demobar button{border:1.5px solid #00382f;border-radius:8px;background:#fff;color:#00382f;color-scheme:light;min-height:34px;padding:0 10px;font:inherit}
.demobar button{cursor:pointer;background:none}
.demobar .state{font-weight:400}
.demobar .state[hidden]{display:none}
"""
(demo / "style.css").write_text(css, "utf-8", newline="\n")
(out / "NOTICE.txt").write_text("Pyodide (Python for the browser): Mozilla Public License 2.0, https://github.com/pyodide/pyodide\nsqlglot (inside site.zip): MIT License, https://github.com/tobymao/sqlglot\n", "utf-8")
print({f.name: f.stat().st_size for f in out.iterdir()})
