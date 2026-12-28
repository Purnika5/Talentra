#!/usr/bin/env python3
"""Docket tool for the Talentra database. It logs in as the MySQL root user (hidden prompt).

    python docket_tool.py upgrade --database talentra_smoke     add the docket rules and tables, encrypt the contacts, run the tests
    python docket_tool.py test    --database talentra_smoke     only the tests (every test is undone again)
    python docket_tool.py measure --database talentra           time the query set and the indexes, write results/performance_*.md
    python docket_tool.py validate --database talentra          check the data against the docket rules, write results/validation_*.md
    python docket_tool.py backup  --database talentra           back up, restore into <database>_restore, compare, write results/backup_*.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import math
import os
import platform
import random
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

try:
    import mysql.connector
except ImportError:
    sys.exit(f'One package is missing. Install it with:\n  "{sys.executable}" -m pip install mysql-connector-python')

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "talentra_website"))
from talentra_web import vault  # noqa: E402

RESULTS = HERE.parent / "results"
SQL = HERE.parent / "talentra_docket_upgrade.sql"
Error = mysql.connector.Error


class Server:
    def __init__(self, a, password):
        self.a, self.password = a, password

    def connect(self, database=None, user=None, password=None):
        return mysql.connector.connect(host=self.a.host, port=self.a.db_port, user=user or self.a.admin, password=self.password if password is None else password,
                                       database=self.a.database if database is None else database or None, charset="utf8mb4", collation="utf8mb4_0900_ai_ci", autocommit=True)


def one(cur, sql, args=()):
    cur.execute(sql, args)
    r = cur.fetchall()
    return r[0][0] if r else None


def statements(text):
    """Split a file for MySQL Workbench into single statements. Understands DELIMITER."""
    end, buf = ";", []
    for line in text.splitlines():
        s = line.strip()
        if s.upper().startswith("DELIMITER "):
            end = s.split()[1]
            continue
        if not s or s.startswith("--"):
            continue
        buf.append(line)
        if s.endswith(end):
            yield "\n".join(buf).rstrip()[:-len(end)]
            buf = []
    if "".join(buf).strip():
        yield "\n".join(buf)


def report(name, db, lines):
    RESULTS.mkdir(exist_ok=True)
    f = RESULTS / f"{name}_{db}.md"
    f.write_text("\n".join(lines) + "\n", "utf-8")
    print(f"\nWritten: {f}")


def table(heads, rows):
    return ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)] + ["| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in r) + " |" for r in rows]


def machine(cur):
    v = one(cur, "SELECT VERSION()")
    pool = int(one(cur, "SELECT @@innodb_buffer_pool_size")) / 2 ** 30
    return f"{platform.system()} {platform.release()}, {os.cpu_count()} CPU cores, {platform.processor() or platform.machine()}, MySQL {v}, buffer pool {pool:.2f} GB"


def size(cur, db):
    cur.execute("SELECT SUM(data_length)/1e9, SUM(index_length)/1e9 FROM information_schema.tables WHERE table_schema=%s", (db,))
    d, i = cur.fetchall()[0]
    return float(d), float(i)


# ---------------------------------------------------------------- upgrade
def upgrade(srv):
    con = srv.connect()
    cur = con.cursor()
    try:
        people = one(cur, "SELECT COUNT(*) FROM (SELECT 1 FROM fact_application LIMIT 1) x")
    except Error:
        sys.exit("This database does not have the Talentra tables. Load the schema file first (see RUN_STEPS.md).")
    if not people:
        sys.exit("The data generator has not finished for this database. Run it first: the upgrade must come after it.")
    todo = list(statements(SQL.read_text("utf-8-sig")))
    start = time.time()
    print(f"Upgrading {srv.a.database}: {len(todo)} steps. All rows are kept.")
    for i, s in enumerate(todo, 1):
        t = time.time()
        try:
            cur.execute(s)
            if cur.with_rows:
                cur.fetchall()
        except Error as err:
            sys.exit(f"\nStopped at step {i}: {err.msg} (error {err.errno})\n{s[:300]}\n\nNothing is lost. Solve this, then start the upgrade again: finished steps are skipped or repeated safely.")
        took = time.time() - t
        if took > 3:
            print(f"  step {i} of {len(todo)}: {took:.0f}s  {' '.join(s.split())[:70]}", flush=True)
    encrypt(cur, srv.a.database)
    website_rights(cur, srv.a.database)
    memory(cur)
    print(f"Upgrade finished in {time.time() - start:.0f}s.")
    con.close()


def encrypt(cur, db):
    """Replace the placeholders of the data generator by encrypted values, and let the website add new ones."""
    if vault.AESGCM is None:
        print(f'  Contact details are NOT encrypted: a package is missing. Install it with\n    "{sys.executable}" -m pip install cryptography\n  and start the upgrade again.')
        return
    if not vault.KEY_FILE.exists() and one(cur, "SELECT COUNT(*) FROM candidate_contact WHERE LEFT(contact_value_encrypted,3)=_binary'v1:'"):
        sys.exit(f"This database has contact details that were encrypted with another key. Put that key back first: {vault.KEY_FILE}")
    if vault.make_key():
        print(f"  A new key was made: {vault.KEY_FILE}\n  Keep a copy in a safe place. Without it nobody can read the contact details. Never put it into Git.")
    n, last = 0, 0
    while True:
        cur.execute("SELECT x.id, x.candidate_profile_id, x.contact_type, u.email, u.phone_e164 FROM candidate_contact x JOIN candidate_profile c ON c.id=x.candidate_profile_id JOIN user_account u ON u.id=c.user_account_id "
                    "WHERE x.id>%s AND LEFT(x.contact_value_encrypted,4)=_binary'tok:' ORDER BY x.id LIMIT 2000", (last,))
        rows = cur.fetchall()
        if not rows:
            break
        cur.execute("START TRANSACTION")
        for i, c, kind, mail, phone in rows:
            cur.execute("UPDATE candidate_contact SET contact_value_encrypted=%s WHERE id=%s", (vault.lock(mail if kind == "email" else phone or f"+91{6000000000 + c}", c, kind), i))
        cur.execute("COMMIT")
        n, last = n + len(rows), rows[-1][0]
    print(f"  {n:,} contact details encrypted with AES-256-GCM.")
    cur.execute("SELECT host FROM mysql.user WHERE user='talentra_app'")
    for (host,) in cur.fetchall():
        host = host.decode() if isinstance(host, (bytes, bytearray)) else host
        cur.execute(f"GRANT INSERT, UPDATE ON `{db}`.`candidate_contact` TO 'talentra_app'@'{host}'")


def website_rights(cur, db):
    """The website may use the tables that this upgrade added, and gets the newest labels. A new installation gets the same rights from setup.py."""
    cur.execute("SELECT host FROM mysql.user WHERE user='talentra_app'")
    for (host,) in cur.fetchall():
        host = host.decode() if isinstance(host, (bytes, bytearray)) else host
        for t in ("candidate_accomplishment", "candidate_experience_skill"):
            cur.execute(f"GRANT INSERT, DELETE ON `{db}`.`{t}` TO 'talentra_app'@'{host}'")
    from setup import labels
    print(f"  {labels(cur):,} labels in English, Hindi and Telugu are up to date.")


def computer_memory():
    """Bytes of memory of this computer, or None."""
    try:
        if os.name == "nt":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("total", "free", "a", "b", "c", "d", "e")]
            s = Status()
            s.length = ctypes.sizeof(s)
            return s.total if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)) else None
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (AttributeError, OSError, ValueError):
        return None


def memory(cur):
    """MySQL keeps rows and indexes in the buffer pool. Its default of 128 MB is meant for tiny servers. This takes an eighth of the computer's memory, at most 2 GB."""
    have, total = int(one(cur, "SELECT @@innodb_buffer_pool_size")), computer_memory()
    if not total or srv_is_remote(cur):
        return
    want = min(2 ** 31, max(2 ** 28, total // 8 // 2 ** 27 * 2 ** 27))
    if have >= want:
        return
    try:
        cur.execute(f"SET PERSIST innodb_buffer_pool_size={want}")
        print(f"  MySQL may now use {want / 2 ** 30:.2f} GB for its buffer pool, before {have / 2 ** 30:.2f} GB.\n  To undo it, run in MySQL Workbench: RESET PERSIST innodb_buffer_pool_size;  and restart MySQL.")
    except Error as err:
        print(f"  The buffer pool stays at {have / 2 ** 30:.2f} GB: {err.msg}")


def srv_is_remote(cur):
    """The memory of this computer says nothing about MySQL on another one."""
    return (one(cur, "SELECT @@hostname") or "").lower() != platform.node().lower()


# ---------------------------------------------------------------- tests
class Skip(Exception):
    pass


def tests(srv):
    out, con = [], srv.connect()
    cur = con.cursor()
    cur.execute("SET time_zone='+00:00'")

    def note(module, name, ok, detail):
        out.append((module, name, "Pass" if ok else ("Skipped" if ok is None else "FAIL"), detail))
        print(f"  {'pass' if ok else 'skip' if ok is None else 'FAIL'}  {module}: {name}" + ("" if ok else f"  ({detail})"))

    def refused(module, name, sql, args=(), words=""):
        """The statement must be refused. It runs in a transaction that is undone."""
        con.start_transaction()
        try:
            for s, x in (sql if isinstance(sql, list) else [(sql, args)]):
                if any(v is None for v in x):
                    raise Skip
                cur.execute(s, x)
                if cur.with_rows:
                    cur.fetchall()
                elif s.lstrip()[:6] in ("UPDATE", "DELETE") and cur.rowcount == 0:
                    raise Skip
            note(module, name, False, "it was allowed")
        except Skip:
            note(module, name, None, "no matching sample row")
        except Error as err:
            note(module, name, words in err.msg, err.msg)
        con.rollback()

    print("Rules in the database")
    for t in ("audit_event", "wallet_ledger", "profile_view_history", "profile_download_history", "application_status_history", "login_attempt", "credit_consumption", "candidate_activity_log", "employer_shortlist_history"):
        refused("Append-only", f"change a row of {t}", f"UPDATE {t} SET created_by=1 LIMIT 1", words="append-only")
        refused("Append-only", f"delete a row of {t}", f"DELETE FROM {t} LIMIT 1", words="append-only")
    refused("Payments", "change the amount of an order", "UPDATE payment_order SET amount=amount+1 LIMIT 1", words="never change")
    refused("Payments", "delete an invoice", "DELETE FROM invoice LIMIT 1", words="never deleted")
    w = one(cur, "SELECT id FROM wallet LIMIT 1")
    refused("Wallet", "spend more than the balance", "INSERT INTO wallet_ledger(wallet_id,entry_type,amount,currency_code,idempotency_key,entry_time) VALUES(%s,'debit',999999999,'INR',%s,NOW())", (w, secrets.token_hex(8)), "too low")
    refused("Wallet", "a reversal without the original entry", "INSERT INTO wallet_ledger(wallet_id,entry_type,amount,currency_code,idempotency_key,entry_time) VALUES(%s,'reversal',5,'INR',%s,NOW())", (w, secrets.token_hex(8)), "")
    refused("Codes", "a status that is not in the code list", "UPDATE job_requirement SET job_status='banana' LIMIT 1", words="not an active code")
    refused("Codes", "the right word in the wrong case", "UPDATE job_requirement SET job_status='OPEN' WHERE job_status<>'open' LIMIT 1", words="not an active code")
    refused("Subscriptions", "two periods at the same time", "INSERT INTO subscription_period(subscription_licence_id,starts_at,ends_at,subscription_status) SELECT subscription_licence_id,starts_at,ends_at,'active' FROM subscription_period ORDER BY id LIMIT 1", words="period at that time")
    cur.execute("SELECT a.gig_worker_profile_id, a.gig_request_id FROM gig_assignment s JOIN gig_application a ON a.id=s.gig_application_id ORDER BY s.id LIMIT 1")
    g = cur.fetchall()
    gw, gr = g[0] if g else (None, None)
    refused("Gig marketplace", "book a worker twice for the same time", [
        ("INSERT INTO gig_request(requester_organisation_id,created_by_user_id,title,description,starts_at,ends_at,pricing_type,price_amount,currency_code,gig_status) SELECT requester_organisation_id,created_by_user_id,'Test','Test',starts_at,ends_at,'fixed',1,'INR','open' FROM gig_request WHERE id=%s", (gr,)),
        ("SET @g=LAST_INSERT_ID()", ()), ("INSERT INTO gig_application(gig_request_id,gig_worker_profile_id,application_status) VALUES(@g,%s,'accepted')", (gw,)),
        ("INSERT INTO gig_assignment(gig_application_id,assignment_status) VALUES(LAST_INSERT_ID(),'accepted')", ())], words="booked")
    seat = one(cur, "SELECT l.id FROM subscription_licence l JOIN licence_seat s ON s.subscription_licence_id=l.id AND s.released_at IS NULL GROUP BY l.id,l.max_users LIMIT 1")
    refused("Licences", "more people than seats", [("UPDATE subscription_licence SET max_users=1 WHERE id=%s OR id=%s", (seat, seat)), ("INSERT INTO licence_seat(subscription_licence_id,user_account_id) SELECT %s,MIN(id) FROM user_account", (seat,))], words="seats")
    closed = one(cur, "SELECT id FROM job_requirement WHERE NOT consultant_open LIMIT 1")
    refused("Sourcing", "a consultant asks for a job that is not open to consultants", "INSERT INTO sourcing_request(job_requirement_id,requesting_user_id,request_status) SELECT %s,MIN(id),'requested' FROM user_account", (closed,), "not open to consultants")
    cur.execute("SELECT m.user_account_id,(SELECT o.id FROM organisation o WHERE o.id<>m.organisation_id AND NOT EXISTS(SELECT 1 FROM organisation_user x WHERE x.organisation_id=o.id AND x.user_account_id=m.user_account_id) LIMIT 1) FROM organisation_user m WHERE m.membership_role='recruiter' AND m.valid_to IS NULL LIMIT 1")
    r = cur.fetchall()
    rec, other = r[0] if r else (None, None)
    refused("Organisation", "a recruiter posts a job for another company", "INSERT INTO job_requirement(organisation_id,created_by_user_id,job_title,job_description) VALUES(%s,%s,'Test','Test')", (other, rec), "does not belong")
    cur.execute("SELECT c.id,b.blocked_user_id FROM block_list b JOIN candidate_profile c ON c.user_account_id=b.blocker_user_id WHERE b.blocked_user_id IS NOT NULL LIMIT 1")
    b = cur.fetchall()
    cand, blocked = b[0] if b else (None, None)
    refused("Blocking", "a blocked person views the candidate", "INSERT INTO profile_view_history(candidate_profile_id,viewer_user_id,viewed_at) VALUES(%s,%s,NOW())", (cand, blocked), "blocked")
    refused("Blocking", "a blocked person downloads the candidate", "INSERT INTO profile_download_history(candidate_profile_id,actor_user_id,downloaded_at) VALUES(%s,%s,NOW())", (cand, blocked), "blocked")
    refused("Administration", "the recruiter role gets the right to register candidates", "INSERT INTO role_permission(access_role_id,permission_id) SELECT r.id,p.id FROM access_role r JOIN permission p WHERE r.role_code='recruiter' AND p.permission_code='candidate.register_on_behalf'", words="may not register")
    refused("Profile", "a recruiter registers a candidate", [("INSERT INTO user_account(email,display_name,account_status) VALUES(%s,'Test','active')", (f"t{secrets.token_hex(5)}@example.test",)), ("INSERT INTO candidate_profile(user_account_id,first_name,created_by) VALUES(LAST_INSERT_ID(),'Test',%s)", (rec,))], words="only the candidate")
    refused("Standards", "an email address with capital letters", "INSERT INTO user_account(email,display_name,account_status) VALUES('Test.Person@Example.test','Test','active')", words="chk_user_account_email")
    refused("Standards", "a phone number that is not E.164", "INSERT INTO user_account(email,display_name,account_status,phone_e164,phone_country_code) VALUES(%s,'Test','active','09876','IN')", (f"t{secrets.token_hex(5)}@example.test",), "chk_user_account_phone")
    refused("Standards", "a salary of zero for 'not disclosed'", "UPDATE job_requirement SET min_salary=0 LIMIT 1", words="chk_job_requirement_salary_known")

    refused("Profile", "an accomplishment of a kind that is not in the code list", "INSERT INTO candidate_accomplishment(candidate_profile_id,accomplishment_type_code,title) SELECT MIN(id),'medal','Test' FROM candidate_profile", words="not an active code")
    refused("Profile", "link a skill to a position of another candidate", "INSERT INTO candidate_experience_skill(candidate_experience_id,candidate_skill_id) SELECT e.id,(SELECT k.id FROM candidate_skill k WHERE k.candidate_profile_id<>e.candidate_profile_id LIMIT 1) FROM candidate_experience e LIMIT 1", words="different candidates")

    print("Search and daily numbers")
    n = one(cur, "SELECT COUNT(DISTINCT table_name) FROM information_schema.statistics WHERE table_schema=%s AND index_type='FULLTEXT'", (srv.a.database,))
    note("Search", "names and titles have a full-text index", n == 3, f"{n} tables")
    cur.execute("SELECT status FROM information_schema.events WHERE event_schema=%s AND event_name='ev_refresh_analytics'", (srv.a.database,))
    state = [r[0] for r in cur.fetchall()]
    note("Analytics", "the daily refresh is switched on", state == ["ENABLED"] and one(cur, "SELECT @@event_scheduler") == "ON", f"event {state[0].lower() if state else 'missing'}, scheduler {one(cur, 'SELECT @@event_scheduler')}")

    print("Audit written by the database itself")
    for name, sql, code in (("change a password in SQL", "UPDATE credential SET password_hash='x' LIMIT 1", "credential.change"), ("suspend an account in SQL", "UPDATE user_account SET account_status='suspended' WHERE account_status='active' LIMIT 1", "user_account.status"),
                            ("revoke a device in SQL", "UPDATE registered_device SET revoked_at=UTC_TIMESTAMP() WHERE revoked_at IS NULL LIMIT 1", "device.revoke")):
        con.start_transaction()
        try:
            top = one(cur, "SELECT COALESCE(MAX(id),0) FROM audit_event")
            cur.execute(sql)
            n = one(cur, "SELECT COUNT(*) FROM audit_event WHERE id>%s AND action_code=%s", (top, code))
            note("Audit", name, n == 1, f"{n} new audit row, {code}")
        except Error as err:
            note("Audit", name, False, err.msg)
        con.rollback()

    print("Encryption")
    if vault.ready():
        cur.execute("SELECT candidate_profile_id,contact_type,contact_value_encrypted FROM candidate_contact ORDER BY id DESC LIMIT 200")
        some = [(c, k, bytes(v)) for c, k, v in cur.fetchall()]
        plain = one(cur, "SELECT COUNT(*) FROM candidate_contact WHERE LEFT(contact_value_encrypted,3)<>_binary'v1:'")
        note("Encryption", "no contact detail without encryption", plain == 0, f"{plain} rows")
        good = sum(vault.unlock(v, c, k) is not None for c, k, v in some)
        note("Encryption", "the key opens the values", good == len(some) > 0, f"{good} of {len(some)} opened")
        if some:
            c, k, v = some[0]
            note("Encryption", "a value copied to another candidate cannot be opened", vault.unlock(v, c + 1, k) is None, "refused")
            note("Encryption", "a changed value cannot be opened", vault.unlock(v[:-1] + bytes([v[-1] ^ 1]), c, k) is None, "refused")
    else:
        note("Encryption", "contact details", None, "no key or package yet: run the upgrade")

    print("Two people at the same moment")
    race(srv, con, cur, note)
    print("Rights of the database roles")
    roles(srv, cur, note)
    con.close()
    bad = sum(r[2] == "FAIL" for r in out)
    good = sum(r[2] == "Pass" for r in out)
    now = dt.datetime.now().strftime("%d %B %Y, %H:%M")
    report("access_and_rule_test", srv.a.database, [f"# Access and rule test: {srv.a.database}", "", f"{now}. **{good} passed, {bad} failed, {len(out) - good - bad} skipped.** Each test tries something that is not allowed and expects MySQL to refuse it. Everything is undone afterwards.", ""] + table(["Module", "Test", "Result", "Answer of MySQL"], out))
    print(f"\n{good} passed, {bad} failed, {len(out) - good - bad} skipped.")
    return bad


def race(srv, con, cur, note):
    """Ten logins of one new user at the same moment. Only two may succeed. The test user is removed again."""
    mail = f"race{secrets.token_hex(5)}@example.test"
    cur.execute("INSERT INTO user_account(email,display_name,account_status) VALUES(%s,'Race test','active')", (mail,))
    uid, res = cur.lastrowid, []
    try:
        dev = []
        for _ in range(10):
            cur.execute("INSERT INTO registered_device(user_account_id,device_fingerprint_hash,device_name) VALUES(%s,%s,'Test')", (uid, secrets.token_hex(16)))
            dev.append(cur.lastrowid)
        gate = threading.Barrier(10)

        def go(d):
            c = srv.connect()
            k = c.cursor()
            gate.wait()
            for _ in range(5):
                try:
                    k.execute("INSERT INTO user_session(user_account_id,registered_device_id,started_at,last_activity_at,session_token_hash) VALUES(%s,%s,UTC_TIMESTAMP(),UTC_TIMESTAMP(),%s)", (uid, d, secrets.token_hex(16)))
                    res.append("ok")
                    break
                except Error as err:
                    if err.errno != 1213:             # a deadlock is tried again, like the website does
                        res.append(err.msg)
                        break
            c.close()
        ts = [threading.Thread(target=go, args=(d,)) for d in dev]
        [t.start() for t in ts]
        [t.join() for t in ts]
        live = one(cur, "SELECT COUNT(*) FROM user_session WHERE user_account_id=%s", (uid,))
        note("Devices", "ten logins at once with a limit of two", live == 2 and res.count("ok") == 2, f"{live} sessions opened, {len(res) - res.count('ok')} refused: {next((r for r in res if r != 'ok'), '')}")
    finally:
        for t in ("user_session", "registered_device"):
            cur.execute(f"DELETE FROM {t} WHERE user_account_id=%s", (uid,))
        cur.execute("DELETE FROM user_account WHERE id=%s", (uid,))


def roles(srv, cur, note):
    user, pw, db = "talentra_role_test", secrets.token_urlsafe(18) + "aA1!", srv.a.database
    cur.execute(f"CREATE USER IF NOT EXISTS '{user}'@'%' IDENTIFIED BY %s", (pw,))
    try:
        cur.execute(f"ALTER USER '{user}'@'%' IDENTIFIED BY %s", (pw,))
        for role, yes, no in (("guest", ["SELECT * FROM v_published_jobs LIMIT 1"], ["SELECT * FROM user_account LIMIT 1", "SELECT * FROM job_application LIMIT 1"]),
                              ("recruiter", ["CALL sp_company_job(1)", "CALL sp_visible_candidate(1,1,5)"], ["SELECT * FROM job_requirement LIMIT 1", "SELECT * FROM candidate_contact LIMIT 1", "DELETE FROM audit_event LIMIT 1"]),
                              ("consultant", ["SELECT * FROM v_consultant_job LIMIT 1"], ["SELECT * FROM job_requirement LIMIT 1", "SELECT * FROM wallet LIMIT 1"]),
                              ("analyst", ["SELECT * FROM agg_kpi_day LIMIT 1"], ["SELECT * FROM candidate_profile LIMIT 1", "UPDATE fact_application SET application_count=2 LIMIT 1"]),
                              ("auditor", ["SELECT * FROM audit_event LIMIT 1", "SELECT * FROM v_masked_user LIMIT 1"], ["SELECT * FROM credential LIMIT 1", "UPDATE audit_event SET outcome='x' LIMIT 1", "INSERT INTO audit_event(action_code,entity_name) VALUES('x','x')"])):
            r = f"talentra_{role}_role"
            cur.execute(f"GRANT {r} TO '{user}'@'%'")
            cur.execute(f"SET DEFAULT ROLE {r} TO '{user}'@'%'")
            c = srv.connect(user=user, password=pw)
            k = c.cursor()
            for want, qs in ((True, yes), (False, no)):
                for s in qs:
                    try:
                        k.execute(s)
                        rows = k.fetchall() if k.with_rows else []
                        while k.nextset():
                            pass
                        got, text = True, f"{len(rows)} row(s) returned"
                    except Error as err:
                        got, text = False, err.msg
                    note("Roles", f"{role} {'may' if want else 'may not'} run: {s}", got == want, text)
            c.close()
            cur.execute(f"REVOKE {r} FROM '{user}'@'%'")
    finally:
        cur.execute(f"DROP USER IF EXISTS '{user}'@'%'")


# ---------------------------------------------------------------- validation of the data
CHECKS = [
    ("Section 5, group 3", "Email addresses with capital letters", "SELECT COUNT(*) FROM user_account WHERE BINARY email<>LOWER(email)"),
    ("Section 5, group 3", "Phone numbers that are not E.164", "SELECT COUNT(*) FROM user_account WHERE phone_e164 IS NOT NULL AND NOT REGEXP_LIKE(phone_e164,'^[+][1-9][0-9]{6,14}$')"),
    ("Section 5, group 3", "Money without a currency (jobs, offers)", "SELECT (SELECT COUNT(*) FROM job_requirement WHERE COALESCE(min_salary,max_salary) IS NOT NULL AND currency_code IS NULL)+(SELECT COUNT(*) FROM job_offer WHERE offered_salary IS NOT NULL AND currency_code IS NULL)"),
    ("Section 5, group 5", "Salaries of zero", "SELECT COUNT(*) FROM job_requirement WHERE min_salary=0 OR max_salary=0"),
    ("Section 5, group 5", "Empty texts used for 'missing'", "SELECT (SELECT COUNT(*) FROM candidate_profile WHERE headline='' OR last_name='' OR summary='')+(SELECT COUNT(*) FROM organisation WHERE website='')"),
    ("Section 5, group 9", "People with more open sessions than devices allowed", "SELECT COUNT(*) FROM (SELECT s.user_account_id,COUNT(*) n,(SELECT COALESCE(MAX(l.max_devices_per_user),2) FROM licence_seat t JOIN subscription_licence l ON l.id=t.subscription_licence_id WHERE t.user_account_id=s.user_account_id AND t.released_at IS NULL) lim "
     "FROM user_session s WHERE s.ended_at IS NULL AND s.revoked_at IS NULL GROUP BY s.user_account_id HAVING n>lim) x"),
    ("Section 5, group 9", "Licences with more seats than allowed", "SELECT COUNT(*) FROM (SELECT l.id FROM subscription_licence l JOIN licence_seat s ON s.subscription_licence_id=l.id AND s.released_at IS NULL GROUP BY l.id,l.max_users HAVING COUNT(*)>l.max_users) x"),
    ("Section 5, group 10", "Subscription periods that overlap", "SELECT COUNT(*) FROM subscription_period a JOIN subscription_period b ON a.subscription_licence_id=b.subscription_licence_id AND a.id<b.id WHERE a.starts_at<b.ends_at AND b.starts_at<a.ends_at"),
    ("Section 5, group 10", "Wallets below zero", "SELECT COUNT(*) FROM (SELECT wallet_id FROM wallet_ledger GROUP BY wallet_id HAVING SUM(IF(entry_type='debit',-amount,amount))<0) x"),
    ("Section 5, group 10", "Reversals without the original entry", "SELECT COUNT(*) FROM wallet_ledger WHERE entry_type='reversal' AND original_entry_id IS NULL"),
    ("Gig rules", "Gig workers booked twice", "SELECT COUNT(*) FROM gig_assignment a1 JOIN gig_application p1 ON p1.id=a1.gig_application_id JOIN gig_request r1 ON r1.id=p1.gig_request_id JOIN gig_application p2 ON p2.gig_worker_profile_id=p1.gig_worker_profile_id AND p2.id<>p1.id "
     "JOIN gig_assignment a2 ON a2.gig_application_id=p2.id JOIN gig_request r2 ON r2.id=p2.gig_request_id WHERE a1.assignment_status<>'cancelled' AND a2.assignment_status<>'cancelled' AND r1.starts_at<r2.ends_at AND r2.starts_at<r1.ends_at"),
    ("Section 3", "Sourcing requests for jobs that are not open to consultants", "SELECT COUNT(*) FROM sourcing_request s JOIN job_requirement j ON j.id=s.job_requirement_id WHERE NOT j.consultant_open"),
    ("Section 3", "Jobs written by someone outside the company", "SELECT COUNT(*) FROM job_requirement j WHERE NOT EXISTS (SELECT 1 FROM organisation_user m WHERE m.organisation_id=j.organisation_id AND m.user_account_id=j.created_by_user_id)"),
    ("Section 3", "Views by someone the candidate blocked", "SELECT COUNT(*) FROM block_list b JOIN candidate_profile c ON c.user_account_id=b.blocker_user_id JOIN profile_view_history v ON v.candidate_profile_id=c.id AND v.viewer_user_id=b.blocked_user_id"),
    ("Section 3", "Recruiters who may register candidates", "SELECT COUNT(*) FROM role_permission x JOIN access_role r ON r.id=x.access_role_id JOIN permission p ON p.id=x.permission_id WHERE r.role_code='recruiter' AND p.permission_code='candidate.register_on_behalf'"),
    ("Section 4", "Skills linked to a position of another candidate", "SELECT COUNT(*) FROM candidate_experience_skill x JOIN candidate_experience e ON e.id=x.candidate_experience_id JOIN candidate_skill k ON k.id=x.candidate_skill_id WHERE e.candidate_profile_id<>k.candidate_profile_id"),
    ("Pipeline", "Applications without a history", "SELECT COUNT(*) FROM job_application a WHERE NOT EXISTS (SELECT 1 FROM application_status_history h WHERE h.job_application_id=a.id)"),
    ("Pipeline", "Star schema rows with another status than the application", "SELECT COUNT(*) FROM fact_application f JOIN job_application a ON a.id=f.application_id WHERE f.status_code<>a.application_status"),
]


def validate(srv):
    con = srv.connect()
    cur = con.cursor()
    db, rows, bad = srv.a.database, [], 0
    for group, name, sql in CHECKS:
        t = time.time()
        n = int(one(cur, sql) or 0)
        bad += n > 0
        rows.append((group, name, f"{n:,}", "Pass" if n == 0 else "FAIL"))
        print(f"  {'pass' if n == 0 else 'FAIL'}  {name}: {n:,}  ({time.time() - t:.1f}s)", flush=True)
    codes = []
    if one(cur, "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s AND table_name='reference_code'", (db,)):
        for t, c, d in code_columns():
            n = int(one(cur, f"SELECT COUNT(*) FROM `{t}` x WHERE x.`{c}` IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code r WHERE r.domain_code=%s AND r.code=CONVERT(x.`{c}` USING utf8mb4) COLLATE utf8mb4_bin)", (d,)))
            bad += n > 0
            codes.append((f"{t}.{c}", d, f"{n:,}", "Pass" if n == 0 else "FAIL"))
        print(f"  {'pass' if all(c[3] == 'Pass' for c in codes) else 'FAIL'}  {len(codes)} code columns checked against reference_code", flush=True)
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=%s AND table_type='BASE TABLE' ORDER BY table_name", (db,))
    counts = [(t, f"{one(cur, f'SELECT COUNT(*) FROM `{t}`'):,}") for (t,) in cur.fetchall()]
    dup = one(cur, "SELECT COALESCE(SUM(n-1),0) FROM (SELECT COUNT(*) n FROM candidate_profile WHERE date_of_birth IS NOT NULL GROUP BY first_name,last_name,date_of_birth,current_city_id HAVING n>1) x")
    multi = one(cur, "SELECT COUNT(*) FROM candidate_profile WHERE first_name REGEXP '[^ -~]'")
    cur.execute("SELECT application_status,COUNT(*) FROM job_application GROUP BY 1 ORDER BY 2 DESC")
    pipe = [(s, f"{n:,}") for s, n in cur.fetchall()]
    report("validation", db, [f"# Seed validation report: {db}", "", f"{dt.datetime.now():%d %B %Y, %H:%M}. {machine(cur)}. **{bad} checks failed.** A result of 0 means that no row breaks the rule.", "", "## Rules", ""] + table(["Docket", "Check", "Rows that break it", "Result"], rows)
           + ["", "## Planted data-quality cases", ""] + table(["Case", "Rows"], [("Likely duplicate candidates (same name, birth date and city)", f"{int(dup):,}"), ("Names in Hindi or Telugu script", f"{multi:,}")]) + ["", "## Applications by status", ""] + table(["Status", "Rows"], pipe)
           + (["", "## Code columns", ""] + table(["Column", "Code list", "Rows outside the list", "Result"], codes) if codes else []) + ["", "## Rows in each table", ""] + table(["Table", "Rows"], counts))
    con.close()
    return bad


def code_columns():
    """Read from the upgrade file, so that both always agree."""
    text = SQL.read_text("utf-8-sig")
    seen = re.findall(r"MESSAGE_TEXT='(\w+)\.(\w+) is not an active code of reference_code\.(\w+)'", text)
    return list(dict.fromkeys(seen))


# ---------------------------------------------------------------- performance
# (name, kind, SQL, query that picks example values from a random id, table of that id)
QUERIES = [
    ("Q1 Log in by email", "lookup", "SELECT id, account_status FROM user_account WHERE email=%s", "SELECT email FROM user_account WHERE id>=%s ORDER BY id LIMIT 1", "user_account"),
    ("Q2 Open jobs for a role in a city", "functional", "SELECT id, job_title, min_salary, max_salary FROM job_requirement WHERE job_role_id=%s AND city_id=%s AND job_status='open' AND publish_state='published' ORDER BY published_at DESC LIMIT 20", "SELECT job_role_id, city_id FROM job_requirement WHERE id>=%s AND job_role_id IS NOT NULL AND city_id IS NOT NULL ORDER BY id LIMIT 1", "job_requirement"),
    ("Q3 Applicants of a job by status", "functional", "SELECT a.id, c.headline, a.applied_at FROM job_application a JOIN candidate_profile c ON c.id=a.candidate_profile_id WHERE a.job_requirement_id=%s AND a.application_status='applied' LIMIT 100", "SELECT job_requirement_id FROM job_application WHERE id>=%s ORDER BY id LIMIT 1", "job_application"),
    ("Q4 Applications of a candidate", "functional", "SELECT a.id, j.job_title, a.application_status FROM job_application a JOIN job_requirement j ON j.id=a.job_requirement_id WHERE a.candidate_profile_id=%s ORDER BY a.applied_at DESC LIMIT 50", "SELECT candidate_profile_id FROM job_application WHERE id>=%s ORDER BY id LIMIT 1", "job_application"),
    ("Q5 Candidates with a skill, city and experience", "performance", "SELECT c.id, c.headline FROM candidate_skill s JOIN candidate_profile c ON c.id=s.candidate_profile_id WHERE s.skill_id=%s AND c.current_city_id=%s AND c.total_experience_months>=36 AND c.deleted_at IS NULL AND c.profile_visibility<>'private' LIMIT 20",
     "SELECT s.skill_id, c.current_city_id FROM candidate_skill s JOIN candidate_profile c ON c.id=s.candidate_profile_id WHERE s.id>=%s AND c.current_city_id IS NOT NULL ORDER BY s.id LIMIT 1", "candidate_skill"),
    ("Q6 Open sessions of a person", "transactional", "SELECT COUNT(*) FROM user_session WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", "SELECT user_account_id FROM user_session WHERE id>=%s ORDER BY id LIMIT 1", "user_session"),
    ("Q7 Balance of a wallet", "transactional", "SELECT SUM(IF(entry_type='debit',-amount,amount)) FROM wallet_ledger WHERE wallet_id=%s", "SELECT wallet_id FROM wallet_ledger WHERE id>=%s ORDER BY id LIMIT 1", "wallet_ledger"),
    ("Q8 Newest messages of a person", "functional", "SELECT id, delivery_status, queued_at FROM notification_delivery WHERE user_account_id=%s ORDER BY queued_at DESC LIMIT 50", "SELECT user_account_id FROM notification_delivery WHERE id>=%s ORDER BY id LIMIT 1", "notification_delivery"),
    ("Q9 Is a gig worker free?", "transactional", "SELECT g.id FROM gig_application a JOIN gig_assignment s ON s.gig_application_id=a.id JOIN gig_request g ON g.id=a.gig_request_id WHERE a.gig_worker_profile_id=%s AND s.assignment_status<>'cancelled' AND g.starts_at<UTC_TIMESTAMP()+INTERVAL 30 DAY AND g.ends_at>UTC_TIMESTAMP()", "SELECT gig_worker_profile_id FROM gig_application WHERE id>=%s ORDER BY id LIMIT 1", "gig_application"),
    ("Q10 History of a profile's views", "functional", "SELECT viewer_user_id, viewed_at FROM profile_view_history WHERE candidate_profile_id=%s ORDER BY viewed_at DESC LIMIT 50", "SELECT candidate_profile_id FROM profile_view_history WHERE id>=%s ORDER BY id LIMIT 1", "profile_view_history"),
    ("Q11 Hiring funnel of the whole platform", "performance", "SELECT status_code, SUM(application_count) FROM fact_application GROUP BY status_code", None, None),
    ("Q12 The same funnel from the aggregate", "performance", "SELECT status_code, SUM(application_count) FROM agg_application_month GROUP BY status_code", None, None),
    ("Q13 People by the start of any name", "functional", "SELECT id, display_name FROM user_account WHERE MATCH(display_name) AGAINST(%s IN BOOLEAN MODE) AND deleted_at IS NULL LIMIT 20",
     "SELECT CONCAT('+',LEFT(SUBSTRING_INDEX(display_name,' ',-1),4),'*') FROM user_account WHERE id>=%s AND display_name REGEXP '^[A-Za-z]+ [A-Za-z]{4,}$' ORDER BY id LIMIT 1", "user_account"),
]
# One index for each module: (module, table, columns, query, example values, table of the id)
INDEXES = [
    ("Master data", "city", "state_id,name", "SELECT id FROM city WHERE state_id=%s ORDER BY name", "SELECT state_id FROM city WHERE id>=%s ORDER BY id LIMIT 1", "city"),
    ("Profile", "candidate_profile", "current_city_id,total_experience_months", "SELECT COUNT(*) FROM candidate_profile WHERE current_city_id=%s AND total_experience_months>=36", "SELECT current_city_id FROM candidate_profile WHERE id>=%s AND current_city_id IS NOT NULL ORDER BY id LIMIT 1", "candidate_profile"),
    ("Jobs and Applications", "job_application", "candidate_profile_id,applied_at", *QUERIES[3][2:]),
    ("Administration", "audit_event", "actor_user_id,event_time", "SELECT id, action_code, event_time FROM audit_event WHERE actor_user_id=%s ORDER BY event_time DESC LIMIT 50", "SELECT actor_user_id FROM audit_event WHERE id>=%s AND actor_user_id IS NOT NULL ORDER BY id LIMIT 1", "audit_event"),
    ("Organisation and account", "recruiter_mapping", "recruiter_user_id,organisation_id", "SELECT organisation_id FROM recruiter_mapping WHERE recruiter_user_id=%s AND is_active", "SELECT recruiter_user_id FROM recruiter_mapping WHERE id>=%s ORDER BY id LIMIT 1", "recruiter_mapping"),
    ("Gig marketplace", "gig_request", "gig_status,starts_at", "SELECT id, title, starts_at FROM gig_request WHERE gig_status='open' AND starts_at>UTC_TIMESTAMP() ORDER BY starts_at LIMIT 20", None, None),
    ("Licences, devices, sessions", "user_session", "user_account_id,ended_at,revoked_at", *QUERIES[5][2:]),
    ("Sourcing", "sourcing_request", "consultant_user_id,request_status", "SELECT id FROM sourcing_request WHERE consultant_user_id=%s AND request_status='accepted'", "SELECT consultant_user_id FROM sourcing_request WHERE id>=%s AND consultant_user_id IS NOT NULL ORDER BY id LIMIT 1", "sourcing_request"),
    ("Subscriptions, wallet, payments", "wallet_ledger", "wallet_id,entry_time", *QUERIES[6][2:]),
    ("Notifications, preferences, community", "notification_delivery", "user_account_id,delivery_status,queued_at", "SELECT COUNT(*) FROM notification_delivery WHERE user_account_id=%s AND delivery_status='delivered'", *QUERIES[7][3:]),
    ("Analytics", "fact_application", "applied_date_key,status_code", "SELECT status_code, COUNT(*) FROM fact_application WHERE applied_date_key BETWEEN 20260601 AND 20260607 GROUP BY status_code", None, None),
]


def examples(cur, pick, tab, n=50):
    if not pick:
        return [()]
    lo, hi = 1, int(one(cur, f"SELECT MAX(id) FROM {tab}") or 1)
    rnd, out = random.Random(7), []                 # the same examples every time, so that two reports can be compared
    for _ in range(n):
        cur.execute(pick, (rnd.randint(lo, hi),))
        r = cur.fetchall()
        if r:
            out.append(tuple(r[0]))
    return out


def clock(cur, sql, args, runs, seconds):
    ms, end = [], time.perf_counter() + seconds
    for i in range(runs):
        t = time.perf_counter()
        cur.execute(sql, args[i % len(args)])
        cur.fetchall()
        ms.append((time.perf_counter() - t) * 1000)
        if time.perf_counter() > end:
            break
    return sorted(ms)


def share(ms, p):
    return ms[max(0, math.ceil(p * len(ms)) - 1)]


def plan(cur, sql, args):
    cur.execute("EXPLAIN FORMAT=TRADITIONAL " + sql, args)
    h = [d[0] for d in cur.description]
    return [dict(zip(h, r)) for r in cur.fetchall()]


def show_plan(p):
    return "; ".join(f"{x['table']}: {x['type']}, {x['key'] or 'no index'}, {x['rows'] or 0:,} rows" + (f", {x['Extra']}" if x["Extra"] else "") for x in p)


def measure(srv):
    con = srv.connect()
    cur = con.cursor()
    db = srv.a.database
    cur.execute("SET time_zone='+00:00'")
    have = lambda t: one(cur, "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s AND table_name=%s", (db, t))
    big = [(t, one(cur, f"SELECT COUNT(*) FROM {t}")) for t in ("candidate_profile", "job_requirement", "job_application", "application_status_history", "notification_delivery")]
    d, i = size(cur, db)
    rows, plans, sqls = [], [], []
    print(f"Query set, {srv.a.runs} runs each")
    for name, kind, sql, pick, tab in QUERIES:
        if ("agg_" in sql and not have("agg_application_month")) or ("MATCH(" in sql and not one(cur, "SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema=%s AND index_type='FULLTEXT'", (db,))):
            continue
        args = examples(cur, pick, tab)
        if not args:
            continue
        cur.execute("SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_reads'")
        before = int(cur.fetchall()[0][1])
        first = clock(cur, sql, args, 1, 600)[0]
        ms = clock(cur, sql, args, srv.a.runs, srv.a.seconds)
        cur.execute("SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_reads'")
        disk = int(cur.fetchall()[0][1]) - before
        rows.append((name, kind, len(ms), f"{first:.2f}", f"{share(ms, .5):.2f}", f"{share(ms, .95):.2f}", f"{share(ms, .99):.2f}", f"{disk:,}"))
        plans.append((name, show_plan(plan(cur, sql, args[0]))))
        sqls += [f"**{name}**", "", "```sql", sql.replace("%s", "?") + ";", "```", ""]
        print("  " + "  ".join(str(x) for x in rows[-1]), flush=True)
    print("One index for each module: the same query with the index and with the index hidden from the optimiser")
    idx = []
    for module, tab, cols, sql, pick, ptab in INDEXES:
        cur.execute("SELECT index_name FROM information_schema.statistics WHERE table_schema=%s AND table_name=%s AND index_name<>'PRIMARY' GROUP BY index_name HAVING GROUP_CONCAT(column_name ORDER BY seq_in_index)=%s", (db, tab, cols))
        got = cur.fetchall()
        args = examples(cur, pick, ptab, 20)
        if not got or not args:
            continue
        # other indexes on the same first column would hide the effect, so they are hidden as well
        cur.execute("SELECT index_name FROM information_schema.statistics WHERE table_schema=%s AND table_name=%s AND seq_in_index=1 AND column_name=%s AND index_name<>'PRIMARY'", (db, tab, cols.split(",")[0]))
        hide = [r[0] for r in cur.fetchall()]
        with_ = clock(cur, sql, args, 30, 20)
        try:
            for n in hide:
                cur.execute(f"ALTER TABLE `{tab}` ALTER INDEX `{n}` INVISIBLE")
            without = clock(cur, sql, args, 5, 20)
            p = show_plan(plan(cur, sql, args[0]))
        finally:
            for n in hide:
                cur.execute(f"ALTER TABLE `{tab}` ALTER INDEX `{n}` VISIBLE")
        a, b = share(without, .5), share(with_, .5)
        idx.append((module, got[0][0], f"{one(cur, f'SELECT COUNT(*) FROM {tab}'):,}", f"{a:.2f}", f"{b:.2f}", f"{a / b:.0f}x" if a > b * 1.5 else "no clear gain", p))
        print("  " + "  ".join(str(x) for x in idx[-1][:6]), flush=True)
    cur.execute("SELECT s.table_name,s.index_name,SUM(s.stat_value)*@@innodb_page_size/1e6 mb FROM mysql.innodb_index_stats s WHERE s.database_name=%s AND s.stat_name='size' GROUP BY 1,2 ORDER BY mb DESC LIMIT 12", (db,))
    sizes = [(t, n, f"{float(m):,.0f}") for t, n, m in cur.fetchall()]
    note = srv.a.hardware or machine(cur)
    report("performance", db, [f"# Performance report: {db}", "", f"{dt.datetime.now():%d %B %Y, %H:%M}", ""] + table(["What", "Value"], [("Hardware and engine", note + f"; MySQL {one(cur, 'SELECT VERSION()')}, buffer pool {int(one(cur, 'SELECT @@innodb_buffer_pool_size')) / 2 ** 30:.2f} GB"), ("Data on disk", f"{d:.2f} GB rows, {i:.2f} GB indexes")] + [(f"Rows in {t}", f"{n:,}") for t, n in big])
           + ["", f"Method: one connection, one first run, then up to {srv.a.runs} runs with 50 different example values (at most {srv.a.seconds} seconds per query). Times are in milliseconds, measured in the client and include fetching the rows.", "", "## Query set", ""]
           + table(["Query", "Kind", "Runs", "First run", "p50", "p95", "p99", "Pages read from disk"], rows) + ["", "## Execution plans", ""] + table(["Query", "Plan (table: access, index, rows)"], plans)
           + ["", "## One index for each module, before and after", "", "'Without' hides the index from the optimiser (`ALTER INDEX … INVISIBLE`) and makes it visible again afterwards. Median of the runs, in milliseconds.", ""] + table(["Module", "Index", "Rows in the table", "Without", "With", "Faster", "Plan without the index"], idx)
           + ["", "## Largest indexes", ""] + table(["Table", "Index", "MB"], sizes) + ["", "## Query text", ""] + sqls)
    con.close()


# ---------------------------------------------------------------- backup
def program(name):
    p = shutil.which(name)
    if p:
        return p
    for base in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", "")):
        hit = sorted(Path(base, "MySQL").glob(f"MySQL Server */bin/{name}.exe")) if base else []
        if hit:
            return str(hit[-1])
    sys.exit(f"The program {name} was not found. It is in the bin folder of MySQL Server.")


def backup(srv):
    db, target = srv.a.database, srv.a.database + "_restore"
    dump_exe, client = program("mysqldump"), program("mysql")
    env = {**os.environ, "MYSQL_PWD": srv.password}
    base = ["-h", srv.a.host, "-P", str(srv.a.db_port), "-u", srv.a.admin]
    con = srv.connect()
    cur = con.cursor()
    if one(cur, "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name=%s", (target,)):
        sys.exit(f"The database {target} exists already. Drop it first, or it would be overwritten.")
    RESULTS.mkdir(exist_ok=True)
    f = Path(srv.a.file) if srv.a.file else RESULTS / f"{db}.sql"
    print("Backing up...", flush=True)
    t = time.time()
    with f.open("wb") as o:
        r = subprocess.run([dump_exe, *base, "--single-transaction", "--quick", "--routines", "--triggers", "--events", "--set-gtid-purged=OFF", "--default-character-set=utf8mb4", db], stdout=o, stderr=subprocess.PIPE, env=env)
    if r.returncode:
        sys.exit(r.stderr.decode("utf-8", "replace"))
    t1 = time.time() - t
    mb = f.stat().st_size / 1e6
    print(f"  {t1:.0f}s, {mb:,.0f} MB\nRestoring into {target}...", flush=True)
    cur.execute(f"CREATE DATABASE `{target}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
    t = time.time()
    with f.open("rb") as i:
        r = subprocess.run([client, *base, "--default-character-set=utf8mb4", target], stdin=i, stderr=subprocess.PIPE, env=env)
    if r.returncode:
        sys.exit(r.stderr.decode("utf-8", "replace"))
    t2 = time.time() - t
    print(f"  {t2:.0f}s\nComparing...", flush=True)
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=%s AND table_type='BASE TABLE'", (db,))
    names, wrong, total = [r[0] for r in cur.fetchall()], [], 0
    for n in names:
        a, b = (one(cur, f"SELECT COUNT(*) FROM `{x}`.`{n}`") for x in (db, target))
        total += a
        if a != b:
            wrong.append(n)
    parts = []
    for what, view, col in (("Triggers", "triggers", "trigger_schema"), ("Views", "views", "table_schema"), ("Procedures", "routines", "routine_schema"), ("Events", "events", "event_schema"), ("Foreign keys", "referential_constraints", "constraint_schema"), ("Check constraints", "check_constraints", "constraint_schema")):
        parts.append((what, *(one(cur, f"SELECT COUNT(*) FROM information_schema.{view} WHERE {col}=%s", (x,)) for x in (db, target))))
    ok = not wrong and all(a == b for _, a, b in parts)
    if not srv.a.keep:
        cur.execute(f"DROP DATABASE `{target}`")
        f.unlink()
    report("backup_and_restore", db, [f"# Backup and restore log: {db}", "", f"{dt.datetime.now():%d %B %Y, %H:%M}. {srv.a.hardware or machine(cur)}.", ""] + table(["Step", "Result"], [("Backup (mysqldump, one consistent snapshot, no locks)", f"{t1 / 60:.1f} minutes, {mb:,.0f} MB"), ("Restore into an empty database", f"{t2 / 60:.1f} minutes"),
           ("Tables compared", f"{len(names)}, {total:,} rows"), ("Tables with a different number of rows", ", ".join(wrong) or "none"), ("Result", "Pass" if ok else "FAIL")]) + [""] + table(["Objects", "Original", "Restored"], parts))
    print("Pass" if ok else "FAIL")
    con.close()
    return not ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("upgrade", "test", "measure", "validate", "backup"))
    ap.add_argument("--database", default="talentra_smoke")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--db-port", type=int, default=3306)
    ap.add_argument("--admin", default="root")
    ap.add_argument("--runs", type=int, default=200, help="measure: runs of each query (default 200)")
    ap.add_argument("--seconds", type=int, default=60, help="measure: at most this long for each query (default 60)")
    ap.add_argument("--hardware", default="", help="text about this computer for the reports")
    ap.add_argument("--file", default="", help="backup: where to write the backup file")
    ap.add_argument("--keep", action="store_true", help="backup: keep the file and the restored database")
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    if not re.fullmatch(r"\w{1,50}", a.database):
        sys.exit("The database name is not valid.")
    pw = os.environ.get("TALENTRA_ADMIN_PASSWORD")
    if pw is None:
        pw = getpass.getpass(f"Password of the MySQL user {a.admin} (stays invisible while you type): ")
    srv = Server(a, pw)
    try:
        srv.connect().close()
    except Error as err:
        sys.exit({1045: "The password is not right.", 1049: f"The database {a.database} does not exist.", 2003: "MySQL is not running. Start MySQL80 in services.msc."}.get(err.errno, str(err)))
    bad = 0
    if a.command == "upgrade":
        upgrade(srv)
        bad = tests(srv)
    else:
        bad = {"test": tests, "measure": measure, "validate": validate, "backup": backup}[a.command](srv)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
