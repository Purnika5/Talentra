"""Pages for admins. Every change is written to the audit trail."""
from __future__ import annotations

import json

from .core import Bad, Forbidden, NotFound, choice, notify, route, text, whole
from .db import now, starts


@route("orgs", perm="org.verify")
def orgs(me, q, db):
    status, name = choice(q, "status", "a status", ("pending", "verified", "rejected", "expired"), required=False) or "pending", str(q.get("q") or "").strip()[:80]
    match, args = starts(db, "organisation", "o.organisation_name", name) if name else ("o.verification_status=%s", [status])
    rows = db.rows("SELECT o.id, o.organisation_name name, o.organisation_type kind, o.website, i.industry_name industry, o.verification_status ver, o.account_status st, o.created_at FROM organisation o LEFT JOIN industry i ON i.id=o.industry_id "
                   "WHERE o.deleted_at IS NULL AND " + match + " ORDER BY o.id DESC LIMIT 50", args)
    for r in rows:
        r["ids"] = [{"kind": x["k"].upper(), "status": x["s"], "end": x["t"][-4:] if x["t"].startswith("hmac256:") else None} for x in
                    db.rows("SELECT identifier_type k, identifier_token t, verification_status s FROM organisation_identifier WHERE organisation_id=%s", (r["id"],))]
    return {"rows": rows}


@route("org-verify", perm="org.verify", write=True)
def org_verify(me, q, tx):
    oid, to = whole(q, "id", "Company"), choice(q, "to", "an answer", ("verified", "rejected"))
    o = tx.row("SELECT organisation_name name, verification_status st FROM organisation WHERE id=%s AND deleted_at IS NULL FOR UPDATE", (oid,))
    if not o:
        raise NotFound("This company does not exist.")
    why = text(q, "reason", "Reason", 500, required=to == "rejected")
    tx.update("organisation", oid, verification_status=to)
    tx.run("UPDATE organisation_identifier SET verification_status=%s, verified_at=%s, updated_by=%s WHERE organisation_id=%s AND verification_status='pending'", (to, now() if to == "verified" else None, me.id, oid))
    tx.audit("organisation.verify" if to == "verified" else "organisation.reject", "organisation", oid, old=o["st"], reason=why)
    for u in tx.rows("SELECT user_account_id id FROM organisation_user WHERE organisation_id=%s AND is_account_admin AND valid_to IS NULL LIMIT 10", (oid,)):
        notify(tx, u["id"], "system_announcement", f"{o['name']} is verified. You can publish jobs now." if to == "verified" else f"{o['name']} was not verified.", text=why, page="company")
    return {"ok": True}


@route("org-status", perm="org.verify", write=True)
def org_status(me, q, tx):
    oid, to = whole(q, "id", "Company"), choice(q, "to", "a status", ("active", "suspended"))
    if not tx.value("SELECT id FROM organisation WHERE id=%s AND deleted_at IS NULL FOR UPDATE", (oid,)):
        raise NotFound("This company does not exist.")
    tx.update("organisation", oid, account_status=to)
    tx.audit("organisation.activate" if to == "active" else "organisation.suspend", "organisation", oid, reason=text(q, "reason", "Reason", 500, required=to == "suspended"))
    return {"ok": True}


@route("users", perm="user.block")
def users(me, q, db):
    staff(me)
    w = str(q.get("q") or "").strip()[:254]
    if len(w) < 2:
        return {"rows": []}
    by, v = ("u.id=%s", w) if w.isdigit() and len(w) < 12 else ("u.email=%s", w.lower()) if "@" in w else ("u.phone_e164=%s", w) if w.startswith("+") else starts(db, "user_account", "u.display_name", w)
    return {"rows": db.rows("SELECT u.id, u.display_name name, u.email, u.account_status st, u.last_login_at seen, (SELECT GROUP_CONCAT(ar.role_name SEPARATOR ', ') FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ur.user_account_id=u.id) roles "
                            f"FROM user_account u WHERE u.deleted_at IS NULL AND {by} LIMIT 30", v if isinstance(v, list) else [v])}


def staff(me):
    """Candidates hold the permission user.block too, for their own block list. Managing accounts is for staff."""
    if not me.staff:
        raise Forbidden("This page is for admins.")


@route("user-status", perm="user.block", write=True)
def user_status(me, q, tx):
    staff(me)
    uid, to = whole(q, "id", "User"), choice(q, "to", "a status", ("active", "suspended"))
    u = tx.row("SELECT account_status st, (SELECT COUNT(*) FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ur.user_account_id=u.id AND ar.role_code IN ('admin','super_admin')) staff FROM user_account u WHERE id=%s AND deleted_at IS NULL FOR UPDATE", (uid,))
    if not u:
        raise NotFound("This account does not exist.")
    if uid == me.id or (u["staff"] and "super_admin" not in me.roles):
        raise Forbidden("Only a super admin can change another admin, and nobody can change themselves.")
    tx.update("user_account", uid, account_status=to)
    if to == "suspended":
        tx.run("UPDATE user_session SET revoked_at=%s WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (now(), uid))
    tx.audit("user_account.activate" if to == "active" else "user_account.suspend", "user_account", uid, old=u["st"], reason=text(q, "reason", "Reason", 500, required=to == "suspended"))
    return {"ok": True}


@route("audit", perm="audit.read")
def audit(me, q, db):
    """Newest first by id. Filtering by person or record uses the table's own indexes."""
    where, args = ["1=1"], []
    for name, sql in (("actor", "e.actor_user_id=%s"), ("record", "e.entity_id=%s"), ("before", "e.id<%s")):
        v = whole(q, name, name.capitalize(), required=False)
        if v is not None:
            where.append(sql)
            args.append(v)
    kind = str(q.get("entity") or "")
    if kind:
        where.append("e.entity_name=%s")
        args.append(kind[:100])
    rows = db.rows(f"SELECT e.id, e.event_time at, e.action_code action, e.entity_name entity, e.entity_id record, e.outcome, e.details, INET6_NTOA(e.ip_address) ip, u.display_name name, e.actor_user_id actor FROM audit_event e "
                   f"LEFT JOIN user_account u ON u.id=e.actor_user_id WHERE {' AND '.join(where)} ORDER BY e.id DESC LIMIT 50", args)
    for r in rows:
        r["details"] = json.loads(r["details"]) if r["details"] else None
    return {"rows": rows}


@route("all-tickets", perm="support.manage")
def tickets(me, q, db):
    st = choice(q, "status", "a status", ("open", "in_progress", "resolved", "closed"), required=False) or "open"
    return {"rows": db.rows("SELECT t.id, t.subject, t.description text, t.ticket_status status, t.priority_code priority, t.created_at, u.display_name name FROM support_ticket t JOIN user_account u ON u.id=t.user_account_id "
                            "WHERE t.ticket_status=%s ORDER BY FIELD(t.priority_code,'urgent','high','normal','low'), t.id DESC LIMIT 50", (st,))}


@route("ticket-status", perm="support.manage", write=True)
def ticket_status(me, q, tx):
    t = tx.row("SELECT id, subject, user_account_id uid, ticket_status st FROM support_ticket WHERE id=%s FOR UPDATE", (whole(q, "id", "Ticket"),))
    to = choice(q, "to", "a status", ("in_progress", "resolved", "closed"))
    if not t:
        raise NotFound("This ticket does not exist.")
    tx.update("support_ticket", t["id"], ticket_status=to, assigned_to_user_id=me.id, **({"resolved_at": now()} if to in ("resolved", "closed") else {}))
    reply = text(q, "reply", "Answer", 1000, required=to == "resolved")
    tx.audit("support_ticket." + to, "support_ticket", t["id"])
    if to != t["st"]:
        notify(tx, t["uid"], "system_announcement", f"Your ticket is {to.replace('_', ' ')}: {t['subject']}", text=reply, page="support")
    return {"ok": True}


# ---------------------------------------------------------------- fixed lists
LISTS = {"city": "name", "job_role": "role_name", "skill": "skill_name", "industry": "industry_name", "qualification": "qualification_name"}


@route("master", perm="admin.manage_master_data")
def master(me, q, db):
    t = choice(q, "table", "a list", LISTS)
    return {"rows": db.rows(f"SELECT id, {LISTS[t]} name, is_active active FROM {t} ORDER BY {LISTS[t]} LIMIT 500")}


@route("master-switch", perm="admin.manage_master_data", write=True)
def master_switch(me, q, tx):
    """Entries are switched off, never deleted, because old rows still point to them."""
    t, i = choice(q, "table", "a list", LISTS), whole(q, "id", "Entry")
    on = q.get("on") is True
    if not tx.value(f"SELECT id FROM {t} WHERE id=%s", (i,)):
        raise NotFound("This entry does not exist.")
    tx.update(t, i, is_active=on)
    tx.audit("master_data.switch", t, i, active=on)
    return {"ok": True}
