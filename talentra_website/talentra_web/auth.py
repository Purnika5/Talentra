"""Registration, login, sessions and devices."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import os
import secrets

from .core import Bad, Forbidden, NeedLogin, NotFound, Person, choice, day, email, lookup, need_org, notify, phone, route, text, whole, yes
from . import vault
from .db import marks, now

IDLE = dt.timedelta(hours=12)              # a session without activity for this long has expired and no longer counts
DEFAULT_DEVICES = 2                        # for people without a company licence
TRIES, PAUSE = 5, dt.timedelta(minutes=15)
N, R, P = 2 ** 14, 8, 1
SITE_KEY = b""                             # set by server.py; turns tax numbers into tokens


def hash_password(password):
    salt = os.urandom(16)
    return f"scrypt${N}${R}${P}${salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P, dklen=32).hex()}"


NOBODY = hash_password(secrets.token_hex(8))


def check_password(password, stored):
    """The generated sample accounts hold placeholders that never match, so they cannot log in."""
    try:
        kind, n, r, p, salt, want = stored.split("$")
        if kind != "scrypt":
            raise ValueError
        got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(got.hex(), want)
    except (ValueError, AttributeError):
        hashlib.scrypt(password.encode(), salt=b"0" * 16, n=N, r=R, p=P, dklen=32)
        return False


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def tax_token(value):
    """Tax and registration numbers are never stored in clear: a keyed token, plus the last four characters to recognise them."""
    return f"hmac256:{hmac.new(SITE_KEY, value.encode(), hashlib.sha256).hexdigest()}:{value[-4:]}"


def new_password(q, name="password"):
    v = q.get(name) or ""
    if not isinstance(v, str) or len(v) < 10:
        raise Bad("The password needs at least 10 characters.", field=name)
    if len(v) > 200:
        raise Bad("The password can have up to 200 characters.", field=name)
    if v.lower() in (str(q.get("email", "")).lower(), "password123", "1234567890", "qwertyuiop"):
        raise Bad("That password is too easy to guess.", field=name)
    return v


# ---------------------------------------------------------------- who is asking
def person(db, token):
    """Look up the session behind the cookie. Expired, ended and revoked sessions make a guest."""
    if not token:
        return guest(db)
    s = db.row("SELECT s.id, s.last_activity_at seen, u.id uid, u.display_name name, l.language_code lang FROM user_session s "
               "JOIN user_account u ON u.id=s.user_account_id LEFT JOIN language l ON l.id=u.preferred_language_id "
               "WHERE s.session_token_hash=%s AND s.ended_at IS NULL AND s.revoked_at IS NULL AND s.last_activity_at>%s "
               "AND u.account_status='active' AND u.deleted_at IS NULL", (sha(token), now() - IDLE))
    if not s:
        return guest(db)
    uid = s["uid"]
    if dt.datetime.fromisoformat(s["seen"]) < now() - dt.timedelta(minutes=1):
        with db.tx(uid) as tx:
            tx.run("UPDATE user_session SET last_activity_at=%s WHERE id=%s", (now(), s["id"]))
    roles = [r["c"] for r in db.rows("SELECT ar.role_code c FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ur.user_account_id=%s", (uid,))]
    org = db.row("SELECT o.id, o.organisation_name name, o.verification_status ver, o.account_status st, o.organisation_type type, m.is_account_admin admin "
                 "FROM organisation_user m JOIN organisation o ON o.id=m.organisation_id WHERE m.user_account_id=%s AND o.deleted_at IS NULL "
                 "AND m.valid_from<=%s AND (m.valid_to IS NULL OR m.valid_to>%s) ORDER BY m.valid_from DESC LIMIT 1", (uid, now(), now()))
    return Person(uid, s["name"], roles, permissions(db, roles), org,
                  db.value("SELECT id FROM candidate_profile WHERE user_account_id=%s AND deleted_at IS NULL", (uid,)),
                  db.value("SELECT id FROM gig_worker_profile WHERE user_account_id=%s", (uid,)), s["lang"] or "en", s["id"])


def permissions(db, roles):
    if not roles:
        return []
    return [r["c"] for r in db.rows("SELECT DISTINCT p.permission_code c FROM access_role ar JOIN role_permission rp ON rp.access_role_id=ar.id "
                                    f"JOIN permission p ON p.id=rp.permission_id WHERE ar.role_code IN ({marks(roles)})", roles)]


def guest(db):
    return Person(roles=["guest"], perms=permissions(db, ["guest"]))


# ---------------------------------------------------------------- login and logout
def device_limit(tx, uid):
    lic = tx.row("SELECT l.max_devices_per_user n FROM licence_seat s JOIN subscription_licence l ON l.id=s.subscription_licence_id "
                 "WHERE s.user_account_id=%s AND s.released_at IS NULL AND l.licence_status='active' ORDER BY l.max_devices_per_user DESC LIMIT 1", (uid,))
    return lic["n"] if lic else DEFAULT_DEVICES


def attempt(tx, uid, address, ok, reason=None):
    tx.insert("login_attempt", user_account_id=uid, attempted_email=address, attempted_at=now(), success=ok, ip_address=tx.ip, failure_reason=reason)


def login(tx, q, device):
    """Check the password, then open a session if the licence still allows one more device.

    The user's row is locked first, so two logins at the same moment are counted one after the other. A session counts
    while it is not ended, not revoked, and was used in the last 12 hours. Logging out, ending it from another device,
    or 12 idle hours frees the place."""
    address, password = email(q), q.get("password") or ""
    wrong = "The email address or the password is not right."
    u = tx.row("SELECT u.id, u.account_status st, u.deleted_at gone, c.password_hash pw FROM user_account u LEFT JOIN credential c ON c.user_account_id=u.id "
               "AND c.is_active WHERE u.email=%s FOR UPDATE", (address,))
    if not u:
        check_password(password, NOBODY)
        attempt(tx, None, address, False, "unknown_account")
        raise Bad(wrong, keep=True)
    tx.actor = u["id"]
    fails = tx.value("SELECT COUNT(*) FROM login_attempt WHERE user_account_id=%s AND failure_reason='bad_password' AND attempted_at>%s AND id>COALESCE("
                     "(SELECT MAX(x.id) FROM login_attempt x WHERE x.user_account_id=%s AND x.success),0)", (u["id"], now() - PAUSE, u["id"]))
    if fails >= TRIES:
        attempt(tx, u["id"], address, False, "account_locked")
        raise Bad("Too many wrong passwords. Wait 15 minutes, then try again.", keep=True)
    if not check_password(password, u["pw"] or NOBODY) or u["gone"]:
        attempt(tx, u["id"], address, False, "bad_password")
        raise Bad(wrong, keep=True)
    if u["st"] != "active":
        attempt(tx, u["id"], address, False, "account_" + u["st"])
        raise Bad(f"This account is {u['st']}. Write to support to open it again.", keep=True)
    return open_session(tx, u["id"], device, q.get("agent"), yes(q, "end_oldest"), address)


def open_session(tx, uid, device, agent, end_oldest=False, address=None):
    tx.run("UPDATE user_session SET ended_at=last_activity_at WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL AND last_activity_at<=%s", (uid, now() - IDLE))
    device = device or secrets.token_urlsafe(24)
    d = tx.row("SELECT id, revoked_at gone FROM registered_device WHERE user_account_id=%s AND device_fingerprint_hash=%s", (uid, sha(device)))
    if d and d["gone"]:                             # a removed device has to register again
        device, d = secrets.token_urlsafe(24), None
    if d:                                           # a new login on the same device replaces its old session
        tx.run("UPDATE user_session SET ended_at=%s WHERE registered_device_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (now(), d["id"]))
    live = tx.rows("SELECT id FROM user_session WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL ORDER BY last_activity_at", (uid,))
    limit = device_limit(tx, uid)
    if len(live) >= limit:
        if not end_oldest:
            attempt(tx, uid, address, False, "device_limit_reached")
            tx.audit("session.device_limit_exceeded", "user_account", uid, "rejected", active=len(live), allowed=limit)
            raise Bad(f"You are already signed in on {len(live)} device{'' if len(live) == 1 else 's'}, and your plan allows {limit}.", keep=True, code="device_limit")
        for s in live[:len(live) - limit + 1]:
            tx.run("UPDATE user_session SET revoked_at=%s WHERE id=%s", (now(), s["id"]))
            tx.audit("session.revoke", "user_session", s["id"], reason="new login")
    did = d["id"] if d else tx.insert("registered_device", user_account_id=uid, device_fingerprint_hash=sha(device), device_name=device_name(agent), registered_at=now())
    token = secrets.token_urlsafe(32)
    sid = tx.insert("user_session", user_account_id=uid, registered_device_id=did, started_at=now(), last_activity_at=now(), session_token_hash=sha(token))
    attempt(tx, uid, address, True)
    tx.run("UPDATE user_account SET last_login_at=%s WHERE id=%s", (now(), uid))
    tx.audit("session.login", "user_session", sid)
    return {"token": token, "device": device}


def device_name(agent):
    a = agent or ""
    system = next((n for k, n in (("Android", "Android phone"), ("iPhone", "iPhone"), ("iPad", "iPad"), ("Windows", "Windows computer"), ("Mac OS", "Mac"), ("Linux", "Linux computer")) if k in a), "Computer")
    browser = next((n for k, n in (("Edg/", "Edge"), ("OPR/", "Opera"), ("Chrome/", "Chrome"), ("Firefox/", "Firefox"), ("Safari/", "Safari")) if k in a), None)
    return f"{system}, {browser}" if browser else system


@route("logout", write=True)
def logout(me, q, tx):
    tx.run("UPDATE user_session SET ended_at=%s WHERE id=%s", (now(), me.session))
    tx.audit("session.logout", "user_session", me.session)
    return {"ok": True, "clear": True}


# ---------------------------------------------------------------- registration
CONSENT = "v2.1"
TAX = {"IN": {"gstin": ("GSTIN", r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]"), "cin": ("Company number (CIN)", r"[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}")},
       "US": {"ein": ("EIN", r"\d{2}-?\d{7}")}, "GB": {"company_number": ("Company number", r"[A-Z0-9]{8}")}}


def new_user(tx, q, name, roles, password=None, verified=False):
    address = email(q)
    country = tx.row("SELECT id, country_code, name, phone_code FROM country WHERE country_code=%s AND is_active", (q.get("country") or "IN",))
    if not country:
        raise Bad("Choose a country from the list.", field="country")
    number = phone(q, country)
    if tx.value("SELECT id FROM user_account WHERE email=%s", (address,)):
        raise Bad("An account with this email address exists already. Log in instead.", field="email")
    lang = tx.value("SELECT id FROM language WHERE language_code=%s AND is_active", (q.get("lang") or "en",))
    uid = tx.insert("user_account", email=address, phone_e164=number, phone_country_code=country["country_code"], display_name=name, account_status="active",
                    preferred_language_id=lang, email_verified=False, phone_verified=False)
    creator = tx.actor
    tx.actor = tx.actor or uid
    if creator is None:
        tx.run("UPDATE user_account SET created_by=%s, updated_by=%s WHERE id=%s", (uid, uid, uid))
    tx.insert("credential", user_account_id=uid, password_hash=hash_password(password or new_password(q)), password_changed_at=now(), mfa_enabled=False, is_active=True)
    for code in roles:
        tx.insert("user_role", user_account_id=uid, access_role_id=tx.value("SELECT id FROM access_role WHERE role_code=%s", (code,)))
    tx.insert("user_preference", user_account_id=uid, language_id=lang, profile_visibility="limited", email_enabled=True, sms_enabled=False, push_enabled=True,
              privacy_settings={"show_phone": False, "show_email": False, "searchable": True})
    return uid, country


def consents(tx, uid, q):
    if not yes(q, "terms"):
        raise Bad("Please agree to the terms and the privacy policy.", field="terms")
    for kind, ok in (("terms_of_service", True), ("privacy_policy", True), ("marketing_communication", yes(q, "marketing"))):
        tx.insert("consent_record", user_account_id=uid, consent_type=kind, consent_version=CONSENT, granted=ok, recorded_at=now(), source_ip=tx.ip)


def register_candidate(tx, q):
    first, last = text(q, "first_name", "First name", 74), text(q, "last_name", "Last name", 74, required=False)
    uid, _ = new_user(tx, q, " ".join(filter(None, (first, last))), ["candidate"])
    city = lookup(tx, "city", whole(q, "city_id", "City", required=False), "a city", "city_id", required=False)
    cid = tx.insert("candidate_profile", user_account_id=uid, first_name=first, last_name=last, current_city_id=city, total_experience_months=0,
                    profile_visibility="limited", completion_score=10, resume_visibility=True)
    vault.save(tx, cid, "email", email(q), primary=True)
    vault.save(tx, cid, "phone", tx.value("SELECT phone_e164 FROM user_account WHERE id=%s", (uid,)))
    if yes(q, "gig"):
        tx.insert("gig_worker_profile", user_account_id=uid, is_active=True)
    consents(tx, uid, q)
    tx.audit("user_account.register", "user_account", uid, channel="web", type="candidate")
    notify(tx, uid, "system_announcement", "Welcome to Talentra. Fill in your profile to get found.", page="profile", candidate=cid)
    return uid


def register_company(tx, q):
    person_name, company = text(q, "name", "Your name", 150), text(q, "company", "Company name", 200)
    uid, country = new_user(tx, q, person_name, ["employer", "account_admin"])
    industry = lookup(tx, "industry", whole(q, "industry_id", "Industry"), "an industry", "industry_id")
    rules = TAX.get(country["country_code"], {})
    kind = choice(q, "tax_type", "the kind of registration number", rules)
    number = (q.get("tax_number") or "").strip().upper()
    import re
    if not re.fullmatch(rules[kind][1], number):
        raise Bad(f"That is not a valid {rules[kind][0]}.", field="tax_number")
    token = tax_token(number)
    if tx.value("SELECT id FROM organisation_identifier WHERE country_id=%s AND identifier_type=%s AND identifier_token=%s", (country["id"], kind.upper(), token)):
        raise Bad("A company with this registration number is on Talentra already. Ask its account admin to add you.", field="tax_number")
    website = text(q, "website", "Website", 255, required=False)
    if website and not re.fullmatch(r"https?://[^\s\"'<>]+", website):
        raise Bad("The website must start with http:// or https://", field="website")
    oid = tx.insert("organisation", organisation_name=company, organisation_type="employer", website=website, industry_id=industry,
                    verification_status="pending", account_status="active")
    tx.insert("organisation_identifier", organisation_id=oid, country_id=country["id"], identifier_type=kind.upper(), identifier_token=token, verification_status="pending")
    city = lookup(tx, "city", whole(q, "city_id", "City"), "a city", "city_id")
    tx.insert("organisation_location", organisation_id=oid, city_id=city, address_line=text(q, "address", "Address", 500, required=False), is_head_office=True)
    tx.insert("organisation_user", organisation_id=oid, user_account_id=uid, membership_role="employer_admin", is_account_admin=True, valid_from=now())
    tx.insert("recruiter_mapping", organisation_id=oid, recruiter_user_id=uid, valid_from=now(), is_active=True)
    plan = tx.row("SELECT p.id, COALESCE(MAX(IF(e.entitlement_code='max_users',e.entitlement_value,NULL)),1) users, "
                  "COALESCE(MAX(IF(e.entitlement_code='max_devices_per_user',e.entitlement_value,NULL)),1) devices FROM subscription_plan p "
                  "LEFT JOIN plan_entitlement e ON e.subscription_plan_id=p.id WHERE p.is_active GROUP BY p.id, p.price_amount ORDER BY p.price_amount LIMIT 1")
    if plan:
        lic = tx.insert("subscription_licence", organisation_id=oid, subscription_plan_id=plan["id"], max_users=int(plan["users"]), max_devices_per_user=int(plan["devices"]), licence_status="active")
        tx.insert("subscription_period", subscription_licence_id=lic, starts_at=now(), ends_at=now() + dt.timedelta(days=30), subscription_status="active")
        tx.insert("licence_seat", subscription_licence_id=lic, user_account_id=uid, assigned_at=now())
    tx.insert("wallet", user_account_id=uid, currency_code="INR", wallet_status="active")
    consents(tx, uid, q)
    tx.audit("user_account.register", "user_account", uid, channel="web", type="employer")
    tx.audit("organisation.register", "organisation", oid)
    notify(tx, uid, "system_announcement", "Your company is waiting to be verified. Until then you can save jobs as drafts.", page="company")
    return uid


def register_consultant(tx, q):
    uid, _ = new_user(tx, q, text(q, "name", "Your name", 150), ["consultant"])
    tx.insert("wallet", user_account_id=uid, currency_code="INR", wallet_status="active")
    consents(tx, uid, q)
    tx.audit("user_account.register", "user_account", uid, channel="web", type="consultant")
    return uid


REGISTER = {"candidate": register_candidate, "employer": register_company, "consultant": register_consultant}


# ---------------------------------------------------------------- my account
@route("account")
def account(me, q, db):
    u = db.row("SELECT u.email, u.phone_e164 phone, u.display_name name, u.created_at, u.email_verified, u.phone_verified, p.email_enabled, p.sms_enabled, p.push_enabled "
               "FROM user_account u LEFT JOIN user_preference p ON p.user_account_id=u.id WHERE u.id=%s", (me.id,))
    return {"user": u, "roles": [r["n"] for r in db.rows("SELECT ar.role_name n FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ur.user_account_id=%s", (me.id,))],
            "limit": device_limit(db, me.id),
            "sessions": db.rows("SELECT s.id, d.device_name device, s.started_at, s.last_activity_at seen, s.id=%s here FROM user_session s JOIN registered_device d ON d.id=s.registered_device_id "
                                "WHERE s.user_account_id=%s AND s.ended_at IS NULL AND s.revoked_at IS NULL AND s.last_activity_at>%s ORDER BY s.last_activity_at DESC", (me.session, me.id, now() - IDLE)),
            "devices": db.rows("SELECT id, device_name device, registered_at FROM registered_device WHERE user_account_id=%s AND revoked_at IS NULL ORDER BY registered_at DESC", (me.id,)),
            "logins": db.rows("SELECT attempted_at, success, failure_reason reason FROM login_attempt WHERE user_account_id=%s ORDER BY attempted_at DESC LIMIT 8", (me.id,)),
            "consents": db.rows("SELECT consent_type kind, granted, recorded_at, withdrawn_at FROM consent_record WHERE user_account_id=%s ORDER BY recorded_at DESC, id DESC LIMIT 6", (me.id,))}


@route("session-end", write=True)
def session_end(me, q, tx):
    sid = whole(q, "id", "Session")
    if not tx.run("UPDATE user_session SET revoked_at=%s WHERE id=%s AND user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (now(), sid, me.id)):
        raise NotFound("That session has ended already.")
    tx.audit("session.revoke", "user_session", sid)
    return {"ok": True, "clear": sid == me.session}


@route("device-remove", write=True)
def device_remove(me, q, tx):
    did = whole(q, "id", "Device")
    if not tx.run("UPDATE registered_device SET revoked_at=%s, updated_by=%s WHERE id=%s AND user_account_id=%s AND revoked_at IS NULL", (now(), me.id, did, me.id)):
        raise NotFound("That device was removed already.")
    here = tx.value("SELECT registered_device_id FROM user_session WHERE id=%s", (me.session,)) == did
    tx.run("UPDATE user_session SET revoked_at=%s WHERE registered_device_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (now(), did))
    tx.audit("device.revoke", "registered_device", did)
    return {"ok": True, "clear": here}


@route("password", write=True)
def password_change(me, q, tx):
    c = tx.row("SELECT id, password_hash pw FROM credential WHERE user_account_id=%s FOR UPDATE", (me.id,))
    if not c or not check_password(q.get("old") or "", c["pw"]):
        raise Bad("Your current password is not right.", field="old")
    tx.update("credential", c["id"], password_hash=hash_password(new_password(q)), password_changed_at=now())
    tx.run("UPDATE user_session SET revoked_at=%s WHERE user_account_id=%s AND id<>%s AND ended_at IS NULL AND revoked_at IS NULL", (now(), me.id, me.session))
    tx.audit("credential.password_change", "user_account", me.id)
    return {"ok": True}


@route("preferences", write=True)
def preferences(me, q, tx):
    v = {k: yes(q, k) for k in ("email_enabled", "sms_enabled", "push_enabled")}
    p = tx.value("SELECT id FROM user_preference WHERE user_account_id=%s", (me.id,))
    if p:
        tx.update("user_preference", p, **v)
    else:
        tx.insert("user_preference", user_account_id=me.id, profile_visibility="limited", **v)
    return {"ok": True}


@route("marketing", write=True)
def marketing(me, q, tx):
    on = yes(q, "granted")
    if not on:
        tx.run("UPDATE consent_record SET withdrawn_at=%s WHERE user_account_id=%s AND consent_type='marketing_communication' AND granted AND withdrawn_at IS NULL", (now(), me.id))
    else:
        tx.insert("consent_record", user_account_id=me.id, consent_type="marketing_communication", consent_version=CONSENT, granted=True, recorded_at=now(), source_ip=tx.ip)
    tx.audit("consent.change", "user_account", me.id, marketing=on)
    return {"ok": True}


@route("language", write=True)
def language(me, q, tx):
    lang = tx.value("SELECT id FROM language WHERE language_code=%s AND is_active", (q.get("code"),))
    if not lang:
        raise Bad("Choose a language from the list.")
    tx.update("user_account", me.id, preferred_language_id=lang)
    tx.run("UPDATE user_preference SET language_id=%s WHERE user_account_id=%s", (lang, me.id))
    return {"ok": True}


@route("account-delete", write=True)
def account_delete(me, q, tx):
    """Soft delete: the account can no longer log in or be found. The rows stay for the retention period."""
    if me.org or me.staff:
        raise Forbidden("Company and staff accounts are closed by an admin. Open a support ticket.")
    c = tx.value("SELECT password_hash FROM credential WHERE user_account_id=%s", (me.id,))
    if not check_password(q.get("password") or "", c):
        raise Bad("The password is not right.", field="password")
    tx.update("user_account", me.id, deleted_at=now(), account_status="deleted")
    tx.run("UPDATE candidate_profile SET deleted_at=%s, updated_by=%s WHERE user_account_id=%s", (now(), me.id, me.id))
    tx.run("UPDATE gig_worker_profile SET is_active=FALSE, updated_by=%s WHERE user_account_id=%s", (me.id, me.id))
    tx.run("UPDATE user_session SET revoked_at=%s WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (now(), me.id))
    tx.audit("user_account.delete", "user_account", me.id)
    return {"ok": True, "clear": True}


# ---------------------------------------------------------------- the company's people and seats
@route("team", perm="org.manage_users")
def team(me, q, db):
    oid = need_org(me)
    lic = db.row("SELECT l.id, l.max_users, l.max_devices_per_user devices, l.licence_status st, p.plan_name plan, "
                 "(SELECT COUNT(*) FROM licence_seat s WHERE s.subscription_licence_id=l.id AND s.released_at IS NULL) used FROM subscription_licence l "
                 "JOIN subscription_plan p ON p.id=l.subscription_plan_id WHERE l.organisation_id=%s ORDER BY l.licence_status='active' DESC, l.id DESC LIMIT 1", (oid,))
    return {"licence": lic, "people": db.rows(
        "SELECT u.id, u.display_name name, m.membership_role role, m.is_account_admin admin, u.last_login_at seen FROM organisation_user m JOIN user_account u ON u.id=m.user_account_id "
        "WHERE m.organisation_id=%s AND m.valid_to IS NULL AND u.deleted_at IS NULL ORDER BY m.is_account_admin DESC, u.display_name", (oid,))}


@route("team-add", perm="org.manage_users", write=True)
def team_add(me, q, tx):
    """The licence row is locked while the seats are counted, so two admins cannot fill the last seat twice."""
    oid = need_org(me)
    lic = tx.row("SELECT id, max_users FROM subscription_licence WHERE organisation_id=%s AND licence_status='active' ORDER BY id DESC LIMIT 1 FOR UPDATE", (oid,))
    if not lic:
        raise Bad("Your company has no active licence.")
    used = tx.value("SELECT COUNT(*) FROM licence_seat WHERE subscription_licence_id=%s AND released_at IS NULL", (lic["id"],))
    if used >= lic["max_users"]:
        raise Bad(f"All {lic['max_users']} seats of your licence are used. Remove someone first.")
    uid, _ = new_user(tx, q, text(q, "name", "Name", 150), ["recruiter"])
    tx.insert("organisation_user", organisation_id=oid, user_account_id=uid, membership_role="recruiter", is_account_admin=False, valid_from=now())
    tx.insert("recruiter_mapping", organisation_id=oid, recruiter_user_id=uid, valid_from=now(), is_active=True)
    tx.insert("licence_seat", subscription_licence_id=lic["id"], user_account_id=uid, assigned_at=now())
    tx.insert("wallet", user_account_id=uid, currency_code="INR", wallet_status="active")
    tx.audit("organisation_user.add", "organisation", oid, user=uid)
    return {"ok": True}


@route("team-remove", perm="org.manage_users", write=True)
def team_remove(me, q, tx):
    oid, uid = need_org(me), whole(q, "id", "Person")
    if uid == me.id:
        raise Bad("You cannot remove yourself.")
    if not tx.run("UPDATE organisation_user SET valid_to=%s, updated_by=%s WHERE organisation_id=%s AND user_account_id=%s AND valid_to IS NULL", (now(), me.id, oid, uid)):
        raise NotFound("That person is not in your company.")
    tx.run("UPDATE recruiter_mapping SET valid_to=%s, is_active=FALSE, updated_by=%s WHERE organisation_id=%s AND recruiter_user_id=%s AND is_active", (now(), me.id, oid, uid))
    tx.run("UPDATE licence_seat s JOIN subscription_licence l ON l.id=s.subscription_licence_id SET s.released_at=%s WHERE l.organisation_id=%s AND s.user_account_id=%s AND s.released_at IS NULL", (now(), oid, uid))
    tx.run("UPDATE user_session SET revoked_at=%s WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (now(), uid))
    tx.audit("organisation_user.remove", "organisation", oid, user=uid)
    return {"ok": True}
