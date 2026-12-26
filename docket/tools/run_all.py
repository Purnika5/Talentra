"""Upgrades the database, runs the rule tests, checks the data, measures the queries, and tests backup and restore.
Asks for the password once. It is passed to the steps in memory and never written to a file.
Usage: python run_all.py [database]   (default: talentra_smoke)"""
import getpass, os, subprocess, sys
from pathlib import Path

here, db = Path(__file__).resolve().parent, sys.argv[1] if len(sys.argv) > 1 else "talentra_smoke"
env = dict(os.environ)
if "TALENTRA_ADMIN_PASSWORD" not in env:
    env["TALENTRA_ADMIN_PASSWORD"] = getpass.getpass("Password of the MySQL user root (stays invisible while you type): ")
done = []
for step, title in (("upgrade", "Upgrade and rule tests"), ("validate", "Data check"), ("measure", "Speed"), ("backup", "Backup and restore")):
    print(f"\n===== {title} =====", flush=True)
    code = subprocess.call([sys.executable, str(here / "docket_tool.py"), step, "--database", db], env=env)
    done.append((title, code))
    if step == "upgrade" and code:
        break                                   # the other steps need the upgraded database
print("\n===== Summary =====")
for title, code in done:
    print(f"{title}: {'OK' if code == 0 else 'PROBLEM, read the lines above'}")
sys.exit(any(c for _, c in done))
