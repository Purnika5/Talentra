"""Gig work: short jobs with a start, an end and a price. Payment happens in the partner system; the site keeps the assignment and its reference."""
from __future__ import annotations

import datetime as dt
import secrets

from .company import CURRENCIES, active_org
from .core import Bad, Forbidden, NotFound, amount, choice, moment, need_org, notify, route, text, whole, yes
from .db import now


def need_gig(me):
    if not me.gig:
        raise Forbidden("This needs a gig worker profile.")
    return me.gig


@route("gigs", open_to_all=True)
def gigs(me, q, db):
    """Open gigs that have not ended, soonest first."""
    words, off = str(q.get("q") or "").strip()[:80], whole(q, "offset", "Page", 0, 100_000, required=False) or 0
    args = [now()] + ([f"%{words.replace('%', '').replace('_', ' ')}%"] if words else [])
    where = "WHERE g.gig_status='open' AND g.ends_at>%s" + (" AND g.title LIKE %s" if words else "")
    if me.gig:                                     # a requester who blacklisted this worker does not get their applications
        where += " AND NOT EXISTS (SELECT 1 FROM gig_worker_list l WHERE l.requester_user_id=g.created_by_user_id AND l.gig_worker_profile_id=%s AND l.list_type='blacklist')"
        args.append(me.gig)
    rows = db.rows(f"SELECT g.id, g.title, g.description about, g.starts_at, g.ends_at, g.pricing_type unit, g.price_amount price, g.currency_code cur, o.organisation_name org, o.id org_id, "
                   f"(SELECT a.application_status FROM gig_application a WHERE a.gig_request_id=g.id AND a.gig_worker_profile_id=%s) mine FROM gig_request g JOIN organisation o ON o.id=g.requester_organisation_id {where} "
                   "ORDER BY g.starts_at, g.id LIMIT 21 OFFSET %s", (me.gig or 0, *args, off))
    return {"rows": rows[:20], "more": len(rows) > 20}


@route("gig-start", perm="gig.apply", write=True)
def start(me, q, tx):
    """Gig work has its own profile, next to a candidate profile or without one."""
    if me.gig:
        raise Bad("You have a gig profile already.")
    tx.insert("gig_worker_profile", user_account_id=me.id, is_active=True)
    return {"ok": True}


@route("gig-profile", perm="gig.apply")
def profile(me, q, db):
    if not me.gig:
        return {"profile": None}
    return {"profile": db.row("SELECT profile_summary about, default_rate rate, currency_code cur, is_active active, (SELECT AVG(r.rating) FROM gig_rating r JOIN gig_assignment s ON s.id=r.gig_assignment_id JOIN gig_application a ON a.id=s.gig_application_id "
                              "WHERE a.gig_worker_profile_id=w.id) rating FROM gig_worker_profile w WHERE id=%s", (me.gig,)),
            "services": db.rows("SELECT id, service_name name, description about, charge_rate rate, currency_code cur, rate_unit unit FROM gig_service WHERE gig_worker_profile_id=%s ORDER BY id DESC", (me.gig,)),
            "times": db.rows("SELECT id, available_from start, available_to end, availability_status status FROM gig_availability WHERE gig_worker_profile_id=%s AND available_to>%s ORDER BY start LIMIT 50", (me.gig, now())),
            "work": db.rows("SELECT a.id, a.application_status status, a.applied_at, a.proposed_amount price, a.currency_code cur, g.title, g.starts_at, g.ends_at, o.organisation_name org, s.assignment_status job, s.external_handoff_reference ref, "
                            "r.rating, r.review, (SELECT SUM(e.total_amount) FROM gig_earning_reconciliation e WHERE e.gig_assignment_id=s.id) earned FROM gig_application a JOIN gig_request g ON g.id=a.gig_request_id "
                            "JOIN organisation o ON o.id=g.requester_organisation_id LEFT JOIN gig_assignment s ON s.gig_application_id=a.id LEFT JOIN gig_rating r ON r.gig_assignment_id=s.id WHERE a.gig_worker_profile_id=%s ORDER BY a.applied_at DESC LIMIT 50", (me.gig,))}


@route("gig-profile-save", perm="gig.apply", write=True)
def profile_save(me, q, tx):
    rate = amount(q, "rate", "Usual rate", 1, required=False)
    tx.update("gig_worker_profile", need_gig(me), profile_summary=text(q, "about", "About your work", 4000, required=False), default_rate=rate,
              currency_code=choice(q, "currency", "a currency", CURRENCIES) if rate is not None else None, is_active=yes(q, "active"))
    return {"ok": True}


@route("gig-service-add", perm="gig.apply", write=True)
def service_add(me, q, tx):
    if tx.value("SELECT COUNT(*) FROM gig_service WHERE gig_worker_profile_id=%s", (need_gig(me),)) >= 20:
        raise Bad("You can offer up to 20 services.")
    tx.insert("gig_service", gig_worker_profile_id=me.gig, service_name=text(q, "name", "Service", 180), description=text(q, "about", "Description", 1000, required=False), charge_rate=amount(q, "rate", "Rate", 1),
              currency_code=choice(q, "currency", "a currency", CURRENCIES), rate_unit=choice(q, "unit", "how you charge", ("fixed", "hourly", "daily")))
    return {"ok": True}


@route("gig-service-remove", perm="gig.apply", write=True)
def service_remove(me, q, tx):
    if not tx.run("DELETE FROM gig_service WHERE id=%s AND gig_worker_profile_id=%s", (whole(q, "id", "Service"), need_gig(me))):
        raise NotFound("That service is gone already.")
    return {"ok": True}


def span(q):
    a, b = moment(q, "start", "Start"), moment(q, "end", "End")
    if b <= a:
        raise Bad("The end must be after the start.", field="end")
    if b <= now():
        raise Bad("The end is in the past.", field="end")
    return a, b


@route("gig-time-add", perm="gig.apply", write=True)
def time_add(me, q, tx):
    a, b = span(q)
    tx.row("SELECT id FROM gig_worker_profile WHERE id=%s FOR UPDATE", (need_gig(me),))
    if tx.value("SELECT id FROM gig_availability WHERE gig_worker_profile_id=%s AND available_from<%s AND available_to>%s LIMIT 1", (me.gig, b, a)):
        raise Bad("This overlaps a time that is in your list already.", field="start")
    tx.insert("gig_availability", gig_worker_profile_id=me.gig, available_from=a, available_to=b, availability_status=choice(q, "status", "a status", ("available", "tentative", "unavailable")))
    return {"ok": True}


@route("gig-time-remove", perm="gig.apply", write=True)
def time_remove(me, q, tx):
    if not tx.run("DELETE FROM gig_availability WHERE id=%s AND gig_worker_profile_id=%s", (whole(q, "id", "Time"), need_gig(me))):
        raise NotFound("That time is gone already.")
    return {"ok": True}


BUSY = ("SELECT g.id FROM gig_assignment s JOIN gig_application a ON a.id=s.gig_application_id JOIN gig_request g ON g.id=a.gig_request_id "
        "WHERE a.gig_worker_profile_id=%s AND s.assignment_status IN ('accepted','in_progress') AND g.starts_at<%s AND g.ends_at>%s LIMIT 1")


@route("gig-apply", perm="gig.apply", write=True)
def apply(me, q, tx):
    g = tx.row("SELECT id, title, gig_status st, starts_at s, ends_at e, created_by_user_id owner FROM gig_request WHERE id=%s FOR SHARE", (whole(q, "id", "Gig"),))
    if not tx.value("SELECT is_active FROM gig_worker_profile WHERE id=%s", (need_gig(me),)):
        raise Bad("Your gig profile is switched off. Switch it on first.")
    if not g or g["st"] != "open" or g["e"] <= now().isoformat(sep=" "):
        raise Bad("This gig no longer takes applications.")
    if tx.value("SELECT id FROM gig_worker_list WHERE requester_user_id=%s AND gig_worker_profile_id=%s AND list_type='blacklist'", (g["owner"], me.gig)):
        raise Bad("This gig no longer takes applications.")
    if tx.value("SELECT id FROM gig_application WHERE gig_request_id=%s AND gig_worker_profile_id=%s", (g["id"], me.gig)):
        raise Bad("You have applied for this gig already.")
    if tx.value(BUSY, (me.gig, g["e"], g["s"])):
        raise Bad("You have accepted other work at that time.")
    tx.insert("gig_application", gig_request_id=g["id"], gig_worker_profile_id=me.gig, application_status="applied", applied_at=now(), proposed_amount=amount(q, "price", "Your price", 1),
              currency_code=choice(q, "currency", "a currency", CURRENCIES), message=text(q, "message", "Message", 1000, required=False))
    notify(tx, g["owner"], "application_update", f"New application for {g['title']}", page="my-gigs")
    return {"ok": True}


@route("gig-withdraw", perm="gig.apply", write=True)
def withdraw(me, q, tx):
    if not tx.run("UPDATE gig_application SET application_status='withdrawn', updated_by=%s WHERE id=%s AND gig_worker_profile_id=%s AND application_status='applied'", (me.id, whole(q, "id", "Application"), need_gig(me))):
        raise Bad("Only an application that is waiting can be withdrawn.")
    return {"ok": True}


# ---------------------------------------------------------------- the company that asks for the work
@route("my-gigs", perm="gig.post")
def my_gigs(me, q, db):
    rows = db.rows("SELECT g.id, g.title, g.starts_at, g.ends_at, g.pricing_type unit, g.price_amount price, g.currency_code cur, g.gig_status status FROM gig_request g WHERE g.requester_organisation_id=%s ORDER BY g.id DESC LIMIT 40", (need_org(me),))
    ids = [r["id"] for r in rows]
    from .db import marks
    apps = db.rows("SELECT a.id, a.gig_request_id gig, a.application_status status, a.proposed_amount price, a.currency_code cur, a.message, w.id worker, u.display_name name, s.id assignment, s.assignment_status job, s.external_handoff_reference ref, "
                   "r.rating, (SELECT AVG(x.rating) FROM gig_rating x JOIN gig_assignment y ON y.id=x.gig_assignment_id JOIN gig_application z ON z.id=y.gig_application_id WHERE z.gig_worker_profile_id=w.id) stars, "
                   "(SELECT GROUP_CONCAT(l.list_type) FROM gig_worker_list l WHERE l.requester_user_id=%s AND l.gig_worker_profile_id=w.id) lists FROM gig_application a JOIN gig_worker_profile w ON w.id=a.gig_worker_profile_id "
                   f"JOIN user_account u ON u.id=w.user_account_id LEFT JOIN gig_assignment s ON s.gig_application_id=a.id LEFT JOIN gig_rating r ON r.gig_assignment_id=s.id WHERE a.gig_request_id IN ({marks(ids)}) ORDER BY a.applied_at", (me.id, *ids)) if ids else []
    return {"rows": rows, "applications": apps, "lists": db.rows("SELECT l.id, l.list_type kind, l.note, u.display_name name, w.id worker FROM gig_worker_list l JOIN gig_worker_profile w ON w.id=l.gig_worker_profile_id JOIN user_account u ON u.id=w.user_account_id "
                                                                "WHERE l.requester_user_id=%s ORDER BY l.id DESC LIMIT 50", (me.id,))}


@route("gig-post", perm="gig.post", write=True)
def post(me, q, tx):
    active_org(me)
    if me.org["ver"] != "verified":
        raise Bad("Your company is not verified yet, so it cannot post gigs.", code="unverified")
    a, b = span(q)
    if a < now() - dt.timedelta(minutes=5):
        raise Bad("The start is in the past.", field="start")
    g = tx.insert("gig_request", requester_organisation_id=me.org_id, created_by_user_id=me.id, title=text(q, "title", "Title", 200, low=3), description=text(q, "about", "Description", 20000, low=20), starts_at=a, ends_at=b,
                  pricing_type=choice(q, "unit", "how you pay", ("fixed", "hourly", "daily", "project")), price_amount=amount(q, "price", "Price", 1), currency_code=choice(q, "currency", "a currency", CURRENCIES), gig_status="open")
    tx.audit("gig_request.create", "gig_request", g)
    return {"id": g}


def _gig(tx, me, gid):
    g = tx.row("SELECT id, title, gig_status st, starts_at s, ends_at e, requester_organisation_id org FROM gig_request WHERE id=%s FOR UPDATE", (gid,))
    if not g or g["org"] != need_org(me):
        raise NotFound("This gig does not belong to your company.")
    return g


@route("gig-cancel", perm="gig.post", write=True)
def cancel(me, q, tx):
    g = _gig(tx, me, whole(q, "id", "Gig"))
    if g["st"] != "open":
        raise Bad("Only an open gig can be cancelled.")
    tx.update("gig_request", g["id"], gig_status="cancelled")
    for w in tx.rows("SELECT w.user_account_id uid FROM gig_application a JOIN gig_worker_profile w ON w.id=a.gig_worker_profile_id WHERE a.gig_request_id=%s AND a.application_status='applied'", (g["id"],)):
        notify(tx, w["uid"], "application_update", f"{g['title']} was cancelled", page="gig-profile")
    tx.run("UPDATE gig_application SET application_status='rejected', updated_by=%s WHERE gig_request_id=%s AND application_status='applied'", (me.id, g["id"]))
    tx.audit("gig_request.cancel", "gig_request", g["id"])
    return {"ok": True}


@route("gig-answer", perm="gig.post", write=True)
def answer(me, q, tx):
    """Accept or reject a worker. The gig and the worker are both locked, so a worker cannot be booked twice for the same time."""
    aid = whole(q, "id", "Application")
    gid = tx.value("SELECT gig_request_id FROM gig_application WHERE id=%s", (aid,))
    g = _gig(tx, me, gid or 0)
    a = tx.row("SELECT a.id, a.application_status st, a.gig_worker_profile_id w, w.user_account_id uid FROM gig_application a JOIN gig_worker_profile w ON w.id=a.gig_worker_profile_id WHERE a.id=%s FOR UPDATE", (aid,))
    if a["st"] != "applied" or g["st"] != "open":
        raise Bad("This application is answered already.")
    if q.get("accept") is not True:
        tx.update("gig_application", a["id"], application_status="rejected")
        tx.audit("gig_application.reject", "gig_application", a["id"])
        notify(tx, a["uid"], "application_update", f"{g['title']}: someone else was chosen", page="gig-profile")
        return {"ok": True}
    if tx.value(BUSY, (a["w"], g["e"], g["s"])):
        tx.audit("gig_assignment.overlap_blocked", "gig_application", a["id"], "rejected", gig=g["id"])
        raise Bad("This worker is booked for other work at that time.", keep=True)
    tx.update("gig_application", a["id"], application_status="accepted")
    ref = "WEB-" + secrets.token_hex(8).upper()
    s = tx.insert("gig_assignment", gig_application_id=a["id"], assignment_status="accepted", external_handoff_reference=ref, external_status="handed_over")
    tx.update("gig_request", g["id"], gig_status="in_progress")
    for o in tx.rows("SELECT w.user_account_id uid FROM gig_application x JOIN gig_worker_profile w ON w.id=x.gig_worker_profile_id WHERE x.gig_request_id=%s AND x.application_status='applied'", (g["id"],)):
        notify(tx, o["uid"], "application_update", f"{g['title']}: someone else was chosen", page="gig-profile")
    tx.run("UPDATE gig_application SET application_status='rejected', updated_by=%s WHERE gig_request_id=%s AND application_status='applied'", (me.id, g["id"]))
    tx.audit("gig_assignment.create", "gig_assignment", s, gig=g["id"])
    notify(tx, a["uid"], "application_update", f"You got the gig: {g['title']}", page="gig-profile")
    return {"ref": ref}


@route("gig-finish", perm="gig.post", write=True)
def finish(me, q, tx):
    s = tx.row("SELECT s.id, s.assignment_status st, a.gig_request_id gig, w.user_account_id uid FROM gig_assignment s JOIN gig_application a ON a.id=s.gig_application_id JOIN gig_worker_profile w ON w.id=a.gig_worker_profile_id WHERE s.id=%s FOR UPDATE", (whole(q, "id", "Work"),))
    g = _gig(tx, me, s["gig"] if s else 0)
    if s["st"] not in ("accepted", "in_progress"):
        raise Bad("This work is finished already.")
    if g["s"] > now().isoformat(sep=" "):
        raise Bad("This work has not started yet.")
    tx.run("UPDATE gig_assignment SET assignment_status='completed', external_status='closed', started_at=COALESCE(started_at,%s), completed_at=%s, updated_by=%s WHERE id=%s", (g["s"], now(), me.id, s["id"]))
    tx.update("gig_request", g["id"], gig_status="completed")
    tx.audit("gig_assignment.complete", "gig_assignment", s["id"])
    notify(tx, s["uid"], "application_update", f"{g['title']} is finished", page="gig-profile")
    return {"ok": True}


@route("gig-rate", perm="gig.post", write=True)
def rate(me, q, tx):
    s = tx.row("SELECT s.id, s.assignment_status st, a.gig_request_id gig FROM gig_assignment s JOIN gig_application a ON a.id=s.gig_application_id WHERE s.id=%s FOR UPDATE", (whole(q, "id", "Work"),))
    _gig(tx, me, s["gig"] if s else 0)
    if s["st"] != "completed":
        raise Bad("Finish the work first, then rate it.")
    if tx.value("SELECT id FROM gig_rating WHERE gig_assignment_id=%s", (s["id"],)):
        raise Bad("This work is rated already.")
    tx.insert("gig_rating", gig_assignment_id=s["id"], requester_user_id=me.id, rating=whole(q, "rating", "Rating", 1, 5), review=text(q, "review", "Review", 1000, required=False))
    return {"ok": True}


@route("gig-list", perm="gig.post", write=True)
def lists(me, q, tx):
    """Favourites and blacklist. A worker is on one of the two at most."""
    w, kind = whole(q, "worker", "Worker"), choice(q, "kind", "a list", ("favourite", "blacklist", "none"))
    if not tx.value("SELECT 1 FROM gig_application a JOIN gig_request g ON g.id=a.gig_request_id WHERE a.gig_worker_profile_id=%s AND g.requester_organisation_id=%s LIMIT 1", (w, need_org(me))):
        raise NotFound("This worker has not applied to your company.")
    tx.run("DELETE FROM gig_worker_list WHERE requester_user_id=%s AND gig_worker_profile_id=%s", (me.id, w))
    if kind != "none":
        tx.insert("gig_worker_list", requester_user_id=me.id, gig_worker_profile_id=w, list_type=kind)
    tx.audit("gig_worker_list." + kind, "gig_worker_profile", w)
    return {"ok": True}
