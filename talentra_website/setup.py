#!/usr/bin/env python3
"""One-time setup for the Talentra website. Run it with setup_website.bat, or:

    python setup.py --database talentra

It logs in as the MySQL root user (hidden prompt) and
  1. makes the MySQL user talentra_app, which may only do what the website needs,
  2. adds the Hindi and Telugu labels to the table ui_translation,
  3. gives one good sample account for every role a demo password,
  4. if you agree, moves the closing dates of old sample jobs and gigs into the future.
It can be run again at any time. No password is written to a file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import json
import os
import re
import sys
from pathlib import Path

try:
    import mysql.connector
except ImportError:
    print(f'One package is missing. Install it with this command, then start again:\n\n  "{sys.executable}" -m pip install mysql-connector-python')
    sys.exit(1)

from talentra_web.auth import hash_password
from talentra_web.db import explain_error
from talentra_web.words import WORDS

HERE = Path(__file__).resolve().parent
APP = "talentra_app"

# Rows that the website adds but can never change or delete: logs, ledgers and histories.
ADD_ONLY = ["audit_event", "login_attempt", "wallet_ledger", "credit_consumption", "application_status_history", "profile_view_history", "profile_download_history", "candidate_job_activity",
            "candidate_assessment", "payment_order", "invoice", "user_role", "organisation_location", "questionnaire", "questionnaire_question", "outreach_batch", "outreach_recipient", "gig_rating", "notification"]
ADD_CHANGE = ["user_account", "credential", "user_preference", "consent_record", "registered_device", "user_session", "organisation", "organisation_identifier", "organisation_user", "recruiter_mapping",
              "subscription_licence", "subscription_period", "licence_seat", "wallet", "candidate_profile", "candidate_contact", "resume_version", "job_requirement", "job_application", "interview", "job_offer", "employer_shortlist", "job_alert_preference",
              "sourcing_request", "sourcing_shortlist", "gig_worker_profile", "gig_request", "gig_application", "gig_assignment", "notification_delivery", "support_ticket"]
ADD_REMOVE = ["candidate_accomplishment", "candidate_experience_skill", "candidate_skill", "candidate_language", "candidate_education", "candidate_experience", "candidate_project", "job_skill", "gig_service", "gig_availability", "gig_worker_list", "block_list"]
LATER = ("candidate_accomplishment", "candidate_experience_skill")
CHANGE_ONLY = ["city", "job_role", "skill", "industry", "qualification"]


def grants(cur, host, db, password):
    who = f"'{APP}'@'{host}'"
    cur.execute(f"CREATE USER IF NOT EXISTS {who} IDENTIFIED BY %s", (password,))
    cur.execute(f"ALTER USER {who} IDENTIFIED BY %s", (password,))
    cur.execute(f"GRANT SELECT ON `{db}`.* TO {who}")
    for right, tables in (("INSERT", ADD_ONLY), ("INSERT, UPDATE", ADD_CHANGE), ("INSERT, DELETE", ADD_REMOVE), ("UPDATE", CHANGE_ONLY)):
        for t in tables:
            if t in LATER and not first(cur, "SELECT 1 FROM information_schema.tables WHERE table_schema=%s AND table_name=%s", (db, t)):
                continue                        # comes with UPGRADE_DATABASE.bat, which gives this right itself
            cur.execute(f"GRANT {right} ON `{db}`.`{t}` TO {who}")


def labels(cur):
    cur.execute("SELECT language_code, id FROM language")
    ids = dict(cur.fetchall())
    n = 0
    for en, hi, te in WORDS:
        key = "web." + re.sub(r"[^a-z0-9]+", "_", en.lower().replace("…", " more")).strip("_")[:170]
        for code, value in (("en", en), ("hi", hi), ("te", te)):
            if code in ids:
                cur.execute("INSERT INTO ui_translation (translation_key,language_id,translated_text) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE translated_text=VALUES(translated_text)", (key, ids[code], value))
                n += 1
    return n


LATIN = "u.display_name REGEXP '^[A-Za-z][A-Za-z .-]+$' AND u.account_status='active' AND u.deleted_at IS NULL"
ROLE = "u.id IN (SELECT ur.user_account_id FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ar.role_code='{}')"


def first(cur, sql, args=()):
    cur.execute(sql, args)
    r = cur.fetchall()
    return r[0] if r else None


def pick(cur):
    """One sample account for every role, chosen so that its pages have something to show. The same data gives the same accounts."""
    out = []

    def add(role, about, row):
        if row:
            out.append((role, about, row[0]))
    add("Super Admin", "every page and every record", first(cur, f"SELECT u.id FROM user_account u WHERE {ROLE.format('super_admin')} AND {LATIN} ORDER BY u.id LIMIT 1"))
    add("Admin", "checks companies, users, tickets", first(cur, f"SELECT u.id FROM user_account u WHERE {ROLE.format('admin')} AND {LATIN} ORDER BY u.id LIMIT 1"))
    org = first(cur, "SELECT o.id, (SELECT COUNT(*) FROM job_requirement j JOIN job_application a ON a.job_requirement_id=j.id WHERE j.organisation_id=o.id AND j.job_status='open') n FROM organisation o WHERE o.verification_status='verified' "
                "AND o.account_status='active' AND o.organisation_type='employer' AND EXISTS (SELECT 1 FROM subscription_licence l WHERE l.organisation_id=o.id AND l.licence_status='active') "
                f"AND EXISTS (SELECT 1 FROM organisation_user m JOIN user_account u ON u.id=m.user_account_id WHERE m.organisation_id=o.id AND m.is_account_admin AND m.valid_to IS NULL AND {LATIN}) "
                f"AND EXISTS (SELECT 1 FROM organisation_user m JOIN user_account u ON u.id=m.user_account_id WHERE m.organisation_id=o.id AND m.membership_role='recruiter' AND m.valid_to IS NULL AND {LATIN}) ORDER BY n DESC, o.id LIMIT 1")
    if org:
        member = f"SELECT u.id FROM organisation_user m JOIN user_account u ON u.id=m.user_account_id WHERE m.organisation_id=%s AND m.valid_to IS NULL AND {LATIN} AND "
        add("Employer and Account Admin", "posts jobs, manages the team and the wallet", first(cur, member + "m.is_account_admin ORDER BY u.id LIMIT 1", (org[0],)))
        add("Recruiter", "same company as the employer", first(cur, member + "m.membership_role='recruiter' ORDER BY u.id LIMIT 1", (org[0],)))
    add("Candidate", "has applied for jobs", first(cur, f"SELECT u.id FROM candidate_profile c JOIN user_account u ON u.id=c.user_account_id WHERE c.id<=20000 AND c.deleted_at IS NULL AND c.profile_visibility='public' AND {LATIN} "
                                                        "ORDER BY EXISTS(SELECT 1 FROM job_application a JOIN job_offer f ON f.job_application_id=a.id WHERE a.candidate_profile_id=c.id AND f.offer_status='issued' AND a.application_status='offered' AND f.expires_at>UTC_TIMESTAMP()) DESC, "
                                                        "(SELECT COUNT(*) FROM job_application a WHERE a.candidate_profile_id=c.id) DESC, c.completion_score DESC, c.id LIMIT 1"))
    add("Gig worker", "a separate gig profile", first(cur, f"SELECT u.id FROM gig_worker_profile w JOIN user_account u ON u.id=w.user_account_id WHERE w.is_active AND {LATIN} "
                                                      "ORDER BY (SELECT COUNT(*) FROM gig_application a JOIN gig_assignment s ON s.gig_application_id=a.id WHERE a.gig_worker_profile_id=w.id) DESC, w.id LIMIT 1"))
    add("Consultant", "finds people for companies", first(cur, f"SELECT u.id FROM user_account u WHERE {ROLE.format('consultant')} AND {LATIN} "
                                                          "ORDER BY (SELECT COUNT(*) FROM sourcing_request r JOIN job_requirement j ON j.id=r.job_requirement_id WHERE r.consultant_user_id=u.id AND r.request_status='accepted' AND j.job_status='open' AND j.consultant_open) DESC, u.id LIMIT 1"))
    add("Placement Officer", "sees the students of one college", first(cur, f"SELECT u.id FROM user_account u JOIN organisation_user m ON m.user_account_id=u.id AND m.valid_to IS NULL WHERE {ROLE.format('placement_officer')} AND {LATIN} ORDER BY u.id LIMIT 1"))
    return out


def demo(cur, db, password):
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)
    rows = []
    for role, about, uid in pick(cur):
        cur.execute("UPDATE credential SET password_hash=%s, password_changed_at=%s, mfa_enabled=FALSE, is_active=TRUE WHERE user_account_id=%s", (hash_password(password), now, uid))
        cur.execute("UPDATE user_session SET ended_at=GREATEST(last_activity_at,started_at) WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (uid,))
        cur.execute("UPDATE user_account SET preferred_language_id=(SELECT id FROM language WHERE language_code='en') WHERE id=%s", (uid,))
        email, name = first(cur, "SELECT email, display_name FROM user_account WHERE id=%s", (uid,))
        rows.append({"role": role, "about": f"{name}, {about}", "email": email})
        if role == "Placement Officer":           # the sample colleges and the sample students are not linked, so link a few
            college = first(cur, "SELECT o.organisation_name FROM organisation_user m JOIN organisation o ON o.id=m.organisation_id WHERE m.user_account_id=%s AND m.valid_to IS NULL LIMIT 1", (uid,))[0]
            if not first(cur, "SELECT COUNT(*) FROM candidate_education WHERE institution_name=%s", (college,))[0]:
                q = first(cur, "SELECT id FROM qualification WHERE is_active ORDER BY id LIMIT 1")[0]
                cur.execute("SELECT c.id FROM candidate_profile c JOIN user_preference p ON p.user_account_id=c.user_account_id WHERE c.profile_visibility='public' AND c.total_experience_months<=12 AND c.deleted_at IS NULL "
                            "AND JSON_EXTRACT(p.privacy_settings,'$.searchable')=CAST('true' AS JSON) ORDER BY c.id LIMIT 15")
                for (cid,) in cur.fetchall():
                    cur.execute("INSERT INTO candidate_education (candidate_profile_id,qualification_id,institution_name,field_of_study,start_date,end_date) VALUES (%s,%s,%s,'Computer Science','2022-07-01','2026-05-31')", (cid, q, college))
    f = HERE / ".demo.json"
    try:
        saved = json.loads(f.read_text("utf-8"))
    except (OSError, ValueError):
        saved = {}
    saved[db] = rows
    f.write_text(json.dumps(saved, ensure_ascii=False, indent=1), "utf-8")
    return rows


def freshen(cur):
    """Sample jobs that are open but past their closing date get a new one, 30 to 120 days from today. The same for open gigs."""
    cur.execute("UPDATE job_requirement SET closing_date=DATE_ADD(UTC_DATE(), INTERVAL 30+MOD(id,91) DAY) WHERE job_status='open' AND closing_date<UTC_DATE()")
    j = cur.rowcount
    cur.execute("UPDATE gig_request g SET g.ends_at=TIMESTAMP(DATE_ADD(UTC_DATE(), INTERVAL 7+MOD(g.id,54)+DATEDIFF(g.ends_at,g.starts_at) DAY), TIME(g.ends_at)), "
                "g.starts_at=TIMESTAMP(DATE_ADD(UTC_DATE(), INTERVAL 7+MOD(g.id,54) DAY), TIME(g.starts_at)) WHERE g.gig_status='open' AND g.ends_at<UTC_TIMESTAMP()")
    return j, cur.rowcount


def main():
    ap = argparse.ArgumentParser(description="Prepare MySQL for the Talentra website.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--db-port", type=int, default=3306)
    ap.add_argument("--admin", default="root", help="MySQL user that may create users (default root)")
    ap.add_argument("--database", default="talentra", help="talentra or talentra_smoke")
    ap.add_argument("--app-host", default="localhost", help="where the website connects from (default localhost)")
    ap.add_argument("--demo-password", default="TalentraDemo2026", help="password of the demo accounts")
    ap.add_argument("--fresh-dates", choices=("ask", "yes", "no"), default="ask")
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    if not re.fullmatch(r"\w{1,64}", a.database) or not re.fullmatch(r"[\w.%:-]{1,255}", a.app_host):
        sys.exit("The database name or host is not valid.")
    if len(a.demo_password) < 10:
        sys.exit("The demo password needs at least 10 characters.")
    root = os.environ.get("TALENTRA_ADMIN_PASSWORD")
    if root is None:
        root = getpass.getpass(f"Password of the MySQL user {a.admin} (stays invisible while you type): ")
    try:
        con = mysql.connector.connect(host=a.host, port=a.db_port, user=a.admin, password=root, database=a.database, charset="utf8mb4", collation="utf8mb4_0900_ai_ci")
        cur = con.cursor()
        cur.execute("SET time_zone='+00:00'")
        cur.execute("SELECT COUNT(*) FROM (SELECT 1 FROM user_account LIMIT 1) x")
        if not cur.fetchone()[0]:
            sys.exit(f"\nThe database {a.database} has no data yet. Run the generator first (see RUN_STEPS.md), then start this setup again.")
        app = os.environ.get("TALENTRA_DB_PASSWORD")
        while app is None:
            app = getpass.getpass(f"\nChoose a password for the new MySQL user {APP} (at least 8 characters): ")
            if len(app) < 8:
                print("Too short.")
                app = None
            elif getpass.getpass("Type it again: ") != app:
                print("The two are not the same.")
                app = None
        grants(cur, a.app_host, a.database, app)
        print(f"\n1. The MySQL user {APP} is ready.")
        print(f"2. {labels(cur)} labels in English, Hindi and Telugu are in ui_translation.")
        rows = demo(cur, a.database, a.demo_password)
        con.commit()
        print(f"3. Demo accounts. The password of all of them is  {a.demo_password}\n")
        for r in rows:
            print(f"   {r['role']:<27} {r['email']:<44} {r['about']}")
        cur.execute("SELECT COUNT(*), COALESCE(SUM(closing_date<UTC_DATE()),0) FROM job_requirement WHERE job_status='open'")
        n, old = cur.fetchone()
        yes = a.fresh_dates == "yes"
        if old and a.fresh_dates == "ask":
            print(f"\n4. {int(old):,} of {n:,} open sample jobs are past their closing date, so nobody can apply for them.")
            yes = input("   Give them (and old open gigs) new dates in the coming months? Type y or n: ").strip().lower().startswith("y")
        if yes:
            j, g = freshen(cur)
            con.commit()
            print(f"   {j:,} jobs and {g:,} gigs have new dates.")
        elif old:
            print("   The dates stay as they are.")
    except mysql.connector.Error as err:
        print("\n" + {1045: f"The password of the MySQL user {a.admin} is not right. Start the setup again and type it once more.", 1819: "MySQL wants a stronger password: use capital and small letters, a number and a sign, such as ! or #.",
                      1227: f"The MySQL user {a.admin} may not create users. Use root."}.get(err.errno, explain_error(err)))
        sys.exit(1)
    print(f"\nDone. Now start the website:  start_website.bat {a.database}")


if __name__ == "__main__":
    main()
