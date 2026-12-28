"""The company's side: jobs, applicants and consultant requests. A person only ever reaches jobs of their own company."""
from __future__ import annotations

import datetime as dt

from . import match
from .core import PRICES, Bad, Forbidden, NotFound, amount, choice, day, id_list, lookup, moment, need_org, notify, route, spend, text, whole, yes
from .db import now
from .jobs import move, questions, send_alerts
from .people import ALIVE, BASE, UNBLOCKED

CURRENCIES = ("INR", "USD", "GBP")
NEXT = {"applied": ("screening", "rejected"), "screening": ("shortlisted", "rejected"), "shortlisted": ("interview", "rejected"), "interview": ("offered", "rejected"), "offered": ("joined", "rejected")}


def own_job(tx, me, jid, lock=False):
    j = tx.row("SELECT id, job_title title, job_status status, publish_state state, organisation_id org, positions_count n, closing_date closes, created_at, consultant_open, published_at FROM job_requirement "
               "WHERE id=%s AND deleted_at IS NULL" + (" FOR UPDATE" if lock else ""), (jid,))
    if not j:
        raise NotFound("This job does not exist.")
    if j["org"] != need_org(me):
        raise Forbidden("This job belongs to another company.")
    return j


def active_org(me):
    need_org(me)
    if me.org["st"] != "active":
        raise Forbidden(f"Your company account is {me.org['st']}. Write to support.")


@route("my-jobs", perm="job.edit_own_org")
def my_jobs(me, q, db):
    status = choice(q, "status", "a status", ("draft", "open", "on_hold", "closed", "filled"), required=False)
    rows = db.rows("SELECT j.id, j.job_title title, j.job_status status, j.publish_state state, c.name city, j.closing_date closes, j.positions_count openings, "
                   "(SELECT COUNT(*) FROM job_application a WHERE a.job_requirement_id=j.id) applied, (SELECT COUNT(*) FROM job_application a WHERE a.job_requirement_id=j.id AND a.application_status='applied') fresh "
                   "FROM job_requirement j LEFT JOIN city c ON c.id=j.city_id WHERE j.organisation_id=%s AND j.deleted_at IS NULL" + (" AND j.job_status=%s" if status else "") +
                   " ORDER BY COALESCE(j.published_at,j.created_at) DESC, j.id DESC LIMIT 100", (need_org(me), *([status] if status else [])))
    return {"rows": rows, "verified": me.org["ver"] == "verified", "price": PRICES["job_posting"]}


def _fields(q, tx):
    lo, hi = whole(q, "min_exp", "Experience from", 0, 50), whole(q, "max_exp", "Experience to", 0, 50, required=False)
    if hi is not None and hi < lo:
        raise Bad("“Experience to” is less than “Experience from”.", field="max_exp")
    pay = {"min_salary": None, "max_salary": None, "currency_code": None}
    if not yes(q, "undisclosed"):
        a, b = amount(q, "min_salary", "Lowest salary", 1), amount(q, "max_salary", "Highest salary", 1)
        if b < a:
            raise Bad("The highest salary is less than the lowest salary.", field="max_salary")
        pay = {"min_salary": a, "max_salary": b, "currency_code": choice(q, "currency", "a currency", CURRENCIES)}
    closes = day(q, "closes", "Closing date")
    if not now().date() <= closes <= now().date() + dt.timedelta(days=365):
        raise Bad("The closing date must be between today and one year from now.", field="closes")
    lang = tx.value("SELECT id FROM language WHERE language_code=%s AND is_active", (q.get("content_language") or "en",))
    return {"job_title": text(q, "title", "Job title", 200, low=3), "job_description": text(q, "about", "Description", 20000, low=30), "closing_date": closes,
            "job_role_id": lookup(tx, "job_role", whole(q, "role_id", "Job"), "a job", "role_id"), "employment_type_id": lookup(tx, "employment_type", whole(q, "emp_id", "Job type"), "a job type", "emp_id"),
            "work_type_id": lookup(tx, "work_type", whole(q, "work_id", "Workplace"), "a workplace", "work_id"), "city_id": lookup(tx, "city", whole(q, "city_id", "City"), "a city", "city_id"),
            "positions_count": whole(q, "openings", "Openings", 1, 1000), "min_experience_months": lo * 12, "max_experience_months": None if hi is None else hi * 12,
            "consultant_open": yes(q, "consultant_open"), "content_language_id": lang, **pay}


@route("job-form", perm="job.edit_own_org")
def job_form(me, q, db):
    j = own_job(db, me, whole(q, "id", "Job"))
    v = db.row("SELECT id, job_title title, job_description about, job_role_id role_id, employment_type_id emp_id, work_type_id work_id, city_id, positions_count openings, FLOOR(min_experience_months/12) min_exp, "
               "CEIL(max_experience_months/12) max_exp, min_salary, max_salary, currency_code currency, closing_date closes, consultant_open, min_salary IS NULL undisclosed FROM job_requirement WHERE id=%s", (j["id"],))
    v["skills"] = [r["skill_id"] for r in db.rows("SELECT skill_id FROM job_skill WHERE job_requirement_id=%s", (j["id"],))]
    v["questions"], v["state"], v["status"] = questions(db, j["id"]), j["state"], j["status"]
    return v


def _questions(tx, jid, asked):
    """Questions are fixed once the job is saved, because answers refer to them."""
    if not isinstance(asked, list) or len(asked) > 10:
        raise Bad("A job can have up to 10 questions.")
    if not asked:
        return
    qid = tx.insert("questionnaire", job_requirement_id=jid, title="Screening questions", is_required=True)
    for i, k in enumerate(asked):
        k = k if isinstance(k, dict) else {}
        kind = choice(k, "type", "a question type", ("text", "number", "yes_no", "single_choice"))
        options = None
        if kind == "single_choice":
            options = [str(o).strip()[:200] for o in (k.get("options") or []) if str(o).strip()] if isinstance(k.get("options"), list) else []
            if not 2 <= len(options) <= 10:
                raise Bad("A choice question needs 2 to 10 answers.")
        tx.insert("questionnaire_question", questionnaire_id=qid, question_text=text(k, "text", "Question", 1000), question_type=kind, is_required=yes(k, "must"), sort_order=i + 1, options_json=options)


@route("job-post", perm="job.post", write=True)
def job_post(me, q, tx):
    """Save as a draft, and publish in the same step when asked. Drafts are free."""
    active_org(me)
    jid = tx.insert("job_requirement", organisation_id=need_org(me), created_by_user_id=me.id, job_status="draft", publish_state="unpublished",
                    industry_id=tx.value("SELECT industry_id FROM organisation WHERE id=%s", (me.org_id,)), **_fields(q, tx))
    _skills(tx, jid, q)
    _questions(tx, jid, q.get("questions") or [])
    tx.audit("job_requirement.create", "job_requirement", jid)
    return {"id": jid, "told": publish(me, tx, own_job(tx, me, jid, True)) if yes(q, "publish") else None}


def _skills(tx, jid, q):
    ids = id_list(q, "skills", 15)
    if not ids:
        raise Bad("Choose at least one skill.", field="skills")
    have = {r["skill_id"] for r in tx.rows("SELECT skill_id FROM job_skill WHERE job_requirement_id=%s", (jid,))}
    for s in have - set(ids):
        tx.run("DELETE FROM job_skill WHERE job_requirement_id=%s AND skill_id=%s", (jid, s))
    for s in [i for i in ids if i not in have]:
        tx.insert("job_skill", job_requirement_id=jid, skill_id=lookup(tx, "skill", s, "a skill", "skills"), is_mandatory=True)


@route("job-edit", perm="job.edit_own_org", write=True)
def job_edit(me, q, tx):
    active_org(me)
    j = own_job(tx, me, whole(q, "id", "Job"), lock=True)
    if j["status"] in ("closed", "filled"):
        raise Bad("A closed job cannot be changed.")
    tx.update("job_requirement", j["id"], **_fields(q, tx))
    _skills(tx, j["id"], q)
    tx.audit("job_requirement.update", "job_requirement", j["id"])
    return {"id": j["id"]}


def publish(me, tx, j):
    if me.org["ver"] != "verified":
        raise Bad("Your company is not verified yet, so this job can only be saved as a draft.", code="unverified")
    if not j["closes"] or j["closes"] < now().date().isoformat():
        raise Bad("Set a closing date that is not in the past.", field="closes")
    first = not j["published_at"]
    if first:
        spend(tx, me, "job_posting", PRICES["job_posting"], "job_requirement", j["id"])
    tx.update("job_requirement", j["id"], job_status="open", publish_state="published", published_at=j["published_at"] or now())
    tx.audit("job_requirement.publish", "job_requirement", j["id"])
    return send_alerts(tx, j["id"]) if first else 0


@route("job-status", perm="job.edit_own_org", write=True)
def job_status(me, q, tx):
    active_org(me)
    j, to = own_job(tx, me, whole(q, "id", "Job"), lock=True), choice(q, "to", "a step", ("open", "on_hold", "closed", "deleted"))
    if to == "open":
        if "job.post" not in me.perms:
            raise Forbidden("You may not publish jobs.")
        if j["status"] not in ("draft", "on_hold"):
            raise Bad("Only a draft or paused job can be opened.")
        return {"told": publish(me, tx, j)}
    if to == "deleted":
        if j["status"] != "draft" or j["published_at"]:
            raise Bad("Only drafts can be deleted. Close the job instead.")
        tx.update("job_requirement", j["id"], deleted_at=now())
    elif to == "on_hold":
        if j["status"] != "open":
            raise Bad("Only an open job can be paused.")
        tx.update("job_requirement", j["id"], job_status="on_hold")
    else:
        if j["status"] not in ("open", "on_hold"):
            raise Bad("Only an open or paused job can be closed.")
        tx.update("job_requirement", j["id"], job_status="closed", publish_state="archived")
    tx.audit(f"job_requirement.{to}", "job_requirement", j["id"], old=j["status"])
    return {"ok": True}


# ---------------------------------------------------------------- applicants
@route("applicants", perm="job.edit_own_org")
def applicants(me, q, db):
    j = own_job(db, me, whole(q, "id", "Job"))
    step = choice(q, "status", "a step", ("applied", "screening", "shortlisted", "interview", "offered", "joined", "rejected", "withdrawn"), required=False)
    counts = {r["s"]: r["n"] for r in db.rows("SELECT application_status s, COUNT(*) n FROM job_application WHERE job_requirement_id=%s GROUP BY 1", (j["id"],))}
    rows = db.rows(f"SELECT a.id, a.application_status status, a.applied_at, a.source_code source, c.id candidate, u.display_name name, c.headline, ci.name city, c.total_experience_months months, f.offer_status offer, f.expires_at, "
                   f"(SELECT MAX(i.scheduled_at) FROM interview i WHERE i.job_application_id=a.id AND i.interview_status='scheduled') interview "
                   f"{BASE} JOIN job_application a ON a.candidate_profile_id=c.id LEFT JOIN job_offer f ON f.job_application_id=a.id WHERE a.job_requirement_id=%s AND {ALIVE} AND {UNBLOCKED}"
                   + (" AND a.application_status=%s" if step else "") + " ORDER BY a.applied_at DESC LIMIT 100", (j["id"], me.id, me.org_id, *([step] if step else [])))
    short = db.rows(f"SELECT c.id candidate, u.display_name name, c.headline, s.shortlist_status status {BASE} JOIN employer_shortlist s ON s.candidate_profile_id=c.id WHERE s.job_requirement_id=%s AND {ALIVE} AND {UNBLOCKED} "
                    "ORDER BY s.id DESC LIMIT 50", (j["id"], me.id, me.org_id))
    from .people import opened, short as initials
    seen = opened(db, me, [s["candidate"] for s in short])
    for s in short:
        if s["candidate"] not in seen:
            s["name"] = initials(s["name"])
    fit = match.for_job(db, j["id"], [r["candidate"] for r in rows])
    for r in rows:
        r["match"] = fit.get(r["candidate"])
    return {"job": j, "counts": counts, "rows": rows, "next": NEXT, "shortlist": short}


def _application(db, me, aid, lock=False):
    a = db.row("SELECT a.id, a.application_status status, a.candidate_profile_id candidate, c.user_account_id uid, a.job_requirement_id job, a.resume_version_id resume FROM job_application a "
               "JOIN candidate_profile c ON c.id=a.candidate_profile_id WHERE a.id=%s" + (" FOR UPDATE OF a" if lock else ""), (aid,))
    if not a:
        raise NotFound("This application does not exist.")
    a["posting"] = own_job(db, me, a["job"])
    if not db.value(f"SELECT 1 {BASE} WHERE c.id=%s AND {UNBLOCKED}", (a["candidate"], me.id, me.org_id)):
        raise NotFound("This profile is not available.")
    return a


@route("applicant", perm="job.edit_own_org")
def applicant(me, q, db):
    import json
    a = _application(db, me, whole(q, "id", "Application"))
    m = db.value("SELECT metadata FROM candidate_job_activity WHERE candidate_profile_id=%s AND job_requirement_id=%s AND activity_type='apply_job' ORDER BY id DESC LIMIT 1", (a["candidate"], a["job"]))
    answers = (json.loads(m) or {}).get("answers", []) if m else []
    return {"answers": answers, "resume": db.row("SELECT resume_title title, resume_body body FROM resume_version WHERE id=%s", (a["resume"],)),
            "history": db.rows("SELECT h.new_status status, h.changed_at, h.remarks FROM application_status_history h WHERE h.job_application_id=%s ORDER BY h.changed_at, h.id", (a["id"],)),
            "interviews": db.rows("SELECT id, scheduled_at, interview_mode mode, location_or_link place, interview_status status, feedback FROM interview WHERE job_application_id=%s ORDER BY scheduled_at", (a["id"],))}


@route("applicant-move", perm="job.edit_own_org", write=True)
def applicant_move(me, q, tx):
    active_org(me)
    a, to = _application(tx, me, whole(q, "id", "Application"), lock=True), q.get("to")
    title = a["posting"]["title"]
    if to not in NEXT.get(a["status"], ()):
        raise Bad("That step does not follow the current one. Reload the page.")
    say = {"screening": f"{title}: your application is being looked at", "shortlisted": f"{title}: you are on the shortlist", "rejected": f"{title}: the company chose someone else"}.get(to)
    kind = "application_update"
    if to == "interview":
        at, mode = moment(q, "at", "Date and time"), choice(q, "mode", "a kind of interview", ("video", "in_person", "phone"))
        if not now() < at < now() + dt.timedelta(days=180):
            raise Bad("The interview must be in the future.", field="at")
        tx.insert("interview", job_application_id=a["id"], scheduled_at=at, interview_mode=mode, location_or_link=text(q, "place", "Place or link", 500, required=mode != "phone"), interview_status="scheduled")
        say, kind = f"{title}: you have an interview", "interview_reminder"
    elif to == "offered":
        until = day(q, "until", "Answer by")
        if not now().date() < until <= now().date() + dt.timedelta(days=90):
            raise Bad("“Answer by” must be in the next 90 days.", field="until")
        tx.insert("job_offer", job_application_id=a["id"], offer_status="issued", offered_salary=amount(q, "salary", "Salary for a year", 1), currency_code=choice(q, "currency", "a currency", CURRENCIES),
                  issued_at=now(), expires_at=dt.datetime.combine(until, dt.time(23, 59, 59)))
        tx.run("UPDATE interview SET interview_status='completed', updated_by=%s WHERE job_application_id=%s AND interview_status='scheduled'", (me.id, a["id"]))
        say = f"{title}: you have an offer"
        tx.audit("job_offer.issue", "job_application", a["id"])
    elif to == "joined":
        f = tx.row("SELECT id, offer_status st FROM job_offer WHERE job_application_id=%s FOR UPDATE", (a["id"],))
        if not f or f["st"] != "accepted":
            raise Bad("The candidate has not accepted the offer yet.")
        tx.update("job_offer", f["id"], joined_at=now())
        say = f"{title}: welcome to {me.org['name']}"
    elif to == "rejected":
        tx.run("UPDATE interview SET interview_status='cancelled', updated_by=%s WHERE job_application_id=%s AND interview_status='scheduled'", (me.id, a["id"]))
        tx.run("UPDATE job_offer SET offer_status='expired', updated_by=%s WHERE job_application_id=%s AND offer_status='issued'", (me.id, a["id"]))
    move(tx, me, a, to, text(q, "remark", "Note", 1000, required=False))
    if to == "joined":
        j = own_job(tx, me, a["job"], lock=True)
        if j["status"] == "open" and tx.value("SELECT COUNT(*) FROM job_application WHERE job_requirement_id=%s AND application_status='joined'", (j["id"],)) >= j["n"]:
            tx.update("job_requirement", j["id"], job_status="filled", publish_state="archived")
    notify(tx, a["uid"], kind, say, page="applications")
    return {"ok": True}


# ---------------------------------------------------------------- consultants who want to help
@route("consultant-requests", perm="sourcing.respond")
def consultant_requests(me, q, db):
    rows = db.rows("SELECT r.id, r.request_status status, r.request_message message, r.created_at, j.id job_id, j.job_title title, u.display_name name FROM sourcing_request r JOIN job_requirement j ON j.id=r.job_requirement_id "
                   "JOIN user_account u ON u.id=r.consultant_user_id WHERE j.organisation_id=%s AND r.requesting_user_id=r.consultant_user_id ORDER BY r.request_status='requested' DESC, r.id DESC LIMIT 50", (need_org(me),))
    people = db.rows(f"SELECT p.id, p.sourcing_request_id request, p.shortlist_status status, c.id candidate, c.headline, ci.name city, c.total_experience_months months {BASE} JOIN sourcing_shortlist p ON p.candidate_profile_id=c.id "
                     f"JOIN sourcing_request r ON r.id=p.sourcing_request_id JOIN job_requirement j ON j.id=r.job_requirement_id WHERE j.organisation_id=%s AND {ALIVE} AND {UNBLOCKED} ORDER BY p.shortlist_status='proposed' DESC, p.id DESC LIMIT 100",
                     (me.org_id, me.id, me.org_id))
    return {"rows": rows, "people": people}


@route("consultant-answer", perm="sourcing.respond", write=True)
def consultant_answer(me, q, tx):
    r = tx.row("SELECT id, request_status st, consultant_user_id who, requesting_user_id asked, job_requirement_id job FROM sourcing_request WHERE id=%s FOR UPDATE", (whole(q, "id", "Request"),))
    if not r:
        raise NotFound("This request does not exist.")
    j, ok = own_job(tx, me, r["job"]), q.get("accept") is True
    if r["st"] != "requested" or r["asked"] != r["who"]:
        raise Bad("This request is answered already.")
    tx.update("sourcing_request", r["id"], request_status="accepted" if ok else "declined", responded_at=now())
    tx.audit("sourcing_request.accept" if ok else "sourcing_request.decline", "sourcing_request", r["id"])
    notify(tx, r["who"], "application_update", f"{me.org['name']} {'accepted' if ok else 'declined'} your request for {j['title']}", page="sourcing")
    return {"ok": True}


@route("proposal-answer", perm="sourcing.respond", write=True)
def proposal_answer(me, q, tx):
    """Accepting a proposed person puts them on the job's shortlist."""
    p = tx.row("SELECT p.id, p.shortlist_status st, p.candidate_profile_id candidate, p.added_by_user_id who, r.job_requirement_id job FROM sourcing_shortlist p JOIN sourcing_request r ON r.id=p.sourcing_request_id "
               "WHERE p.id=%s FOR UPDATE", (whole(q, "id", "Proposal"),))
    if not p:
        raise NotFound("This proposal does not exist.")
    j, ok = own_job(tx, me, p["job"]), q.get("accept") is True
    if p["st"] != "proposed":
        raise Bad("This proposal is answered already.")
    s = None
    if ok:
        s = tx.value("SELECT id FROM employer_shortlist WHERE job_requirement_id=%s AND candidate_profile_id=%s", (j["id"], p["candidate"])) or \
            tx.insert("employer_shortlist", job_requirement_id=j["id"], candidate_profile_id=p["candidate"], added_by_user_id=me.id, shortlist_status="shortlisted")
    tx.update("sourcing_shortlist", p["id"], shortlist_status="accepted_by_employer" if ok else "rejected_by_employer", employer_shortlist_id=s)
    tx.audit("sourcing_shortlist.accept" if ok else "sourcing_shortlist.reject", "sourcing_shortlist", p["id"])
    notify(tx, p["who"], "application_update", f"{me.org['name']} {'accepted' if ok else 'did not take'} a person you proposed for {j['title']}", page="sourcing")
    return {"ok": True}
