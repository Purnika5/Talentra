"""Jobs as everybody sees them: categories, search, one job, applying, and following an application."""
from __future__ import annotations

import datetime as dt

from . import match, tools
from .core import Bad, Forbidden, NotFound, choice, need_candidate, notify, route, text, whole
from .db import marks, now

# General staffing is blue, grey and semi-white collar work; every other role counts as professional.
GENERAL = ["Warehouse Associate", "Electrician", "Welder", "Delivery Driver", "Apprentice Technician", "Customer Support Associate", "Sales Executive"]
_role = f"(SELECT id FROM job_role WHERE role_name IN ({','.join(repr(r) for r in GENERAL)}))"
_emp = lambda *codes: f"j.employment_type_id IN (SELECT id FROM employment_type WHERE code IN ({','.join(repr(c) for c in codes)}))"

# The eight job categories of the docket. Gigs live in their own tables; the others follow from the job's own fields,
# so a job can be in more than one category, for example permanent and remote.
CATEGORIES = {
    "gig": ("Gig and project work", "Short work with a start, an end and a price", None),
    "general": ("General staffing", "Contract work in trades, delivery, warehouses, sales and support", f"{_emp('contract', 'part_time')} AND j.job_role_id IN {_role}"),
    "professional": ("Professional staffing", "Contract work in IT and office jobs", f"{_emp('contract', 'part_time')} AND j.job_role_id NOT IN {_role}"),
    "permanent": ("Permanent jobs", "Full-time jobs without an end date", _emp("full_time")),
    "apprentice": ("Apprentice", "Learn a trade while you work", _emp("apprentice")),
    "campus": ("Campus and freshers", "Internships and first jobs", f"({_emp('internship')} OR (j.min_experience_months=0 AND j.max_experience_months<=12) "
               "OR j.job_role_id IN (SELECT id FROM job_role WHERE role_name='Graduate Engineer Trainee'))"),
    "consultant": ("Consultant marketplace", "Jobs that consultants may find people for", "j.consultant_open"),
    "remote": ("Managed remote work", "Jobs you do from home", "j.work_type_id IN (SELECT id FROM work_type WHERE code='remote')"),
}
STATUS = {"applied": "Applied", "screening": "Screening", "shortlisted": "Shortlisted", "interview": "Interview", "offered": "Offered", "joined": "Joined",
          "rejected": "Not selected", "withdrawn": "Withdrawn"}
_counts = {"at": None, "data": []}


@route("categories", open_to_all=True)
def categories(me, q, db):
    if not _counts["at"] or now() - _counts["at"] > dt.timedelta(minutes=5):
        out = []
        for code, (name, about, where) in CATEGORIES.items():
            n = db.value("SELECT COUNT(*) FROM gig_request WHERE gig_status='open' AND ends_at>%s", (now(),)) if not where else \
                db.value(f"SELECT COUNT(*) {tools.OPEN_JOBS} AND {where}")
            out.append({"code": code, "name": name, "about": about, "n": n})
        _counts.update(at=now(), data=out)
    return {"categories": _counts["data"]}


@route("jobs", perm="job.search", open_to_all=True)
def search(me, q, db):
    words, cat = str(q.get("q") or "").strip()[:200], q.get("category") or ""
    if cat and not (cat in CATEGORIES and CATEGORIES[cat][2]):
        raise Bad("Choose a category from the list.")
    offset = whole(q, "offset", "Offset", 0, 100_000, required=False) or 0
    pick, sort = {}, choice(q, "sort", "an order", ("newest", "pay", "match"), required=False) or "newest"
    for key, name, label, top in (("cities", "city", "City", 2 ** 53), ("exp", "exp", "Experience", 60), ("min", "pay", "Salary", 100_000_000)):
        v = whole(q, name, label, 0, top, required=False)
        if v is not None:
            pick[key] = [v] if key == "cities" else v * 12 if key == "min" else v       # the page asks for a salary a month, the table holds a year
    if v := choice(q, "work", "a workplace", tools.WORK_LABEL, required=False):
        pick["work"] = v
    if v := q.get("emp"):
        pick["emp"] = choice(q, "emp", "a job type", {e["code"] for e in db.masters()["employment"]})
    out = tools.jobs(db, words, offset, extra=CATEGORIES[cat][2] if cat else None, pick=pick, sort=sort, rank=(lambda ids: match.for_candidate(db, me.candidate, ids)) if me.candidate else None)
    if me.candidate and words and not offset:
        with db.tx(me.id) as tx:
            tx.insert("candidate_job_activity", candidate_profile_id=me.candidate, activity_type="search", occurred_at=now(),
                      metadata={"keyword": words, "results": out["total"], "category": cat or None})
    return out


@route("job", perm="job.search", open_to_all=True)
def job(me, q, db):
    jid = whole(q, "id", "Job")
    j = db.row("SELECT j.id, j.job_title title, j.job_description about, j.job_status status, j.publish_state state, j.organisation_id org_id, o.organisation_name org, "
               "o.verification_status ver, i.industry_name industry, r.role_name role, c.name city, w.code work, e.display_name emp, j.consultant_open, j.positions_count openings, "
               "j.min_experience_months min_exp, j.max_experience_months max_exp, j.min_salary lo, j.max_salary hi, j.currency_code cur, j.published_at posted, j.closing_date closes, "
               "l.language_code lang FROM job_requirement j JOIN organisation o ON o.id=j.organisation_id LEFT JOIN industry i ON i.id=j.industry_id LEFT JOIN job_role r ON r.id=j.job_role_id "
               "LEFT JOIN city c ON c.id=j.city_id LEFT JOIN work_type w ON w.id=j.work_type_id LEFT JOIN employment_type e ON e.id=j.employment_type_id "
               "LEFT JOIN language l ON l.id=j.content_language_id WHERE j.id=%s AND j.deleted_at IS NULL", (jid,))
    mine = j and me.org_id == j["org_id"]
    # A closed job leaves the job search. The people who applied for it, or who source for it, can still open it.
    part = j and ((me.candidate and db.value("SELECT 1 FROM job_application WHERE job_requirement_id=%s AND candidate_profile_id=%s", (jid, me.candidate)))
                  or ("consultant" in me.roles and db.value("SELECT 1 FROM sourcing_request WHERE job_requirement_id=%s AND consultant_user_id=%s LIMIT 1", (jid, me.id))))
    if not j or (not mine and not me.staff and not part and j["state"] != "published"):
        raise NotFound("This job is not on Talentra.")
    j["skills"] = db.rows("SELECT s.skill_name name, k.is_mandatory must FROM job_skill k JOIN skill s ON s.id=k.skill_id WHERE k.job_requirement_id=%s ORDER BY k.is_mandatory DESC, name", (jid,))
    j["questions"] = questions(db, jid)
    j["categories"] = [CATEGORIES[c][0] for c in CATEGORIES if CATEGORIES[c][2] and db.value(f"SELECT 1 FROM job_requirement j WHERE j.id=%s AND {CATEGORIES[c][2]}", (jid,))]
    j["work"] = tools.WORK_LABEL.get(j["work"], j["work"])
    j["open"] = j["status"] == "open" and j["state"] == "published" and not (j["closes"] and j["closes"] < now().date().isoformat())
    if me.candidate:
        j["application"] = db.row("SELECT id, application_status status, applied_at FROM job_application WHERE job_requirement_id=%s AND candidate_profile_id=%s", (jid, me.candidate))
        j["saved"] = saved_state(db, me.candidate, jid)
        j["match"] = match.for_candidate(db, me.candidate, [jid]).get(jid)
        with db.tx(me.id) as tx:
            tx.insert("candidate_job_activity", candidate_profile_id=me.candidate, job_requirement_id=jid, activity_type="view_job", occurred_at=now(), metadata={"device": "web"})
    if "consultant" in me.roles:
        j["request"] = db.row("SELECT id, request_status status FROM sourcing_request WHERE job_requirement_id=%s AND consultant_user_id=%s ORDER BY id DESC LIMIT 1", (jid, me.id))
    return j


def questions(db, jid):
    import json
    rows = db.rows("SELECT k.id, k.question_text text, k.question_type type, (k.is_required AND q.is_required) must, k.options_json options FROM questionnaire q JOIN questionnaire_question k ON k.questionnaire_id=q.id "
                   "WHERE q.job_requirement_id=%s ORDER BY q.id, k.sort_order", (jid,))
    for r in rows:
        r["options"] = json.loads(r["options"]) if r["options"] else (["Yes", "No"] if r["type"] == "yes_no" else None)
    return rows


# Saving is a log of save_job and unsave_job events; the latest one counts.
def saved_state(db, cid, jid):
    return db.value("SELECT activity_type FROM candidate_job_activity WHERE candidate_profile_id=%s AND job_requirement_id=%s AND activity_type IN ('save_job','unsave_job') "
                    "ORDER BY occurred_at DESC, id DESC LIMIT 1", (cid, jid)) == "save_job"


@route("job-save", perm="job.apply", write=True)
def save(me, q, tx):
    cid, jid = need_candidate(me), whole(q, "id", "Job")
    if not tx.value("SELECT 1 FROM job_requirement WHERE id=%s AND publish_state='published' AND deleted_at IS NULL", (jid,)):
        raise NotFound("This job is not on Talentra.")
    on = not saved_state(tx, cid, jid)
    tx.insert("candidate_job_activity", candidate_profile_id=cid, job_requirement_id=jid, activity_type="save_job" if on else "unsave_job", occurred_at=now())
    return {"saved": on}


@route("apply", perm="job.apply", write=True)
def apply(me, q, tx):
    cid, jid = need_candidate(me), whole(q, "id", "Job")
    j = tx.row("SELECT j.job_title title, j.job_status st, j.publish_state state, j.closing_date closes, j.created_by_user_id owner, j.organisation_id org, o.account_status acc "
               "FROM job_requirement j JOIN organisation o ON o.id=j.organisation_id WHERE j.id=%s AND j.deleted_at IS NULL", (jid,))
    if not j or j["state"] != "published" or j["st"] != "open" or j["acc"] != "active":
        raise Bad("This job no longer takes applications.")
    if j["closes"] and j["closes"] < now().date().isoformat():
        raise Bad("The closing date of this job has passed.")
    if tx.value("SELECT id FROM job_application WHERE job_requirement_id=%s AND candidate_profile_id=%s", (jid, cid)):
        raise Bad("You have applied for this job already.")
    resume = tx.value("SELECT id FROM resume_version WHERE candidate_profile_id=%s AND is_current ORDER BY version_number DESC LIMIT 1", (cid,))
    if not resume:
        raise Bad("Make a resume first. It takes one click on the Resume page.", code="resume")
    given, answers = q.get("answers") if isinstance(q.get("answers"), dict) else {}, []
    for k in questions(tx, jid):
        name = f"q{k['id']}"
        a = text({name: str(given.get(str(k["id"])) or "")}, name, f"The answer to “{k['text']}”", 1000, required=bool(k["must"]))
        if a and k["options"] and a not in k["options"]:
            raise Bad(f"Choose one of the answers for “{k['text']}”.", field=name)
        if a and k["type"] == "number" and not a.isdigit():
            raise Bad(f"The answer to “{k['text']}” must be a number.", field=name)
        if a:
            answers.append({"question_id": k["id"], "question": k["text"], "answer": a})
    aid = tx.insert("job_application", job_requirement_id=jid, candidate_profile_id=cid, resume_version_id=resume, application_status="applied", applied_at=now(), source_code="direct")
    tx.insert("application_status_history", job_application_id=aid, new_status="applied", changed_by_user_id=me.id, changed_at=now())
    tx.insert("candidate_job_activity", candidate_profile_id=cid, job_requirement_id=jid, activity_type="apply_job", occurred_at=now(), metadata={"application_id": aid, "answers": answers})
    tx.audit("job_application.create", "job_application", aid)
    notify(tx, j["owner"], "application_update", f"New application for {j['title']}", page=f"applicants/{jid}")
    return {"id": aid}


@route("applications", perm="job.apply")
def applications(me, q, db):
    return {"rows": db.rows(
        "SELECT a.id, a.job_requirement_id job_id, j.job_title title, o.organisation_name org, o.id org_id, a.application_status status, a.applied_at, f.id offer_id, f.offer_status offer, f.offered_salary salary, "
        "f.currency_code cur, f.expires_at, (SELECT MIN(i.scheduled_at) FROM interview i WHERE i.job_application_id=a.id AND i.interview_status='scheduled' AND i.scheduled_at>%s) next_interview "
        "FROM job_application a JOIN job_requirement j ON j.id=a.job_requirement_id JOIN organisation o ON o.id=j.organisation_id LEFT JOIN job_offer f ON f.job_application_id=a.id "
        "WHERE a.candidate_profile_id=%s ORDER BY a.applied_at DESC LIMIT 100", (now(), need_candidate(me))),
        "saved": db.rows("SELECT j.id, j.job_title title, o.organisation_name org, j.closing_date closes FROM (SELECT job_requirement_id jid, MAX(id) last FROM candidate_job_activity WHERE candidate_profile_id=%s "
                         "AND activity_type IN ('save_job','unsave_job') GROUP BY job_requirement_id) x JOIN candidate_job_activity k ON k.id=x.last AND k.activity_type='save_job' JOIN job_requirement j ON j.id=x.jid "
                         "JOIN organisation o ON o.id=j.organisation_id WHERE j.publish_state='published' ORDER BY x.last DESC LIMIT 30", (me.candidate,))}


@route("application", perm="job.apply")
def application(me, q, db):
    aid = whole(q, "id", "Application")
    if not db.value("SELECT 1 FROM job_application WHERE id=%s AND candidate_profile_id=%s", (aid, need_candidate(me))):
        raise NotFound("This is not one of your applications.")
    return {"history": db.rows("SELECT new_status status, changed_at FROM application_status_history WHERE job_application_id=%s ORDER BY changed_at, id", (aid,)),
            "interviews": db.rows("SELECT scheduled_at, interview_mode mode, location_or_link place, interview_status status FROM interview WHERE job_application_id=%s ORDER BY scheduled_at", (aid,))}


def move(tx, me, a, new, remark=None):
    """Change the step of an application, keep its history, and record it."""
    tx.update("job_application", a["id"], application_status=new, **({"withdrawn_at": now()} if new == "withdrawn" else {}))
    tx.insert("application_status_history", job_application_id=a["id"], old_status=a["status"], new_status=new, changed_by_user_id=me.id, changed_at=now(), remarks=remark)
    tx.audit("job_application.status", "job_application", a["id"], old=a["status"], new=new)


def my_application(tx, me, aid):
    a = tx.row("SELECT a.id, a.application_status status, j.job_title title, j.created_by_user_id owner, j.id job FROM job_application a JOIN job_requirement j ON j.id=a.job_requirement_id "
               "WHERE a.id=%s AND a.candidate_profile_id=%s FOR UPDATE", (aid, need_candidate(me)))
    if not a:
        raise NotFound("This is not one of your applications.")
    return a


@route("withdraw", perm="job.apply", write=True)
def withdraw(me, q, tx):
    a = my_application(tx, me, whole(q, "id", "Application"))
    if a["status"] in ("joined", "rejected", "withdrawn"):
        raise Bad("This application is finished already.")
    move(tx, me, a, "withdrawn")
    tx.run("UPDATE interview SET interview_status='cancelled', updated_by=%s WHERE job_application_id=%s AND interview_status='scheduled'", (me.id, a["id"]))
    tx.run("UPDATE job_offer SET offer_status='declined', updated_by=%s WHERE job_application_id=%s AND offer_status='issued'", (me.id, a["id"]))
    notify(tx, a["owner"], "application_update", f"{me.name} withdrew from {a['title']}", page=f"applicants/{a['job']}")
    return {"ok": True}


@route("offer-answer", perm="job.apply", write=True)
def offer_answer(me, q, tx):
    a, ok = my_application(tx, me, whole(q, "id", "Application")), q.get("accept") is True
    f = tx.row("SELECT id, offer_status st, expires_at FROM job_offer WHERE job_application_id=%s FOR UPDATE", (a["id"],))
    if not f or f["st"] != "issued" or a["status"] != "offered":
        raise Bad("There is no open offer to answer.")
    if f["expires_at"] and f["expires_at"] < now().isoformat(sep=" "):
        tx.update("job_offer", f["id"], offer_status="expired")
        raise Bad("This offer has expired.", keep=True)
    tx.update("job_offer", f["id"], offer_status="accepted" if ok else "declined", accepted_at=now() if ok else None)
    tx.audit("job_offer.accept" if ok else "job_offer.decline", "job_offer", f["id"])
    if not ok:
        move(tx, me, a, "withdrawn", "Offer declined")
    notify(tx, a["owner"], "application_update", f"{me.name} {'accepted' if ok else 'declined'} the offer for {a['title']}", page=f"applicants/{a['job']}")
    return {"ok": True}


@route("company", open_to_all=True)
def company(me, q, db):
    oid = whole(q, "id", "Company")
    o = db.row("SELECT o.id, o.organisation_name name, o.website, o.verification_status ver, i.industry_name industry, (SELECT AVG(rating_value) FROM company_data_reference r WHERE r.organisation_id=o.id "
               "AND r.reference_type='rating') rating, (SELECT MAX(source_name) FROM company_data_reference r WHERE r.organisation_id=o.id AND r.reference_type='rating') source "
               "FROM organisation o LEFT JOIN industry i ON i.id=o.industry_id WHERE o.id=%s AND o.deleted_at IS NULL AND o.organisation_type<>'institution' AND o.account_status='active'", (oid,))
    if not o:
        raise NotFound("This company is not on Talentra.")
    o["places"] = [r["n"] for r in db.rows("SELECT DISTINCT c.name n FROM organisation_location l JOIN city c ON c.id=l.city_id WHERE l.organisation_id=%s", (oid,))]
    o["jobs"] = tools.jobs(db, "", 0, extra="j.organisation_id=%s", extra_args=[oid], size=20)["jobs"]
    if me.id:
        o["blocked"] = bool(db.value("SELECT 1 FROM block_list WHERE blocker_user_id=%s AND blocked_organisation_id=%s", (me.id, oid)))
    return o


# ---------------------------------------------------------------- job alerts
@route("alerts", perm="job.apply")
def alerts(me, q, db):
    return {"rows": db.rows("SELECT a.id, a.keyword, c.name city, r.role_name role, a.frequency_code often FROM job_alert_preference a LEFT JOIN city c ON c.id=a.city_id LEFT JOIN job_role r ON r.id=a.job_role_id "
                            "WHERE a.user_account_id=%s AND a.is_active ORDER BY a.id DESC", (me.id,))}


@route("alert-add", perm="job.apply", write=True)
def alert_add(me, q, tx):
    from .core import choice, lookup
    if tx.value("SELECT COUNT(*) FROM job_alert_preference WHERE user_account_id=%s AND is_active", (me.id,)) >= 10:
        raise Bad("You can have up to 10 alerts.")
    role = lookup(tx, "job_role", whole(q, "role_id", "Job"), "a job", "role_id")
    tx.insert("job_alert_preference", user_account_id=me.id, job_role_id=role, city_id=lookup(tx, "city", whole(q, "city_id", "City", required=False), "a city", "city_id", False),
              keyword=tx.value("SELECT role_name FROM job_role WHERE id=%s", (role,)), frequency_code=choice(q, "often", "how often", ("instant", "daily", "weekly")), is_active=True)
    return {"ok": True}


@route("alert-remove", perm="job.apply", write=True)
def alert_remove(me, q, tx):
    tx.run("UPDATE job_alert_preference SET is_active=FALSE, updated_by=%s WHERE id=%s AND user_account_id=%s", (me.id, whole(q, "id", "Alert"), me.id))
    return {"ok": True}


def send_alerts(tx, jid):
    """Tell people whose alert fits a job that was just published. Capped, so one post cannot fill the table."""
    j = tx.row("SELECT job_title title, job_role_id role, city_id city, organisation_id org, created_by_user_id owner FROM job_requirement WHERE id=%s", (jid,))
    people = tx.rows("SELECT a.user_account_id uid FROM job_alert_preference a JOIN user_account u ON u.id=a.user_account_id WHERE a.job_role_id=%s AND a.is_active AND u.account_status='active' "
                     "AND (a.city_id IS NULL OR a.city_id=%s) AND NOT EXISTS (SELECT 1 FROM block_list b WHERE b.blocker_user_id=u.id AND (b.blocked_organisation_id=%s OR b.blocked_user_id=%s)) "
                     "GROUP BY a.user_account_id ORDER BY MAX(u.last_login_at) DESC LIMIT 200", (j["role"], j["city"], j["org"], j["owner"]))
    if people:
        n = tx.insert("notification", notification_type="job_alert", title=f"New job for you: {j['title']}"[:200], payload={"page": f"job/{jid}"})
        tx.cur.executemany("INSERT INTO notification_delivery (notification_id,user_account_id,provider_code,delivery_status,attempt_count,queued_at,delivered_at,created_by) VALUES (%s,%s,'in_app','delivered',1,%s,%s,%s)",
                           [(n, p["uid"], now(), now(), tx.actor) for p in people])
    return len(people)
