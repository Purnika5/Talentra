"""The rules every request goes through: who is asking, what they may do, and how form values are checked."""
from __future__ import annotations

import datetime as dt
import re

ROUTES = {}


class SiteError(Exception):
    """An error with a message for the person. `keep` saves the log rows written before it."""
    status = 400

    def __init__(self, message, keep=False, code=None, field=None):
        super().__init__(message)
        self.keep, self.code, self.field = keep, code, field


class Bad(SiteError):
    pass


class NeedLogin(SiteError):
    status = 401


class Forbidden(SiteError):
    status = 403


class NotFound(SiteError):
    status = 404


def route(name, perm=None, open_to_all=False, write=False):
    """Register one address. `perm` is a permission code (or several, any of them) from the tables role_permission and permission.
    The check happens in server.py before the function runs, so hiding a button is never the only protection."""
    def add(fn):
        ROUTES[name] = {"fn": fn, "perm": (perm,) if isinstance(perm, str) else perm, "open": open_to_all, "write": write}
        return fn
    return add


class Person:
    """The signed-in user, or a guest when `id` is None."""

    def __init__(self, id=None, name=None, roles=(), perms=(), org=None, candidate=None, gig=None, lang="en", session=None):
        self.id, self.name, self.roles, self.perms = id, name, set(roles), set(perms)
        self.org, self.candidate, self.gig, self.lang, self.session = org, candidate, gig, lang, session

    def can(self, *codes):
        return any(c in self.perms for c in codes)

    @property
    def org_id(self):
        return self.org["id"] if self.org else 0

    @property
    def staff(self):
        return bool(self.roles & {"admin", "super_admin"})


def need_org(me):
    if not me.org:
        raise Forbidden("Your account does not belong to a company.")
    return me.org["id"]


def need_candidate(me):
    if not me.candidate:
        raise Forbidden("This needs a candidate profile.")
    return me.candidate


# ---------------------------------------------------------------- form values
def text(q, name, label, top, required=True, low=1):
    v = q.get(name)
    v = re.sub(r"[ \t]+", " ", v).strip() if isinstance(v, str) else ""
    if "\x00" in v:
        raise Bad(f"{label} has a character that is not allowed.", field=name)
    if not v:
        if required:
            raise Bad(f"{label} is missing.", field=name)
        return None                               # missing is stored as NULL, never as an empty text
    if len(v) < low:
        raise Bad(f"{label} needs at least {low} characters.", field=name)
    if len(v) > top:
        raise Bad(f"{label} can have up to {top} characters.", field=name)
    return v


def whole(q, name, label, low=0, top=2 ** 53, required=True):
    v = q.get(name)
    if v is None or v == "":
        if required:
            raise Bad(f"{label} is missing.", field=name)
        return None
    if isinstance(v, bool) or not re.fullmatch(r"\d{1,16}", str(v)):
        raise Bad(f"{label} must be a whole number.", field=name)
    v = int(v)
    if not low <= v <= top:
        raise Bad(f"{label} must be between {low} and {top}.", field=name)
    return v


def amount(q, name, label, low=0, top=999_999_999_999, required=True):
    """Money as text with up to two decimals, so it never passes through a floating point number."""
    v = str(q.get(name) if q.get(name) is not None else "").replace(",", "").strip()
    if not v:
        if required:
            raise Bad(f"{label} is missing.", field=name)
        return None
    if not re.fullmatch(r"\d{1,12}(\.\d{1,2})?", v):
        raise Bad(f"{label} must be an amount such as 25000 or 25000.50.", field=name)
    from decimal import Decimal
    d = Decimal(v)
    if not low <= d <= top:
        raise Bad(f"{label} must be between {low} and {top}.", field=name)
    return d


def day(q, name, label, required=True):
    v = q.get(name) or ""
    if not v:
        if required:
            raise Bad(f"{label} is missing.", field=name)
        return None
    try:
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", v):
            raise ValueError
        d = dt.date.fromisoformat(v)
    except (ValueError, TypeError):
        raise Bad(f"{label} is not a valid date.", field=name) from None
    if not 1900 <= d.year <= 2100:
        raise Bad(f"{label} is not a valid date.", field=name)
    return d


def moment(q, name, label):
    """A time from the page. The browser sends it in UTC, ending in Z."""
    v = q.get(name) or ""
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?Z", v):
        raise Bad(f"{label} is missing.", field=name)
    try:
        return dt.datetime.fromisoformat(v.rstrip("Z").split(".")[0])
    except ValueError:
        raise Bad(f"{label} is not a valid time.", field=name) from None


def in_order(start, end, message, field):
    if start and end and end < start:
        raise Bad(message, field=field)


def choice(q, name, label, options, required=True):
    v = q.get(name)
    if v in (None, "") and not required:
        return None
    if v not in options:
        raise Bad(f"Choose {label} from the list.", field=name)
    return v


def yes(q, name):
    return q.get(name) in (True, "true", "1", "on", 1)


def id_list(q, name, top=20):
    v = q.get(name) or []
    if not isinstance(v, list) or len(v) > top or not all(re.fullmatch(r"\d{1,16}", str(x)) for x in v):
        raise Bad(f"Choose up to {top} from the list.", field=name)
    return list(dict.fromkeys(int(x) for x in v))


def lookup(tx, table, value, label, field, required=True):
    """The id must exist and be active in a lookup table, so free text never replaces a fixed choice."""
    if not value:
        if required:
            raise Bad(f"Choose {label} from the list.", field=field)
        return None
    if not tx.value(f"SELECT id FROM {table} WHERE id=%s AND is_active", (value,)):
        raise Bad(f"Choose {label} from the list.", field=field)
    return value


def email(q, name="email"):
    v = text(q, name, "Email address", 254).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+", v):
        raise Bad("That email address is not complete.", field=name)
    return v


def phone(q, country, name="phone"):
    """Returns the number in E.164 form, for example +919876543210."""
    raw = re.sub(r"[\s()-]", "", q.get(name) or "")
    code = country["phone_code"].lstrip("+")
    if raw.startswith("+"):
        if not raw.startswith("+" + code):
            raise Bad(f"The number does not start with +{code}, the code of {country['name']}.", field=name)
        raw = raw[1 + len(code):]
    raw = raw.lstrip("0") if raw.isascii() else ""
    rule = {"91": r"[6-9]\d{9}", "1": r"[2-9]\d{9}", "44": r"\d{9,10}"}.get(code, rf"\d{{4,{15 - len(code)}}}")
    if not re.fullmatch(rule, raw):
        raise Bad(f"That is not a valid mobile number for {country['name']}.", field=name)
    return f"+{code}{raw}"


# ---------------------------------------------------------------- shared steps
def notify(tx, user_id, kind, title, **payload):
    """Put a message in the person's notification list."""
    n = tx.insert("notification", notification_type=kind, title=title[:200], payload=payload or None)
    stamp = _now()
    tx.insert("notification_delivery", notification_id=n, user_account_id=user_id, provider_code="in_app", delivery_status="delivered",
              attempt_count=1, queued_at=stamp, delivered_at=stamp)


def _now():
    from .db import now
    return now()


def wallet_of(tx, user_id, lock=True):
    w = tx.row("SELECT id, currency_code cur, wallet_status st FROM wallet WHERE user_account_id=%s" + (" FOR UPDATE" if lock else ""), (user_id,))
    if not w:
        tx.insert("wallet", user_account_id=user_id, currency_code="INR", wallet_status="active")
        return wallet_of(tx, user_id, lock)
    w["balance"] = tx.value("SELECT COALESCE(SUM(IF(entry_type='debit',-amount,amount)),0) FROM wallet_ledger WHERE wallet_id=%s", (w["id"],))
    return w


PRICES = {"job_posting": 100, "profile_download": 50, "bulk_outreach": 5}       # rupees; outreach is for each person


def spend(tx, me, usage, rupees, ref_type, ref_id):
    """Take money from the wallet. The wallet row is locked, so two purchases at once cannot overdraw it. The ledger only grows."""
    import uuid
    w = wallet_of(tx, me.id)
    if w["st"] != "active":
        raise Bad("Your wallet is not active.")
    if w["balance"] < rupees:
        raise Bad(f"This costs ₹{rupees}, and your wallet has ₹{w['balance']:,.0f}. Add money in Wallet first.", code="wallet")
    entry = tx.insert("wallet_ledger", wallet_id=w["id"], entry_type="debit", amount=rupees, currency_code=w["cur"], reference_type=ref_type,
                      reference_id=ref_id, idempotency_key=f"web-{uuid.uuid4()}", entry_time=_now())
    tx.insert("credit_consumption", wallet_id=w["id"], actor_user_id=me.id, usage_type=usage, credits_used=round(rupees / 5, 2),
              reference_type=ref_type, reference_id=ref_id, consumed_at=_now())
    return entry
