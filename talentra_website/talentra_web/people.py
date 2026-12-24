"""Finding and contacting candidates, for recruiters, employers and consultants. The privacy rules live in SEEN, once, and every query here uses it."""
from __future__ import annotations

import datetime as dt

from . import vault
from .candidate import details
from .core import PRICES, Bad, Forbidden, NotFound, choice, id_list, need_org, notify, route, spend, text, whole
from .db import marks, now

# Who may be seen: not deleted, not private, not switched off for search, and nobody who blocked this person or their company.
ALIVE = "c.deleted_at IS NULL AND u.deleted_at IS NULL AND u.account_status='active'"
UNBLOCKED = "NOT EXISTS (SELECT 1 FROM block_list b WHERE b.blocker_user_id=u.id AND (b.blocked_user_id=%s OR b.blocked_organisation_id=%s))"
FOUND = ("c.profile_visibility<>'private' AND NOT EXISTS (SELECT 1 FROM user_preference p WHERE p.user_account_id=u.id AND JSON_EXTRACT(p.privacy_settings,'$.searchable')=CAST('false' AS JSON))")
BASE = "FROM candidate_profile c JOIN user_account u ON u.id=c.user_account_id LEFT JOIN city ci ON ci.id=c.current_city_id "
SHOWN = {"hidden": "Name is shown after you download the profile"}


def opened(db, me, ids):
    """Profiles whose name and resume this person may see: downloaded by them or their company, or an applicant to one of the company's jobs."""
    if not ids:
        return set()
    got = db.rows(f"SELECT DISTINCT candidate_profile_id id FROM profile_download_history WHERE candidate_profile_id IN ({marks(ids)}) AND (actor_user_id=%s OR organisation_id=%s)", (*ids, me.id, me.org_id))
    if me.org_id:
        got += db.rows(f"SELECT DISTINCT a.candidate_profile_id id FROM job_application a JOIN job_requirement j ON j.id=a.job_requirement_id WHERE a.candidate_profile_id IN ({marks(ids)}) AND j.organisation_id=%s", (*ids, me.org_id))
    return {r["id"] for r in got}


def short(name):
    """Initials for a person whose profile is limited."""
    return " ".join(w[0] + "." for w in (name or "").split()[:2]) or "Candidate"


@route("candidates", perm="candidate.search")
def candidates(me, q, db):
    where, args = [ALIVE, FOUND, UNBLOCKED], [me.id, me.org_id]
    for name, label, sql in (("skill_id", "Skill", "c.id IN (SELECT candidate_profile_id FROM candidate_skill WHERE skill_id=%s)"), ("city_id", "City", "c.current_city_id=%s"),
                             ("min_exp", "Experience", "c.total_experience_months>=%s*12"), ("max_exp", "Experience", "c.total_experience_months<=%s*12"), ("before", "Page", "c.id<%s")):
        v = whole(q, name, label, required=False)
        if v is not None:
            where.append(sql)
            args.append(v)
    rows = db.rows(f"SELECT c.id, u.display_name name, c.headline, ci.name city, c.total_experience_months months, c.completion_score score, c.profile_visibility vis {BASE} WHERE {' AND '.join(where)} "
                   "ORDER BY c.id DESC LIMIT 21", args)
    more, rows = len(rows) > 20, rows[:20]
    ids = [r["id"] for r in rows]
    open_ = opened(db, me, ids)
    skills = {}
    for s in db.rows(f"SELECT k.candidate_profile_id id, s.skill_name n FROM candidate_skill k JOIN skill s ON s.id=k.skill_id WHERE k.candidate_profile_id IN ({marks(ids)}) ORDER BY k.years_experience DESC", ids) if ids else []:
        skills.setdefault(s["id"], []).append(s["n"])
    for r in rows:
        r["skills"], r["open"] = skills.get(r["id"], [])[:6], r["id"] in open_
        if r.pop("vis") == "limited" and not r["open"]:
            r["name"], r["hidden"] = short(r["name"]), True
    return {"rows": rows, "more": more}


def visible(db, me, cid, lock=""):
    """The candidate, if this person may see them. Applicants to the company's own jobs stay visible when their profile is private, but never after a block."""
    c = db.row(f"SELECT c.id, u.id uid, u.display_name name, u.email, u.phone_e164 phone, c.headline, c.summary, ci.name city, c.total_experience_months months, c.completion_score score, c.profile_visibility vis, "
               f"c.resume_visibility, ({FOUND}) found, (SELECT p.privacy_settings FROM user_preference p WHERE p.user_account_id=u.id) privacy {BASE} WHERE c.id=%s AND {ALIVE} AND {UNBLOCKED}{lock}", (cid, me.id, me.org_id))
    if c:
        c["open"] = c["id"] in opened(db, me, [cid])
    if not c or not (c["found"] or c["open"]):
        raise NotFound("This profile is not available.")
    return c


@route("candidate", perm="candidate.search")
def one(me, q, db):
    import json
    c = visible(db, me, whole(q, "id", "Candidate"))
    uid, allow = c.pop("uid"), json.loads(c.pop("privacy") or "{}")
    c["lists"] = details(db, c["id"])
    if c["vis"] == "limited" and not c["open"]:
        c["name"], c["hidden"] = short(c["name"]), True
        for r in c["lists"]["experience"]:
            r["b"] = None                          # the employers would give the person away
    if not (c["open"] and allow.get("show_email")):
        c["email"] = None
    elif (v := vault.contact(db, c["id"], "email")):
        c["email"] = v                             # opened with the key only for people who may see it
    if not (c["open"] and allow.get("show_phone")):
        c["phone"] = None
    elif (v := vault.contact(db, c["id"], "phone")):
        c["phone"] = v
    if c["open"] and c["resume_visibility"]:
        c["resume"] = db.row("SELECT resume_title title, resume_body body, created_at FROM resume_version WHERE candidate_profile_id=%s AND is_current ORDER BY version_number DESC LIMIT 1", (c["id"],))
    for k in ("vis", "found", "resume_visibility"):
        c.pop(k)
    c["price"] = PRICES["profile_download"]
    if me.org_id:
        c["shortlists"] = db.rows("SELECT j.id, j.job_title title, s.shortlist_status status FROM employer_shortlist s JOIN job_requirement j ON j.id=s.job_requirement_id WHERE s.candidate_profile_id=%s AND j.organisation_id=%s", (c["id"], me.org_id))
    with db.tx(me.id) as tx:
        if not tx.value("SELECT 1 FROM profile_view_history WHERE candidate_profile_id=%s AND viewer_user_id=%s AND viewed_at>%s LIMIT 1", (c["id"], me.id, now() - dt.timedelta(hours=1))):
            tx.insert("profile_view_history", candidate_profile_id=c["id"], viewer_user_id=me.id, viewed_at=now(), source_code="search")
            notify(tx, uid, "profile_view", f"{me.org['name'] if me.org else 'A consultant'} viewed your profile", page="blocks")
    return c


@route("candidate-download", perm="candidate.download_profile", write=True)
def download(me, q, tx):
    """Pays once. The wallet row is locked first, so a double click cannot pay twice."""
    from .core import wallet_of
    wallet_of(tx, me.id)
    c = visible(tx, me, whole(q, "id", "Candidate"))
    if c["open"]:
        return {"paid": 0}
    purpose = choice(q, "purpose", "a purpose", ("shortlisting", "interview preparation", "client submission"))
    entry = spend(tx, me, "profile_download", PRICES["profile_download"], "profile_download_history", c["id"])
    d = tx.insert("profile_download_history", candidate_profile_id=c["id"], actor_user_id=me.id, organisation_id=me.org_id or None, wallet_ledger_id=entry, downloaded_at=now(), purpose=purpose)
    tx.audit("candidate_profile.download", "candidate_profile", c["id"], download=d)
    return {"paid": PRICES["profile_download"]}


@route("candidate-contact", perm="candidate.contact", write=True)
def contact(me, q, tx):
    """One message inside Talentra. The candidate sees who wrote and can block them."""
    c, message = visible(tx, me, whole(q, "id", "Candidate")), text(q, "message", "Message", 1000, low=10)
    if tx.value("SELECT COUNT(*) FROM audit_event WHERE entity_name='candidate_profile' AND entity_id=%s AND action_code='candidate_profile.contact' AND actor_user_id=%s AND event_time>%s", (c["id"], me.id, now() - dt.timedelta(days=1))):
        raise Bad("You have written to this person today. Wait a day before you write again.")
    notify(tx, c["uid"], "application_update", f"Message from {me.name}{', ' + me.org['name'] if me.org else ''}", text=message, sender=me.id, company=me.org_id or None)
    tx.audit("candidate_profile.contact", "candidate_profile", c["id"])
    return {"ok": True}


@route("outreach", perm="outreach.bulk_send", write=True)
def outreach(me, q, tx):
    """One message to many candidates about one of the company's open jobs."""
    from .company import own_job
    oid, ids, message = need_org(me), id_list(q, "ids", 50), text(q, "message", "Message", 1000, low=10)
    j = own_job(tx, me, whole(q, "job_id", "Job"))
    if not ids:
        raise Bad("Choose at least one candidate.")
    if j["state"] != "published" or j["status"] != "open":
        raise Bad("Choose a job that is open.", field="job_id")
    ok = tx.rows(f"SELECT c.id, u.id uid {BASE} WHERE c.id IN ({marks(ids)}) AND {ALIVE} AND {FOUND} AND {UNBLOCKED}", (*ids, me.id, oid))
    if not ok:
        raise Bad("None of these people can be reached.")
    b = tx.insert("outreach_batch", organisation_id=oid, created_by_user_id=me.id, batch_status="completed", channel_code="in_app", scheduled_at=now(), completed_at=now())
    spend(tx, me, "bulk_outreach", PRICES["bulk_outreach"] * len(ok), "outreach_batch", b)
    for c in ok:
        tx.insert("outreach_recipient", outreach_batch_id=b, candidate_profile_id=c["id"], delivery_status="delivered", delivered_at=now())
        notify(tx, c["uid"], "job_alert", f"{me.org['name']} invites you to apply: {j['title']}", text=message, page=f"job/{j['id']}", sender=me.id, company=oid)
    tx.audit("outreach_batch.send", "outreach_batch", b, people=len(ok))
    return {"sent": len(ok), "left_out": len(ids) - len(ok)}


@route("shortlist", perm="job.edit_own_org", write=True)
def shortlist(me, q, tx):
    from .company import own_job
    j, c = own_job(tx, me, whole(q, "job_id", "Job")), visible(tx, me, whole(q, "id", "Candidate"))
    if tx.value("SELECT id FROM employer_shortlist WHERE job_requirement_id=%s AND candidate_profile_id=%s", (j["id"], c["id"])):
        raise Bad("This person is on that shortlist already.")
    tx.insert("employer_shortlist", job_requirement_id=j["id"], candidate_profile_id=c["id"], added_by_user_id=me.id, shortlist_status="shortlisted")
    tx.audit("employer_shortlist.add", "job_requirement", j["id"], candidate=c["id"])
    return {"ok": True}
