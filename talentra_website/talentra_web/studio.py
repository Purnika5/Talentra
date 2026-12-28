"""Data studio: overview, stakeholder KPIs, SQL workspace, table explorer, 3D schema, hiring simulator and performance.

Only admins can open it. Everything here reads; nothing changes the business data. Heavy KPIs are worked out in the
background with the other averages (see averages.py) and saved in .cache/.
"""
from __future__ import annotations

import math
import random
import re
import threading
import time

from . import insight
from .core import Bad, NotFound, route, whole
from .db import Error, explain_error, known, now

STAFF = "audit.read"

# The sections of the schema file.
MODULES = [
    ("Master data", "country state city language skill qualification industry job_role employment_type work_type ui_translation reference_code reference_code_translation"),
    ("Identity and access", "user_account credential access_role permission user_role role_permission consent_record audit_event system_error_log identity_verification retention_rule feature_flag"),
    ("Organisations", "organisation organisation_identifier organisation_location organisation_user recruiter_mapping organisation_detail"),
    ("Candidates", "candidate_profile candidate_contact candidate_education candidate_experience candidate_skill candidate_language candidate_project resume_template resume_version assessment candidate_assessment course_enrolment candidate_career_preference candidate_preferred_city candidate_certification candidate_activity_log candidate_accomplishment candidate_experience_skill"),
    ("Hiring", "job_requirement job_skill job_position questionnaire questionnaire_question job_application application_status_history interview job_offer employer_shortlist employer_shortlist_history candidate_job_activity application_answer"),
    ("Sourcing", "block_list sourcing_request sourcing_shortlist outreach_batch outreach_recipient"),
    ("Gig marketplace", "gig_worker_profile gig_service gig_availability gig_request gig_application gig_assignment gig_earning_reconciliation gig_worker_list gig_rating"),
    ("Licences and devices", "subscription_plan plan_entitlement subscription_licence licence_seat registered_device user_session login_attempt"),
    ("Payments and wallet", "subscription_period payment_order invoice payment_refund wallet wallet_ledger credit_consumption profile_download_history profile_view_history"),
    ("Messages and support", "user_preference job_alert_preference notification notification_delivery community_post community_reaction support_ticket faq referral_event"),
    ("Integrations", "external_event external_reference company_data_reference social_share_event"),
    ("Analytics", "dim_date dim_job dim_organisation dim_candidate fact_application fact_gig agg_application_month agg_organisation_month agg_gig_month agg_job_trend_month agg_kpi_day"),
]
MODULE_OF = {t: m for m, names in MODULES for t in names.split()}
# Password hashes, session and device tokens, contact details and identity numbers are never shown, not even to admins.
PRIVATE = {"credential", "user_session", "registered_device", "candidate_contact", "organisation_identifier", "identity_verification"}


# ---------------------------------------------------------------- KPIs: (group, name, unit, what it means, SQL that returns one value)
def _kpi(group, name, unit, about, sql):
    return {"group": group, "name": name, "unit": unit, "about": about, "sql": sql}


_REACHED = "SELECT 100*COUNT(DISTINCT IF(new_status='{a}',job_application_id,NULL))/NULLIF(COUNT(DISTINCT IF(new_status='{b}',job_application_id,NULL)),0) v\nFROM application_status_history"
KPIS = [
    _kpi("Candidates", "Profile completeness", "%", "Average completion score of the profiles that are not deleted.",
         "SELECT AVG(completion_score) v\nFROM candidate_profile\nWHERE deleted_at IS NULL"),
    _kpi("Candidates", "Applications that reach the shortlist", "%", "Applications that were ever shortlisted, out of all applications.", _REACHED.format(a="shortlisted", b="applied")),
    _kpi("Candidates", "Wait for the first answer", "days", "Average time from applying until the company first moves the application.",
         "SELECT AVG(TIMESTAMPDIFF(HOUR,a.applied_at,h.changed_at))/24 v\nFROM application_status_history h\nJOIN job_application a ON a.id=h.job_application_id\nWHERE h.old_status='applied' AND h.new_status<>'withdrawn'"),
    _kpi("Candidates", "Applications withdrawn", "%", "Applications that the candidate took back.",
         "SELECT 100*SUM(application_status='withdrawn')/COUNT(*) v\nFROM job_application"),

    _kpi("Employers and recruiters", "Applications for each job", "", "All applications divided by the jobs that are not drafts.",
         "SELECT (SELECT COUNT(*) FROM job_application)/NULLIF(COUNT(*),0) v\nFROM job_requirement\nWHERE job_status<>'draft' AND deleted_at IS NULL"),
    _kpi("Employers and recruiters", "Time to hire", "days", "Average time from applying to joining.",
         "SELECT AVG(TIMESTAMPDIFF(HOUR,a.applied_at,h.changed_at))/24 v\nFROM application_status_history h\nJOIN job_application a ON a.id=h.job_application_id\nWHERE h.new_status='joined'"),
    _kpi("Employers and recruiters", "Offers accepted", "%", "Accepted offers, out of the offers that were accepted, declined or expired. Open offers are left out.",
         "SELECT 100*SUM(offer_status='accepted')/NULLIF(SUM(offer_status IN ('accepted','declined','expired')),0) v\nFROM job_offer"),
    _kpi("Employers and recruiters", "Interviews missed", "%", "Candidates who did not come, out of the interviews that were due.",
         "SELECT 100*SUM(interview_status='no_show')/NULLIF(SUM(interview_status IN ('completed','no_show')),0) v\nFROM interview"),
    _kpi("Employers and recruiters", "Jobs filled", "%", "Jobs with the status filled, out of the jobs that are not drafts.",
         "SELECT 100*SUM(job_status='filled')/COUNT(*) v\nFROM job_requirement\nWHERE job_status<>'draft' AND deleted_at IS NULL"),

    _kpi("Consultants", "Requests accepted", "%", "Sourcing requests that were accepted, out of all requests.",
         "SELECT 100*SUM(request_status='accepted')/COUNT(*) v\nFROM sourcing_request"),
    _kpi("Consultants", "Proposed people taken", "%", "Proposed candidates that the company accepted, out of the ones it answered.",
         "SELECT 100*SUM(shortlist_status='accepted_by_employer')/NULLIF(SUM(shortlist_status IN ('accepted_by_employer','rejected_by_employer')),0) v\nFROM sourcing_shortlist"),
    _kpi("Consultants", "Hires from consultants", "%", "Applications that came through a consultant and ended with a new job.",
         "SELECT 100*SUM(application_status='joined')/COUNT(*) v\nFROM job_application\nWHERE source_code='consultant'"),

    _kpi("Gig marketplace", "Gigs that found a worker", "%", "Gig requests with an accepted worker, out of all requests.",
         "SELECT 100*COUNT(DISTINCT a.gig_request_id)/NULLIF((SELECT COUNT(*) FROM gig_request),0) v\nFROM gig_assignment s\nJOIN gig_application a ON a.id=s.gig_application_id"),
    _kpi("Gig marketplace", "Gig work finished", "%", "Assignments that are completed, out of all assignments.",
         "SELECT 100*SUM(assignment_status='completed')/COUNT(*) v\nFROM gig_assignment"),
    _kpi("Gig marketplace", "Rating of gig workers", "of 5", "Average of all ratings.", "SELECT AVG(rating) v\nFROM gig_rating"),

    _kpi("Colleges", "Campus applications", "", "Applications that came through a campus drive.", "SELECT COUNT(*) v\nFROM job_application\nWHERE source_code='campus'"),
    _kpi("Colleges", "Campus applications that end with a job", "%", "Campus applications with the status joined.",
         "SELECT 100*SUM(application_status='joined')/COUNT(*) v\nFROM job_application\nWHERE source_code='campus'"),

    _kpi("Finance", "Money received", "INR", "All paid orders in rupees, before refunds.", "SELECT SUM(amount) v\nFROM payment_order\nWHERE payment_status='paid' AND currency_code='INR'"),
    _kpi("Finance", "Payments that succeed", "%", "Paid orders, out of paid and failed orders.",
         "SELECT 100*SUM(payment_status='paid')/NULLIF(SUM(payment_status IN ('paid','failed')),0) v\nFROM payment_order"),
    _kpi("Finance", "Subscriptions running today", "", "Subscription periods that are active and have not ended.",
         "SELECT COUNT(*) v\nFROM subscription_period\nWHERE subscription_status='active' AND starts_at<=UTC_TIMESTAMP() AND ends_at>UTC_TIMESTAMP()"),

    _kpi("Platform team", "Companies verified", "%", "Verified companies, out of all companies that are not deleted.",
         "SELECT 100*SUM(verification_status='verified')/COUNT(*) v\nFROM organisation\nWHERE deleted_at IS NULL"),
    _kpi("Platform team", "Logins that fail", "%", "Refused logins, out of all attempts.", "SELECT 100*SUM(NOT success)/COUNT(*) v\nFROM login_attempt"),
    _kpi("Platform team", "Messages that arrive", "%", "Delivered or read, out of the messages that are no longer in the queue.",
         "SELECT 100*SUM(delivery_status IN ('delivered','read'))/NULLIF(SUM(delivery_status<>'queued'),0) v\nFROM notification_delivery"),
    _kpi("Platform team", "Time to answer a ticket", "days", "Average time from opening a support ticket to its answer.",
         "SELECT AVG(TIMESTAMPDIFF(HOUR,created_at,resolved_at))/24 v\nFROM support_ticket\nWHERE resolved_at>=created_at"),
]
SOURCE_SQL = ("SELECT source_code source, COUNT(*) applications, SUM(application_status IN ('shortlisted','interview','offered','joined')) shortlisted_or_further, SUM(application_status='joined') joined\n"
              "FROM job_application\nGROUP BY source_code\nORDER BY applications DESC")


# One value for each month: (name, unit, what it means, SQL with the columns month and v, table it needs, whether a month without rows means zero)
TRENDS = [
    ("Applications", "", "Applications sent in the month, from the daily summary table.", "SELECT month_key month, SUM(application_count) v\nFROM agg_application_month\nGROUP BY month\nORDER BY month", "agg_application_month", True),
    ("People hired", "", "Applications that reached the step Joined in the month.", "SELECT DATE_FORMAT(changed_at,'%Y%m') month, COUNT(DISTINCT job_application_id) v\nFROM application_status_history\nWHERE new_status='joined'\nGROUP BY month\nORDER BY month", None, True),
    ("Time to hire", "days", "Average time from applying to joining, for the people who joined in the month.", "SELECT DATE_FORMAT(h.changed_at,'%Y%m') month, AVG(TIMESTAMPDIFF(HOUR,a.applied_at,h.changed_at))/24 v\nFROM application_status_history h\nJOIN job_application a ON a.id=h.job_application_id\nWHERE h.new_status='joined'\nGROUP BY month\nORDER BY month", None, False),
    ("New jobs", "", "Jobs published in the month.", "SELECT DATE_FORMAT(published_at,'%Y%m') month, COUNT(*) v\nFROM job_requirement\nWHERE published_at IS NOT NULL AND deleted_at IS NULL\nGROUP BY month\nORDER BY month", None, True),
    ("Gigs finished", "", "Gigs completed in the month, from the daily summary table.", "SELECT month_key month, SUM(gig_count) v\nFROM agg_gig_month\nGROUP BY month\nORDER BY month", "agg_gig_month", True),
    ("Money received", "INR", "Paid orders in rupees, before refunds, by the month of payment.", "SELECT DATE_FORMAT(paid_at,'%Y%m') month, SUM(amount) v\nFROM payment_order\nWHERE payment_status='paid' AND currency_code='INR'\nGROUP BY month\nORDER BY month", None, True),
]


def trends(db, months=12):
    """The last months of each trend, the current one included."""
    today, keys = now(), []
    for back in range(months - 1, -1, -1):
        n = today.year * 12 + today.month - 1 - back
        keys.append(f"{n // 12}{n % 12 + 1:02d}")
    out = []
    for name, unit, about, sql, table, zero in TRENDS:
        if table and not known(db, table):
            continue
        got = {str(r["month"]): r["v"] for r in db.rows(sql)}
        out.append({"name": name, "unit": unit, "about": about, "sql": sql, "points": [[k, got.get(k, 0 if zero else None)] for k in keys]})
    return out


def work_out(db):
    """Runs in the background. The values are in the order of KPIS."""
    return {"trends": trends(db), "values": [db.value(k["sql"]) for k in KPIS], "sources": db.rows(SOURCE_SQL), "at": time.time()}


@route("kpis", perm=STAFF)
def kpis(me, q, db):
    d = insight.AVERAGES.data.get("kpis")
    return {"ready": bool(d), "at": d and d["at"], "state": insight.AVERAGES.state(), "sources": d["sources"] if d else [], "source_sql": SOURCE_SQL, "trends": d.get("trends", []) if d else [],
            "rows": [{**k, "value": d["values"][i] if d else None} for i, k in enumerate(KPIS)]}


# ---------------------------------------------------------------- the structure of the database
_known, _guard = {}, threading.Lock()


def structure(db):
    """Tables, columns and links from information_schema. Row numbers are counted for small tables and MySQL's estimate for large ones."""
    with _guard:
        if _known.get("name") == db.name and time.time() - _known["at"] < 300:
            return _known["data"]
        _, sizes, _ = db.read_only("SELECT table_name, COALESCE(table_rows,0), COALESCE(data_length+index_length,0) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE'", 1000)
        _, cols, _ = db.read_only("SELECT table_name, column_name, column_type, is_nullable, column_key FROM information_schema.columns WHERE table_schema=DATABASE() ORDER BY table_name, ordinal_position", 20000)
        _, refs, _ = db.read_only("SELECT table_name, column_name, referenced_table_name, referenced_column_name FROM information_schema.key_column_usage "
                                  "WHERE table_schema=DATABASE() AND referenced_table_name IS NOT NULL ORDER BY table_name, ordinal_position", 5000)
        tables = {n: {"name": n, "module": MODULE_OF.get(n, "Other"), "rows": int(r), "exact": False, "bytes": int(b), "private": n in PRIVATE, "columns": []} for n, r, b in sizes}
        small = [n for n, t in tables.items() if t["rows"] < 50_000]
        if small:
            _, counts, _ = db.read_only(" UNION ALL ".join(f"SELECT '{n}', COUNT(*) FROM `{n}`" for n in small), 1000)
            for n, c in counts:
                tables[n].update(rows=c, exact=True)
        for t, c, kind, null, key in cols:
            if t in tables:
                tables[t]["columns"].append({"name": c, "type": kind, "null": null == "YES", "key": key})
        links = [{"from": a, "column": b, "to": c, "ref": d} for a, b, c, d in refs]
        data = {"tables": sorted(tables.values(), key=lambda t: t["name"]), "links": links, "modules": [m for m, _ in MODULES] + (["Other"] if any(t["module"] == "Other" for t in tables.values()) else [])}
        _known.update(name=db.name, at=time.time(), data=data)
        return data


@route("schema-map", perm=STAFF)
def schema_map(me, q, db):
    s = structure(db)
    return {"modules": s["modules"], "links": s["links"], "tables": [{**{k: t[k] for k in ("name", "module", "rows", "exact", "bytes", "private")}, "columns": len(t["columns"])} for t in s["tables"]]}


@route("table-view", perm=STAFF)
def table_view(me, q, db):
    s, name = structure(db), q.get("name")
    t = next((t for t in s["tables"] if t["name"] == name), None)         # only names that exist get into the SQL below
    if not t:
        raise NotFound("There is no table with that name.")
    heads, rows = [], []
    if not t["private"]:
        heads, rows, _ = db.read_only(f"SELECT * FROM `{t['name']}` LIMIT 8", 8)
    return {**t, "out": [x for x in s["links"] if x["from"] == name], "in": [x for x in s["links"] if x["to"] == name], "heads": heads, "sample": rows}


# ---------------------------------------------------------------- SQL workspace
ROWS_SHOWN = 500


def plain_words(sql):
    """The statement without its texts and comments, so that the rules look at the words MySQL will act on."""
    out, i, n = [], 0, len(sql)
    while i < n:
        c, two = sql[i], sql[i:i + 2]
        if two == "/*":
            if sql[i + 2:i + 3] in ("!", "+"):
                raise Bad("Comments that start with /*! or /*+ are not allowed here.", field="sql")
            j = sql.find("*/", i + 2)
            if j < 0:
                raise Bad("A comment is not closed.", field="sql")
            out.append(" ")
            i = j + 2
        elif c == "#" or (two == "--" and (i + 2 == n or sql[i + 2] <= " ")):
            j = sql.find("\n", i)
            i = n if j < 0 else j
        elif c in "'\"":
            j = i + 1
            while j < n and sql[j] != c:
                j += 2 if sql[j] == "\\" else 1
            if j >= n:
                raise Bad("A text is not closed. Check the quotes.", field="sql")
            out.append(" '' ")
            i = j + 1
        elif c == "`":
            j = sql.find("`", i + 1)
            if j < 0:
                raise Bad("A name is not closed. Check the ` signs.", field="sql")
            out.append(" " + sql[i + 1:j] + " ")
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def check_sql(sql):
    if not isinstance(sql, str) or not sql.strip():
        raise Bad("Write a query first.", field="sql")
    if len(sql) > 20_000 or "\x00" in sql:
        raise Bad("This query is too long.", field="sql")
    bare = plain_words(sql).strip()
    if bare.endswith(";"):
        bare = bare[:-1].rstrip()
        sql = sql.strip()
        if not sql.endswith(";"):                       # something such as a comment stands after the semicolon
            raise Bad("Leave out what stands after the last semicolon.", field="sql")
        sql = sql[:-1]
    if ";" in bare:
        raise Bad("Run one query at a time.", field="sql")
    found = re.findall(r"[a-z_0-9$\u0080-\uffff]+", bare.lower())
    first = found[0] if found else ""
    if first not in ("select", "with", "explain", "describe", "desc", "show") or (first == "show" and found[1:2] not in (["tables"], ["columns"], ["index"], ["create"])):
        raise Bad("Only queries that read are allowed: SELECT, WITH, EXPLAIN, DESCRIBE and SHOW TABLES.", field="sql")
    has, line = set(found), " ".join(found)
    if has & {"into", "sleep", "benchmark", "get_lock", "release_lock", "load_file"} or re.search(r"\bfor (update|share)\b|\block in share\b", line):
        raise Bad("INTO, locks, SLEEP and BENCHMARK are not allowed here.", field="sql")
    hidden = sorted(has & (PRIVATE | {"mysql", "performance_schema", "sys", "processlist"}))
    if hidden:
        raise Bad(f"{hidden[0]} holds private data and cannot be read here.", field="sql", keep=True)
    return sql


@route("sql-run", perm=STAFF, write=True)
def sql_run(me, q, tx):
    """Runs on its own connection, in a read-only transaction, for at most 10 seconds. Every query is written to the audit trail."""
    db, sql = insight.AVERAGES.db, q.get("sql")
    try:
        sql = check_sql(sql)
    except Bad as err:
        err.keep = True
        tx.audit("sql_workspace.query", "database", None, "rejected", sql=str(sql)[:2000])
        raise
    tx.audit("sql_workspace.query", "database", None, sql=sql[:2000])
    start = time.perf_counter()
    try:
        heads, rows, more = db.read_only(sql, ROWS_SHOWN)
    except Error as err:
        if err.errno in (3024, 1317):
            raise Bad("This query took more than 10 seconds, so it was stopped. Add a WHERE or a smaller range.", field="sql", keep=True) from None
        text = explain_error(err) if err.errno in (2003, 2013, 1205) else f"MySQL says: {err.msg} (error {err.errno})"
        raise Bad(text, field="sql", keep=True) from None
    return {"heads": heads, "rows": rows, "more": more, "ms": round((time.perf_counter() - start) * 1000, 1)}


# ---------------------------------------------------------------- hiring simulator
STEPS = ("applied", "screening", "shortlisted", "interview", "offered", "joined")


@route("simulator", perm=STAFF)
def simulator(me, q, db):
    """What really happened to the applications for one kind of job. The page does the 'what if' part."""
    role = whole(q, "role", "Job", required=False)

    def history(where, args):
        got = {r["s"]: r for r in db.rows("SELECT h.new_status s, COUNT(DISTINCT h.job_application_id) n, AVG(TIMESTAMPDIFF(HOUR,a.applied_at,h.changed_at))/24 days FROM application_status_history h "
                                          f"JOIN job_application a ON a.id=h.job_application_id JOIN job_requirement j ON j.id=a.job_requirement_id WHERE {where} GROUP BY h.new_status", args)}
        jobs = db.row(f"SELECT COUNT(*) n, AVG(j.positions_count) openings FROM job_requirement j WHERE {where} AND j.job_status<>'draft' AND j.deleted_at IS NULL", args)
        return {"steps": [{"step": s, "n": got.get(s, {}).get("n", 0), "days": got.get(s, {}).get("days")} for s in STEPS], "jobs": jobs["n"], "openings": jobs["openings"]}

    d = history("j.job_role_id=%s", (role,)) if role else _all_history(history)
    few = bool(role) and d["steps"][-1]["n"] < 5                             # too few hires to learn from
    if few:
        d = {**_all_history(history)}
    return {**d, "few": few, "role": role}


_past = {}


def _all_history(history):
    if not _past or time.time() - _past["at"] > 600:
        _past.update(at=time.time(), data=history("1=1", ()))
    return dict(_past["data"])


# ---------------------------------------------------------------- performance
# (name, why it matters, SQL, where its example values come from)
QUERIES = [
    ("Log in by email", "Every login", "SELECT id, account_status FROM user_account WHERE email=%s", "SELECT email FROM user_account WHERE id>=%s ORDER BY id LIMIT 1", "user_account"),
    ("Jobs for one role and city", "Job search", "SELECT id, job_title, min_salary, max_salary FROM job_requirement WHERE job_role_id=%s AND city_id=%s AND job_status='open' AND publish_state='published' ORDER BY published_at DESC LIMIT 20",
     "SELECT job_role_id, city_id FROM job_requirement WHERE id>=%s AND job_role_id IS NOT NULL AND city_id IS NOT NULL ORDER BY id LIMIT 1", "job_requirement"),
    ("Newest open jobs", "Job list", "SELECT id, job_title, published_at FROM job_requirement WHERE job_status='open' AND publish_state='published' ORDER BY published_at DESC LIMIT 20", None, None),
    ("Applicants of a job", "Recruiter's list", "SELECT a.id, a.application_status, c.headline FROM job_application a JOIN candidate_profile c ON c.id=a.candidate_profile_id WHERE a.job_requirement_id=%s AND a.application_status='applied' LIMIT 100",
     "SELECT job_requirement_id FROM job_application WHERE id>=%s ORDER BY id LIMIT 1", "job_application"),
    ("My applications", "Candidate's list", "SELECT a.id, j.job_title, a.application_status FROM job_application a JOIN job_requirement j ON j.id=a.job_requirement_id WHERE a.candidate_profile_id=%s ORDER BY a.applied_at DESC LIMIT 100",
     "SELECT candidate_profile_id FROM job_application WHERE id>=%s ORDER BY id LIMIT 1", "job_application"),
    ("History of one application", "Status page", "SELECT new_status, changed_at FROM application_status_history WHERE job_application_id=%s ORDER BY changed_at", "SELECT id FROM job_application WHERE id>=%s ORDER BY id LIMIT 1", "job_application"),
    ("Candidates with one skill", "Candidate search", "SELECT c.id, c.headline FROM candidate_skill s JOIN candidate_profile c ON c.id=s.candidate_profile_id WHERE s.skill_id=%s AND c.total_experience_months>=24 AND c.deleted_at IS NULL LIMIT 20",
     "SELECT skill_id FROM candidate_skill WHERE id>=%s ORDER BY id LIMIT 1", "candidate_skill"),
    ("Devices signed in", "Device limit", "SELECT COUNT(*) FROM user_session WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", "SELECT id FROM user_account WHERE id>=%s ORDER BY id LIMIT 1", "user_account"),
    ("Balance of a wallet", "Every purchase", "SELECT SUM(IF(entry_type='debit',-amount,amount)) FROM wallet_ledger WHERE wallet_id=%s", "SELECT id FROM wallet WHERE id>=%s ORDER BY id LIMIT 1", "wallet"),
    ("My notifications", "Top of every page", "SELECT id, delivery_status, queued_at FROM notification_delivery WHERE user_account_id=%s ORDER BY queued_at DESC LIMIT 50", "SELECT user_account_id FROM notification_delivery WHERE id>=%s ORDER BY id LIMIT 1", "notification_delivery"),
    ("Open gigs", "Gig list", "SELECT id, title, starts_at FROM gig_request WHERE gig_status='open' AND starts_at>UTC_TIMESTAMP() ORDER BY starts_at LIMIT 20", None, None),
    ("Newest audit entries", "Audit trail", "SELECT id, action_code, event_time FROM audit_event ORDER BY id DESC LIMIT 50", None, None),
]


@route("performance", perm=STAFF)
def performance(me, q, db):
    return {"rows": [{"id": i, "name": n, "use": use, "sql": sql.replace("%s", "?")} for i, (n, use, sql, _, _) in enumerate(QUERIES)]}


def spot(sorted_ms, share):
    """The time that this share of the runs stayed under (nearest rank)."""
    return sorted_ms[max(0, math.ceil(share * len(sorted_ms)) - 1)]


@route("performance-run", perm=STAFF)
def performance_run(me, q, db):
    """Up to 30 runs with different example values, for at most about 6 seconds, and the plan that MySQL chose."""
    name, _, sql, pick, table = QUERIES[whole(q, "id", "Query", 0, len(QUERIES) - 1)]
    args = [()]
    if pick:
        top = db.value(f"SELECT MAX(id) FROM {table}") or 1
        args = [tuple(r.values()) for r in (db.row(pick, (random.randint(1, int(top)),)) for _ in range(10)) if r]
        if not args:
            raise Bad("There is no data for this query yet.")
    ms, plan = db.measure(sql, args, runs=30, seconds=6)
    ms.sort()
    return {"p50": round(spot(ms, .5), 2), "p95": round(spot(ms, .95), 2), "max": round(ms[-1], 2), "runs": len(ms),
            "plan": [{"table": p.get("table"), "type": p.get("type"), "key": p.get("key"), "rows": p.get("rows"), "extra": p.get("Extra")} for p in plan]}
