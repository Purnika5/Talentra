"""The comparison pages and smart tools of the first version, now with access rules: people see their own numbers, admins can open any."""
from __future__ import annotations

from . import profiles, tools
from .core import Bad, Forbidden, NotFound, route, whole

AVERAGES = None                            # set by server.py


def own_pages(me):
    """The comparison pages this person may open, with the id of their own entry."""
    out = {}
    if me.candidate:
        out["candidate"] = me.candidate
    if me.gig:
        out["gig-worker"] = me.gig
    if me.org and me.org["type"] != "institution":
        if me.roles & {"recruiter", "employer"}:
            out["recruiter"] = me.id
        out["employer"] = me.org["id"]
    if "consultant" in me.roles:
        out["consultant"] = me.id
    return out


@route("page")
def page(me, q, db):
    role, key, own = q.get("role") or "", q.get("id") or "", own_pages(me)
    if role not in profiles.PAGES:
        raise Bad("Unknown page.")
    avg = AVERAGES.data
    college = role == "college" and "placement_officer" in me.roles      # college numbers are totals, without names
    if not me.staff and not college:
        if role not in own or (key and str(key) != str(own[role])):
            raise Forbidden("You can only open your own numbers.")
        key = own[role]
    if not key:
        key = profiles.example_id(db, avg, role)
        if key is None:
            raise NotFound("College numbers are still being worked out. This page fills in by itself when they are ready." if role == "college" and AVERAGES.running
                           else "There is nothing to show here yet. Load the sample data first (see README.md).")
    elif role != "college":
        key = whole({"id": key}, "id", "Number")
    return {"id": key, "role": role, **profiles.PAGES[role](db, avg, key)}


@route("platform", perm="audit.read")
def platform(me, q, db):
    return {"data": AVERAGES.data.get("platform"), "averages": AVERAGES.state()}


@route("search", open_to_all=True)
def search(me, q, db):
    text = str(q.get("q") or "").strip()[:80]
    if len(text) < 2:
        return {"results": [], "q": text}
    if me.staff:
        return {"results": profiles.search(db, text), "q": text}
    t = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return {"q": text, "results": db.rows("SELECT 'Company' kind, 'company' page, o.id, o.organisation_name name, i.industry_name sub FROM organisation o LEFT JOIN industry i ON i.id=o.industry_id "
                                          "WHERE o.organisation_type<>'institution' AND o.deleted_at IS NULL AND o.account_status='active' AND (o.organisation_name LIKE %s OR o.organisation_name LIKE %s) LIMIT 10", (t + "%", "% " + t + "%"))}


@route("recruiter-check", open_to_all=True)
def recruiter_check(me, q, db):
    return tools.recruiter_check(db, str(q.get("phone") or "")[:30])


@route("example-phone", open_to_all=True)
def example_phone(me, q, db):
    if q.get("kind") in ("candidate", "consultant") and not me.staff:
        raise Forbidden("Numbers of candidates and consultants are private.")
    return tools.example_phone(db, q.get("kind") or "")


@route("salary", open_to_all=True)
def salary(me, q, db):
    return tools.salary(db, whole(q, "role", "Job"), whole(q, "city", "City", required=False))


@route("scam-sample", open_to_all=True)
def scam_sample(me, q, db):
    return tools.sample_message(db, q.get("kind") or "")


@route("scam", open_to_all=True, write=True)
def scam(me, q, db):
    return tools.scam(db, str(q.get("text") or "")[:5000])
