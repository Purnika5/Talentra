"""Consultants find people for jobs that the company has opened to consultants, and for no other job."""
from __future__ import annotations

from .core import Bad, Forbidden, NotFound, notify, route, text, whole
from .db import now
from .people import visible


@route("source-request", perm="sourcing.request", write=True)
def ask(me, q, tx):
    j = tx.row("SELECT j.id, j.job_title title, j.consultant_open, j.job_status st, j.publish_state state, j.organisation_id org FROM job_requirement j WHERE j.id=%s AND j.deleted_at IS NULL FOR SHARE", (whole(q, "id", "Job"),))
    if not j or j["state"] != "published":
        raise NotFound("This job is not on Talentra.")
    if not j["consultant_open"]:
        raise Forbidden("This company has not opened the job to consultants.")
    if j["st"] != "open":
        raise Bad("This job is not open any more.")
    if tx.value("SELECT id FROM sourcing_request WHERE job_requirement_id=%s AND consultant_user_id=%s AND request_status IN ('requested','accepted')", (j["id"], me.id)):
        raise Bad("You have asked for this job already.")
    r = tx.insert("sourcing_request", job_requirement_id=j["id"], requesting_user_id=me.id, consultant_user_id=me.id, request_status="requested", request_message=text(q, "message", "Message", 1000, low=10))
    tx.audit("sourcing_request.create", "sourcing_request", r)
    for u in tx.rows("SELECT DISTINCT m.user_account_id id FROM organisation_user m WHERE m.organisation_id=%s AND m.valid_to IS NULL AND m.is_account_admin LIMIT 5", (j["org"],)):
        notify(tx, u["id"], "application_update", f"{me.name} wants to find people for {j['title']}", page="consultants")
    return {"ok": True}


@route("my-sourcing", perm="sourcing.request")
def mine(me, q, db):
    return {"rows": db.rows("SELECT r.id, r.request_status status, r.request_message message, r.created_at, j.id job_id, j.job_title title, j.job_status job_status, j.consultant_open open, o.organisation_name org, o.id org_id, "
                            "r.requesting_user_id<>r.consultant_user_id invited FROM sourcing_request r JOIN job_requirement j ON j.id=r.job_requirement_id JOIN organisation o ON o.id=j.organisation_id "
                            "WHERE r.consultant_user_id=%s ORDER BY r.id DESC LIMIT 50", (me.id,)),
            "people": db.rows("SELECT p.id, p.sourcing_request_id request, p.shortlist_status status, c.id candidate, c.headline FROM sourcing_shortlist p JOIN sourcing_request r ON r.id=p.sourcing_request_id "
                              "JOIN candidate_profile c ON c.id=p.candidate_profile_id WHERE r.consultant_user_id=%s ORDER BY p.id DESC LIMIT 200", (me.id,))}


@route("invite-answer", perm="sourcing.request", write=True)
def invite_answer(me, q, tx):
    r = tx.row("SELECT r.id, r.request_status st, r.requesting_user_id asked, j.job_title title FROM sourcing_request r JOIN job_requirement j ON j.id=r.job_requirement_id WHERE r.id=%s AND r.consultant_user_id=%s FOR UPDATE", (whole(q, "id", "Request"), me.id))
    if not r:
        raise NotFound("This request does not exist.")
    if r["st"] != "requested" or r["asked"] == me.id:
        raise Bad("This request is not waiting for your answer.")
    ok = q.get("accept") is True
    tx.update("sourcing_request", r["id"], request_status="accepted" if ok else "declined", responded_at=now())
    tx.audit("sourcing_request.accept" if ok else "sourcing_request.decline", "sourcing_request", r["id"])
    notify(tx, r["asked"], "application_update", f"{me.name} {'accepted' if ok else 'declined'} your request for {r['title']}", page="consultants")
    return {"ok": True}


@route("propose", perm="sourcing.request", write=True)
def propose(me, q, tx):
    """The person must be visible to the consultant and must not have blocked the company."""
    r = tx.row("SELECT r.id, r.request_status st, j.organisation_id org, j.job_title title, j.job_status job, j.consultant_open open, j.created_by_user_id owner FROM sourcing_request r JOIN job_requirement j ON j.id=r.job_requirement_id "
               "WHERE r.id=%s AND r.consultant_user_id=%s FOR UPDATE", (whole(q, "request_id", "Job"), me.id))
    if not r or r["st"] != "accepted":
        raise Bad("The company has not accepted your request for this job.", field="request_id")
    if r["job"] != "open" or not r["open"]:
        raise Bad("This job is not open to consultants any more.", field="request_id")
    c = visible(tx, me, whole(q, "id", "Candidate"))
    if tx.value("SELECT id FROM block_list WHERE blocker_user_id=%s AND blocked_organisation_id=%s", (c["uid"], r["org"])):
        raise Bad("This person cannot be proposed to that company.")
    if tx.value("SELECT id FROM sourcing_shortlist WHERE sourcing_request_id=%s AND candidate_profile_id=%s", (r["id"], c["id"])):
        raise Bad("You have proposed this person already.")
    p = tx.insert("sourcing_shortlist", sourcing_request_id=r["id"], candidate_profile_id=c["id"], added_by_user_id=me.id, shortlist_status="proposed")
    tx.audit("sourcing_shortlist.propose", "sourcing_shortlist", p)
    notify(tx, r["owner"], "application_update", f"{me.name} proposed a person for {r['title']}", page="consultants")
    return {"ok": True}
