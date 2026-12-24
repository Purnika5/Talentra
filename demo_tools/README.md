# How the online demo works

The [online demo](https://purnika5.github.io/Talentra/demo/) has no server. The visitor's browser runs the Python code of `talentra_website` (with Pyodide) on a copy of the small sample database.

| File | What it does |
|---|---|
| `engine.py` | Starts the website code. Replaces MySQL by SQLite and rewrites each MySQL statement |
| `worker.js` | Loads Python, the code and the data in the background |
| `demo.js` | Sends the requests of the pages to the worker, keeps the changes of this tab, draws the bar on top |
| `make_database.py`, `make_extra.py` | Copy the sample database, the averages, the list of tables and the query timings |
| `build_engine.py` | Puts everything into `docs/demo` |

The first pages come from saved answers in `docs/demo/data`, so nobody waits for the 10 MB download of the database.

**What is different from the full website**

- Changes stay in one browser tab. "Start again" removes them. Other visitors never see them.
- The rules in MySQL triggers are not there. The checks in the Python code are.
- The performance page shows timings that were measured on MySQL 8.
- The sample accounts open with any password. The made-up contact details are not encrypted there, because the key is not published.

**After a change of the website**, build it again. It needs `pip install sqlglot`, `npm install pyodide` and the wheel from `pip download sqlglot --no-deps`:

```
python demo_tools/build_engine.py talentra_website docs/demo node_modules/pyodide <sqlglot wheel> <folder with demo.sqlite and extra.json>
```
