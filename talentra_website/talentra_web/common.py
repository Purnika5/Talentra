"""What everybody has: notifications, support, questions and answers, and the wallet."""
from __future__ import annotations

import json
import re

from .core import PRICES, Bad, amount, choice, need_org, route, text, wallet_of, whole
from .db import now


@route("notifications")
def notifications(me, q, db):
    rows = db.rows("SELECT d.id, n.notification_type kind, n.title, n.payload, d.delivery_status='read' seen, d.queued_at at FROM notification_delivery d JOIN notification n ON n.id=d.notification_id WHERE d.user_account_id=%s "
                   "AND d.delivery_status IN ('delivered','read') ORDER BY d.queued_at DESC, d.id DESC LIMIT 50", (me.id,))
    for r in rows:
        p = json.loads(r.pop("payload") or "{}") or {}
        page = p.get("page")
        r.update(text=p.get("text"), page=page if isinstance(page, str) and re.fullmatch(r"[a-z-]+(/\d+)?", page) else None, sender=p.get("sender"), company=p.get("company"))
    return {"rows": rows}


def unread(db, uid):
    return db.value("SELECT COUNT(*) FROM (SELECT 1 FROM notification_delivery WHERE user_account_id=%s AND delivery_status='delivered' LIMIT 100) x", (uid,))


@route("notifications-read", write=True)
def notifications_read(me, q, tx):
    tx.run("UPDATE notification_delivery SET delivery_status='read', updated_by=%s WHERE user_account_id=%s AND delivery_status='delivered'", (me.id, me.id))
    return {"ok": True}


# ---------------------------------------------------------------- support
@route("faqs", open_to_all=True)
def faqs(me, q, db):
    """In the person's language where it exists, otherwise in English."""
    rows = db.rows("SELECT f.question, f.answer, f.category, l.language_code lang FROM faq f LEFT JOIN language l ON l.id=f.language_id WHERE f.is_published ORDER BY f.category, f.id")
    mine = [r for r in rows if r["lang"] == q.get("lang")]
    return {"rows": mine or [r for r in rows if r["lang"] in ("en", None)]}


@route("tickets")
def tickets(me, q, db):
    return {"rows": db.rows("SELECT id, subject, description text, ticket_status status, priority_code priority, created_at, resolved_at FROM support_ticket WHERE user_account_id=%s ORDER BY id DESC LIMIT 30", (me.id,))}


@route("ticket-add", write=True)
def ticket_add(me, q, tx):
    body = text(q, "text", "What happened", 5000, low=10)
    if re.search(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", body):
        raise Bad("That looks like a card or account number. Please leave it out: support never needs it.", field="text")
    if tx.value("SELECT COUNT(*) FROM support_ticket WHERE user_account_id=%s AND ticket_status IN ('open','in_progress')", (me.id,)) >= 10:
        raise Bad("You have 10 open tickets. Wait for an answer first.")
    t = tx.insert("support_ticket", user_account_id=me.id, subject=text(q, "subject", "Subject", 200, low=3), description=body, ticket_status="open", priority_code=choice(q, "priority", "how urgent it is", ("low", "normal", "high", "urgent")))
    return {"id": t}


# ---------------------------------------------------------------- wallet
@route("wallet", perm=("wallet.recharge", "job.post", "candidate.download_profile"))
def wallet(me, q, db):
    w = db.row("SELECT id, currency_code cur, wallet_status st, (SELECT COALESCE(SUM(IF(entry_type='debit',-amount,amount)),0) FROM wallet_ledger l WHERE l.wallet_id=w.id) balance FROM wallet w WHERE user_account_id=%s", (me.id,))
    return {"wallet": w or {"balance": 0, "cur": "INR", "st": "active"}, "prices": PRICES, "can_add": me.can("wallet.recharge"),
            "rows": db.rows("SELECT entry_type kind, amount, currency_code cur, reference_type ref, entry_time at FROM wallet_ledger WHERE wallet_id=%s ORDER BY entry_time DESC, id DESC LIMIT 40", (w["id"],)) if w else [],
            "invoices": db.rows("SELECT i.invoice_number number, i.issued_at at, i.total_amount amount, i.currency_code cur FROM invoice i JOIN payment_order p ON p.id=i.payment_order_id WHERE p.user_account_id=%s ORDER BY i.issued_at DESC, i.id DESC LIMIT 10", (me.id,)),
            "team": db.rows("SELECT u.id, u.display_name name FROM organisation_user m JOIN user_account u ON u.id=m.user_account_id JOIN wallet w ON w.user_account_id=u.id WHERE m.organisation_id=%s AND m.valid_to IS NULL AND u.id<>%s ORDER BY name LIMIT 100", (me.org_id, me.id))
            if me.org and me.can("wallet.recharge") else []}


@route("wallet-add", perm="wallet.recharge", write=True)
def wallet_add(me, q, tx):
    """A test payment: no gateway and no card details. The key from the page makes a repeated click count once.
    An employer can also pay into the wallet of a recruiter in the same company."""
    key, sum_, who = str(q.get("key") or ""), amount(q, "amount", "Amount", 100, 100_000), whole(q, "for", "Person", required=False) or me.id
    if not re.fullmatch(r"[A-Za-z0-9-]{16,60}", key):
        raise Bad("Reload the page and try again.")
    if who != me.id and not tx.value("SELECT 1 FROM organisation_user WHERE organisation_id=%s AND user_account_id=%s AND valid_to IS NULL", (need_org(me), who)):
        raise Bad("That person is not in your company.", field="for")
    w = wallet_of(tx, who)
    if tx.value("SELECT id FROM payment_order WHERE idempotency_key=%s", (f"{me.id}-{key}",)):
        return {"balance": w["balance"], "again": True}
    if w["st"] != "active":
        raise Bad("This wallet is not active.")
    p = tx.insert("payment_order", user_account_id=me.id, gateway_code="test", gateway_reference=f"TEST-{me.id}-{key}", amount=sum_, currency_code=w["cur"], payment_status="paid", idempotency_key=f"{me.id}-{key}", paid_at=now())
    tx.insert("invoice", payment_order_id=p, invoice_number=f"WEB-{now():%Y}-{p:010d}", issued_at=now(), total_amount=sum_, currency_code=w["cur"], invoice_status="issued")
    tx.insert("wallet_ledger", wallet_id=w["id"], entry_type="credit", amount=sum_, currency_code=w["cur"], reference_type="payment_order", reference_id=p, idempotency_key=f"web-pay-{p}", entry_time=now())
    tx.audit("wallet.recharge", "wallet", w["id"], payment=p, test=True)
    return {"balance": w["balance"] + float(sum_)}
