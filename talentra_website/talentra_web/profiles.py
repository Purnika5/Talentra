"""One page of data per person, company or college: headline numbers next to the average, then details."""
from __future__ import annotations

import random

from .averages import BAND_NAMES, GOOD, pct, per
from .db import marks

STAGES = [("applied", "Applied"), ("screening", "Screening"), ("shortlisted", "Shortlisted"), ("interview", "Interview"),
          ("offered", "Offered"), ("joined", "Joined"), ("rejected", "Not selected"), ("withdrawn", "Withdrawn")]
STAGE_NAME = dict(STAGES)


class NotFound(Exception):
    pass


def words(code):
    return str(code or "").replace("_", " ").replace(".", " ").strip().capitalize()


def metric(key, label, hint, value, unit, peer):
    return {"key": key, "label": label, "hint": hint, "value": value, "unit": unit, "peer": peer.get(key)}


def bars(title, note, items):
    return {"type": "bars", "title": title, "note": note, "rows": [[a, b] for a, b in items if b is not None]}


def table(title, note, cols, rows):
    return {"type": "table", "title": title, "note": note, "cols": cols, "rows": rows}


def stage_bars(title, note, rows):
    count = {r["s"]: r["n"] for r in rows}
    return bars(title, note, [(name, count.get(code, 0)) for code, name in STAGES])


def candidate(db, avg, pid):
    p = db.row("SELECT c.id, c.user_account_id uid, c.headline, c.completion_score, c.total_experience_months months, c.profile_visibility vis, "
               "u.display_name name, ci.name city FROM candidate_profile c JOIN user_account u ON u.id=c.user_account_id "
               "LEFT JOIN city ci ON ci.id=c.current_city_id WHERE c.id=%s AND c.deleted_at IS NULL AND u.deleted_at IS NULL", (pid,))
    if not p:
        raise NotFound("There is no candidate with this number.")
    if p["vis"] == "private":
        raise NotFound("This candidate keeps their profile private, so it is not shown here.")
    band = 0 if not p["months"] else 1 if p["months"] < 36 else 2 if p["months"] < 60 else 3
    peer = avg.get("candidate", {}).get(str(band), {})
    st = db.rows("SELECT application_status s, COUNT(*) n FROM job_application WHERE candidate_profile_id=%s GROUP BY 1", (pid,))
    n = sum(r["n"] for r in st)
    good = sum(r["n"] for r in st if r["s"] in ("shortlisted", "interview", "offered", "joined"))
    iv = db.value("SELECT COUNT(*) FROM job_application a JOIN interview i ON i.job_application_id=a.id WHERE a.candidate_profile_id=%s", (pid,))
    views = db.value("SELECT COUNT(*) FROM profile_view_history WHERE candidate_profile_id=%s", (pid,))
    skills = db.rows("SELECT s.id, s.skill_name, k.proficiency_level lvl, k.years_experience y FROM candidate_skill k JOIN skill s ON s.id=k.skill_id "
                     "WHERE k.candidate_profile_id=%s ORDER BY k.years_experience DESC", (pid,))
    apps = db.rows("SELECT j.job_title, o.organisation_name, a.applied_at, a.application_status FROM job_application a "
                   "JOIN job_requirement j ON j.id=a.job_requirement_id JOIN organisation o ON o.id=j.organisation_id "
                   "WHERE a.candidate_profile_id=%s ORDER BY a.applied_at DESC LIMIT 8", (pid,))
    matches = []
    if skills:
        ids = [s["id"] for s in skills]
        matches = db.rows(
            f"SELECT j.job_title, o.organisation_name, ci.name city, COUNT(*) hit FROM job_skill js JOIN job_requirement j ON j.id=js.job_requirement_id "
            f"JOIN organisation o ON o.id=j.organisation_id LEFT JOIN city ci ON ci.id=j.city_id WHERE js.skill_id IN ({marks(ids)}) "
            "AND j.job_status='open' AND j.publish_state='published' AND j.deleted_at IS NULL AND o.verification_status='verified' "
            "AND o.account_status='active' "
            "AND NOT EXISTS (SELECT 1 FROM job_application a WHERE a.job_requirement_id=j.id AND a.candidate_profile_id=%s) "
            "AND NOT EXISTS (SELECT 1 FROM block_list b WHERE b.blocker_user_id=%s AND b.blocked_organisation_id=o.id) "
            "GROUP BY j.id, j.job_title, o.organisation_name, ci.name, j.published_at ORDER BY hit DESC, j.published_at DESC LIMIT 6",
            (*ids, pid, p["uid"]))
    return {
        "name": p["name"], "about": " · ".join(x for x in (p["headline"], p["city"]) if x),
        "group": BAND_NAMES[band], "group_size": peer.get("n"),
        "metrics": [
            metric("completeness", "Profile complete", "How much of the profile is filled in", round(p["completion_score"], 1), "%", peer),
            metric("applications", "Jobs applied for", "Applications sent on Talentra", n, "in total", peer),
            metric("shortlisted", "Shortlisted", "Applications that reached the shortlist or further", pct(good, n), "% of applications", peer),
            metric("interviews", "Interviews", "Interviews set up by employers", iv, "in total", peer),
            metric("views", "Profile views", "Times a recruiter opened the profile", views, "in total", peer),
            metric("skills", "Skills listed", "Skills on the profile", len(skills), "in total", peer)],
        "sections": [
            stage_bars("Where the applications are now", "Each application is counted once, at its current step.", st),
            {"type": "chips", "title": "Skills", "note": "", "items": [
                f"{s['skill_name']}" + (f", {s['y']:g} years" if s["y"] else "") for s in skills]},
            table("Latest applications", "", ["Job", "Company", "Applied", "Status"],
                  [[a["job_title"], a["organisation_name"], {"date": a["applied_at"]}, STAGE_NAME.get(a["application_status"], words(a["application_status"]))] for a in apps]),
            table("Open jobs that fit these skills", "Verified companies only, without jobs already applied for or companies this person blocked.",
                  ["Job", "Company", "City", "Matching skills"],
                  [[m["job_title"], m["organisation_name"], m["city"], m["hit"]] for m in matches])]}


def gig(db, avg, gid):
    p = db.row("SELECT g.id, g.profile_summary, g.default_rate, g.currency_code cur, u.display_name name FROM gig_worker_profile g "
               "JOIN user_account u ON u.id=g.user_account_id WHERE g.id=%s AND u.deleted_at IS NULL", (gid,))
    if not p:
        raise NotFound("There is no gig worker with this number.")
    peer = avg.get("gig", {}).get("all", {})
    st = db.rows("SELECT application_status s, COUNT(*) n FROM gig_application WHERE gig_worker_profile_id=%s GROUP BY 1", (gid,))
    n, ok = sum(r["n"] for r in st), sum(r["n"] for r in st if r["s"] == "accepted")
    w = db.rows("SELECT q.title, o.organisation_name org, s.assignment_status st, s.completed_at, e.total_amount amt, e.currency_code cur, r.rating "
                "FROM gig_application a JOIN gig_assignment s ON s.gig_application_id=a.id JOIN gig_request q ON q.id=a.gig_request_id "
                "JOIN organisation o ON o.id=q.requester_organisation_id LEFT JOIN gig_earning_reconciliation e ON e.gig_assignment_id=s.id "
                "LEFT JOIN gig_rating r ON r.gig_assignment_id=s.id WHERE a.gig_worker_profile_id=%s ORDER BY s.started_at DESC", (gid,))
    rated = [x["rating"] for x in w if x["rating"]]
    fav = db.value("SELECT COUNT(*) FROM gig_worker_list WHERE gig_worker_profile_id=%s AND list_type='favourite'", (gid,))
    services = db.rows("SELECT service_name, charge_rate, currency_code cur, rate_unit FROM gig_service WHERE gig_worker_profile_id=%s", (gid,))
    return {
        "name": p["name"], "about": p["profile_summary"] or "Gig worker", "group": "active gig workers", "group_size": peer.get("n"),
        "metrics": [
            metric("earned", "Money earned", "Final earnings from the gig system", round(sum(x["amt"] or 0 for x in w), 2), "rupees in total", peer),
            metric("finished", "Gigs finished", "Completed work", sum(x["st"] == "completed" for x in w), "in total", peer),
            metric("rating", "Average rating", "Only finished gigs can be rated", per(sum(rated), len(rated)), "out of 5", peer),
            metric("applied", "Gigs applied for", "Applications to gig requests", n, "in total", peer),
            metric("accepted", "Acceptance rate", "Gig applications that were accepted", pct(ok, n), "%", peer),
            metric("favourite", "Saved as favourite", "Clients who keep this worker on their list", fav, "clients", peer)],
        "sections": [
            bars("What happened to the applications", "", [(words(r["s"]), r["n"]) for r in sorted(st, key=lambda r: -r["n"])]),
            table("Services offered", "", ["Service", "Price", "Charged"],
                  [[s["service_name"], {"money": s["charge_rate"], "cur": s["cur"]}, words(s["rate_unit"])] for s in services]),
            table("Gigs done", "A gig in progress has no final earnings yet.", ["Gig", "Client", "Status", "Earned", "Rating"],
                  [[x["title"], x["org"], words(x["st"]), {"money": x["amt"], "cur": x["cur"]}, x["rating"]] for x in w[:10]])]}


def _jobs_table(rows):
    return table("Latest jobs", "", ["Job", "City", "Status", "Applications", "Joined"],
                 [[r["job_title"], r["city"], words(r["job_status"]), r["n"], r["joined"]] for r in rows])


def _job_numbers(db, where, key):
    j = db.row(f"SELECT COUNT(*) n, SUM(j.job_status='filled') filled, SUM(j.job_status='open') opened FROM job_requirement j "
               f"WHERE {where} AND j.deleted_at IS NULL AND j.job_status<>'draft'", (key,))
    st = db.rows(f"SELECT a.application_status s, COUNT(*) n FROM job_requirement j JOIN job_application a ON a.job_requirement_id=j.id "
                 f"WHERE {where} GROUP BY 1", (key,))
    iv = db.value(f"SELECT COUNT(*) FROM job_requirement j JOIN job_application a ON a.job_requirement_id=j.id "
                  f"JOIN interview i ON i.job_application_id=a.id WHERE {where}", (key,))
    latest = db.rows("SELECT x.*, (SELECT COUNT(*) FROM job_application a WHERE a.job_requirement_id=x.id) n, "
                     "(SELECT COUNT(*) FROM job_application a WHERE a.job_requirement_id=x.id AND a.application_status='joined') joined FROM ("
                     f"SELECT j.id, j.job_title, j.job_status, j.published_at, c.name city FROM job_requirement j LEFT JOIN city c ON c.id=j.city_id "
                     f"WHERE {where} AND j.deleted_at IS NULL AND j.job_status<>'draft' ORDER BY j.published_at DESC LIMIT 8) x ORDER BY x.published_at DESC", (key,))
    return j, st, iv, latest


def _stage(st, *names):
    return sum(r["n"] for r in st if r["s"] in names)


def recruiter(db, avg, uid):
    p = db.row("SELECT u.display_name name, o.organisation_name org, o.verification_status ver, m.is_active FROM recruiter_mapping m "
               "JOIN user_account u ON u.id=m.recruiter_user_id JOIN organisation o ON o.id=m.organisation_id "
               "WHERE m.recruiter_user_id=%s AND u.deleted_at IS NULL ORDER BY m.is_active DESC, m.valid_from DESC LIMIT 1", (uid,))
    if not p:
        raise NotFound("There is no recruiter with this number.")
    peer = avg.get("company", {}).get("recruiter", {})
    j, st, iv, latest = _job_numbers(db, "j.created_by_user_id=%s", uid)
    n = sum(r["n"] for r in st)
    return {
        "name": p["name"], "about": f"{'Recruiter' if p['is_active'] else 'Former recruiter'} at {p['org']}"
        + ("" if p["ver"] == "verified" else " (company not verified)"),
        "group": "active recruiters", "group_size": peer.get("n"),
        "metrics": [
            metric("jobs", "Jobs posted", "Published jobs, without drafts", j["n"], "in total", peer),
            metric("applications", "Applications received", "On all of those jobs", n, "in total", peer),
            metric("shortlisted", "Shortlisted", "Applications that reached the shortlist or further",
                   pct(_stage(st, "shortlisted", "interview", "offered", "joined"), n), "% of applications", peer),
            metric("interviews", "Interviews", "Interviews set up for those jobs", iv, "in total", peer),
            metric("joined", "People who joined", "Offers that ended with a new hire", _stage(st, "joined"), "in total", peer),
            metric("filled", "Jobs filled", "Share of posted jobs that are filled", pct(j["filled"], j["n"]), "% of jobs", peer)],
        "sections": [stage_bars("Where the applications are now", "Each application is counted once, at its current step.", st), _jobs_table(latest)]}


def employer(db, avg, oid):
    p = db.row("SELECT o.organisation_name name, o.verification_status ver, o.account_status acc, i.industry_name ind, o.website FROM organisation o "
               "LEFT JOIN industry i ON i.id=o.industry_id WHERE o.id=%s AND o.deleted_at IS NULL AND o.organisation_type<>'institution'", (oid,))
    if not p:
        raise NotFound("There is no company with this number.")
    peer = avg.get("company", {}).get("employer", {})
    j, st, _, latest = _job_numbers(db, "j.organisation_id=%s", oid)
    n = sum(r["n"] for r in st)
    rating = db.value("SELECT AVG(rating_value) FROM company_data_reference WHERE organisation_id=%s AND reference_type='rating'", (oid,))
    dl = db.value("SELECT COUNT(*) FROM profile_download_history WHERE organisation_id=%s", (oid,))
    team = db.rows("SELECT u.display_name name, m.membership_role role, m.is_account_admin adm FROM organisation_user m JOIN user_account u ON u.id=m.user_account_id "
                   "WHERE m.organisation_id=%s AND m.valid_to IS NULL AND u.deleted_at IS NULL ORDER BY m.is_account_admin DESC, u.display_name LIMIT 10", (oid,))
    roles = db.rows("SELECT r.role_name name, COUNT(*) n FROM job_requirement j JOIN job_role r ON r.id=j.job_role_id "
                    "WHERE j.organisation_id=%s AND j.job_status='open' AND j.deleted_at IS NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 8", (oid,))
    state = "Verified company" if p["ver"] == "verified" else f"Verification {words(p['ver']).lower()}"
    return {
        "name": p["name"], "about": " · ".join(x for x in (p["ind"], state, None if p["acc"] == "active" else f"Account {p['acc']}") if x),
        "group": "active companies", "group_size": peer.get("n"),
        "metrics": [
            metric("open", "Open jobs", "Jobs marked open", int(j["opened"] or 0), "right now", peer),
            metric("per_job", "Applications per job", "Average over all posted jobs", per(n, j["n"], 1), "per job", peer),
            metric("joined", "People who joined", "Offers that ended with a new hire", _stage(st, "joined"), "in total", peer),
            metric("join_rate", "Applicants who joined", "Out of everyone who applied", pct(_stage(st, "joined"), n), "% of applications", peer),
            metric("rating", "Review rating", "From an outside review site", round(rating, 2) if rating else None, "out of 5", peer),
            metric("downloads", "Profiles downloaded", "Candidate profiles bought with credits", dl, "in total", peer)],
        "sections": [stage_bars("Where the applications are now", "Each application is counted once, at its current step.", st),
                     bars("Hiring for", "Open jobs by role.", [(r["name"], r["n"]) for r in roles]), _jobs_table(latest),
                     table("Hiring team", "", ["Name", "Role"], [[t["name"], words(t["role"])] for t in team])]}


def consultant(db, avg, uid):
    p = db.row("SELECT u.display_name name FROM user_account u JOIN user_role ur ON ur.user_account_id=u.id JOIN access_role ar ON ar.id=ur.access_role_id "
               "WHERE u.id=%s AND ar.role_code='consultant' AND u.deleted_at IS NULL", (uid,))
    if not p:
        raise NotFound("There is no consultant with this number.")
    peer = avg.get("consultant", {}).get("all", {})
    rq = db.rows("SELECT request_status s, COUNT(*) n FROM sourcing_request WHERE consultant_user_id=%s GROUP BY 1", (uid,))
    sl = db.rows("SELECT s.shortlist_status s, COUNT(*) n FROM sourcing_request r JOIN sourcing_shortlist s ON s.sourcing_request_id=r.id "
                 "WHERE r.consultant_user_id=%s GROUP BY 1", (uid,))
    nr, ns = sum(r["n"] for r in rq), sum(r["n"] for r in sl)
    dl = db.value("SELECT COUNT(*) FROM profile_download_history WHERE actor_user_id=%s", (uid,))
    bal = db.value("SELECT SUM(IF(l.entry_type='debit',-l.amount,l.amount)) FROM wallet w JOIN wallet_ledger l ON l.wallet_id=w.id WHERE w.user_account_id=%s", (uid,))
    jobs = db.rows("SELECT j.job_title, o.organisation_name org, r.request_status st, (SELECT COUNT(*) FROM sourcing_shortlist s WHERE s.sourcing_request_id=r.id) n "
                   "FROM sourcing_request r JOIN job_requirement j ON j.id=r.job_requirement_id JOIN organisation o ON o.id=j.organisation_id "
                   "WHERE r.consultant_user_id=%s ORDER BY r.id DESC LIMIT 10", (uid,))
    names = {"proposed": "Waiting for the employer", "accepted_by_employer": "Accepted by the employer", "rejected_by_employer": "Turned down by the employer"}
    return {
        "name": p["name"], "about": "Recruitment consultant", "group": "consultants", "group_size": peer.get("n"),
        "metrics": [
            metric("requests", "Sourcing requests", "Jobs this consultant was linked to", nr, "in total", peer),
            metric("accepted", "Requests accepted", "Share that went ahead", pct(_stage(rq, "accepted"), nr), "% of requests", peer),
            metric("proposed", "Candidates proposed", "People suggested to employers", ns, "in total", peer),
            metric("taken", "Candidates accepted", "Proposed people the employer said yes to", pct(_stage(sl, "accepted_by_employer"), ns), "% of proposed", peer),
            metric("downloads", "Profiles downloaded", "Candidate profiles bought with credits", dl, "in total", peer),
            metric("balance", "Wallet balance", "Credits added minus credits spent", round(bal or 0, 2), "rupees", peer)],
        "sections": [bars("Sourcing requests", "", [(words(r["s"]), r["n"]) for r in sorted(rq, key=lambda r: -r["n"])]),
                     bars("Proposed candidates", "", [(names.get(r["s"], words(r["s"])), r["n"]) for r in sorted(sl, key=lambda r: -r["n"])]),
                     table("Jobs being sourced", "", ["Job", "Company", "Request", "Candidates proposed"],
                           [[x["job_title"], x["org"], words(x["st"]), x["n"]] for x in jobs])]}


def college(db, avg, name):
    data = avg.get("college") or {}
    if not data:
        raise NotFound("College numbers are still being worked out. This page fills in by itself when they are ready.")
    if name not in data:
        raise NotFound("There is no college with this name in the education history.")
    me, others = data[name], [v for k, v in data.items() if k != name]
    peer = {}
    for k in ("students", "completeness", "applications", "shortlisted", "joined", "score"):
        vals = [o[k] for o in others if o.get(k) is not None]
        if vals:
            peer[k] = round(sum(vals) / len(vals), 2)
    board = sorted(((k, v.get("joined")) for k, v in data.items() if v.get("joined") is not None), key=lambda x: -x[1])
    return {
        "name": name, "about": "Everyone on Talentra who studied here", "group": "other colleges", "group_size": len(others), "options": sorted(data),
        "metrics": [
            metric("students", "Students and alumni", "People who list this college", me["students"], "people", peer),
            metric("joined", "Found a job", "Jobs joined for every 100 people", me.get("joined"), "per 100 people", peer),
            metric("shortlisted", "Shortlisted", "Applications that reached the shortlist or further", me.get("shortlisted"), "% of applications", peer),
            metric("applications", "Jobs applied for", "Applications for each person", me.get("applications"), "per person", peer),
            metric("score", "Test score", "Average over all skill tests", me.get("score"), "out of 100", peer),
            metric("completeness", "Profile complete", "How much of the profile is filled in", me.get("completeness"), "%", peer)],
        "sections": [{**bars("Jobs joined for every 100 people", "Top 15 colleges, best first.", board[:15]), "mark": name},
                     bars("Fields of study", "Top 10.", me.get("fields", [])[:10])]}


def account(db, avg, uid):
    p = db.row("SELECT u.display_name name, u.email_verified, u.phone_verified, u.last_login_at, u.created_at, u.account_status st, c.mfa_enabled mfa FROM user_account u "
               "LEFT JOIN credential c ON c.user_account_id=u.id WHERE u.id=%s AND u.deleted_at IS NULL", (uid,))
    if not p:
        raise NotFound("There is no account with this number.")
    roles = [r["n"] for r in db.rows("SELECT ar.role_name n FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ur.user_account_id=%s", (uid,))]
    dev = db.rows("SELECT device_name, registered_at, revoked_at FROM registered_device WHERE user_account_id=%s ORDER BY revoked_at IS NOT NULL, registered_at DESC", (uid,))
    act = db.value("SELECT COUNT(*) FROM user_session WHERE user_account_id=%s AND ended_at IS NULL AND revoked_at IS NULL", (uid,))
    log = db.rows("SELECT attempted_at, success, failure_reason FROM login_attempt WHERE user_account_id=%s ORDER BY attempted_at DESC LIMIT 8", (uid,))
    lic = db.row("SELECT l.id, l.max_users, l.max_devices_per_user maxdev, l.licence_status st, pl.plan_name, o.organisation_name org, "
                 "(SELECT COUNT(*) FROM licence_seat x WHERE x.subscription_licence_id=l.id AND x.released_at IS NULL) seats, "
                 "(SELECT MAX(sp.ends_at) FROM subscription_period sp WHERE sp.subscription_licence_id=l.id) ends_at "
                 "FROM licence_seat s JOIN subscription_licence l ON l.id=s.subscription_licence_id JOIN subscription_plan pl ON pl.id=l.subscription_plan_id "
                 "JOIN organisation o ON o.id=l.organisation_id WHERE s.user_account_id=%s AND s.released_at IS NULL ORDER BY l.licence_status='active' DESC LIMIT 1", (uid,))
    w = db.row("SELECT w.id, SUM(IF(l.entry_type='debit',-l.amount,l.amount)) bal FROM wallet w LEFT JOIN wallet_ledger l ON l.wallet_id=w.id WHERE w.user_account_id=%s GROUP BY w.id", (uid,))
    led = db.rows("SELECT entry_time, entry_type, amount, currency_code cur, reference_type ref FROM wallet_ledger WHERE wallet_id=%s ORDER BY entry_time DESC LIMIT 8", (w["id"],)) if w else []
    con = db.rows("SELECT consent_type, granted, recorded_at, withdrawn_at FROM consent_record WHERE user_account_id=%s ORDER BY recorded_at DESC LIMIT 6", (uid,))
    live = [d for d in dev if not d["revoked_at"]]
    yes = lambda v: "Yes" if v else "No"
    facts = [["Account type", ", ".join(roles) or "Gig worker"], ["Status", words(p["st"])], ["Email confirmed", yes(p["email_verified"])],
             ["Phone confirmed", yes(p["phone_verified"])], ["Second login step", "On" if p["mfa"] else "Off"],
             ["Last login", {"date": p["last_login_at"]}], ["Signed in now", f"{act} session{'' if act == 1 else 's'}"]]
    plan = [["Plan", lic["plan_name"]], ["Paid by", lic["org"]], ["Licence", words(lic["st"])], ["Seats used", f"{lic['seats']} of {lic['max_users']}"],
            ["Devices for each user", lic["maxdev"]], ["Paid until", {"date": lic["ends_at"]}]] if lic else []
    if w:
        plan.append(["Wallet balance", {"money": w["bal"] or 0, "cur": "INR"}])
    n = len(live)
    title = (f"{p['name']} is signed in on {act or 'none'} of {lic['maxdev']} allowed devices" if lic
             else f"{p['name']} has {n} device{'' if n == 1 else 's'} on this account")
    ref = {"profile_download_history": "Profile download", "outreach_batch": "Bulk message", "job_requirement": "Job post", "payment_order": "Payment"}
    why = {"bad_password": "Wrong password", "mfa_failed": "Second login step failed", "account_locked": "Account locked",
           "device_limit_reached": "Too many devices", "unknown_account": "Unknown account"}
    return {"name": p["name"], "title": title, "about": "Logins, devices, plan and wallet of one account. Email and phone number are never shown here.",
            "metrics": [], "sections": [
                {"type": "facts", "title": "Account", "note": "", "rows": facts},
                {"type": "facts", "title": "Plan and wallet", "note": "" if plan else "This account has no paid plan and no wallet.", "rows": plan},
                table("Devices", "", ["Device", "Added", "State"], [[d["device_name"], {"date": d["registered_at"]}, "Removed" if d["revoked_at"] else "Allowed"] for d in dev[:10]]),
                table("Login history", "", ["When", "Result"], [[{"time": x["attempted_at"]}, "Signed in" if x["success"] else why.get(x["failure_reason"], words(x["failure_reason"]) or "Failed")] for x in log]),
                table("Wallet entries", "", ["When", "For", "Amount"], [[{"date": x["entry_time"]}, ref.get(x["ref"], words(x["ref"])) + (", given back" if x["entry_type"] == "reversal" else ""),
                      {"money": -x["amount"] if x["entry_type"] == "debit" else x["amount"], "cur": x["cur"]}] for x in led]),
                table("Consent", "What this person agreed to.", ["Consent", "Answer", "When"], [[words(c["consent_type"]), "Taken back" if c["withdrawn_at"] else yes(c["granted"]), {"date": c["recorded_at"]}] for c in con])]}


PAGES = {"candidate": candidate, "gig-worker": gig, "recruiter": recruiter, "employer": employer, "consultant": consultant, "college": college, "account": account}


def example_id(db, avg, role):
    """Pick a random entry that has something to show."""
    if role == "candidate":
        return db.random_id("candidate_profile", "deleted_at IS NULL AND profile_visibility<>'private' AND EXISTS (SELECT 1 FROM job_application a "
                            f"WHERE a.candidate_profile_id=candidate_profile.id AND a.application_status IN {GOOD})")
    if role == "gig-worker":
        return db.random_id("gig_worker_profile", "is_active AND EXISTS (SELECT 1 FROM gig_application a JOIN gig_assignment s ON s.gig_application_id=a.id "
                            "WHERE a.gig_worker_profile_id=gig_worker_profile.id AND s.assignment_status='completed')")
    if role in ("recruiter", "account"):
        return db.random_id("recruiter_mapping", "is_active AND EXISTS (SELECT 1 FROM job_requirement j WHERE j.created_by_user_id=recruiter_mapping.recruiter_user_id)",
                            column="recruiter_user_id")
    if role == "employer":
        return db.random_id("organisation", "deleted_at IS NULL AND account_status='active' AND organisation_type<>'institution' AND EXISTS "
                            "(SELECT 1 FROM job_requirement j WHERE j.organisation_id=organisation.id AND j.job_status='open')")
    if role == "consultant":
        return db.random_id("sourcing_request", "consultant_user_id IS NOT NULL", column="consultant_user_id")
    if role == "college":

        names = list(avg.get("college") or {})
        return random.choice(names) if names else None
    return None


def search(db, text):
    """Names of people and companies that contain a word starting with the text."""
    t = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    first, inner = t + "%", "% " + t + "%"
    live = "u.deleted_at IS NULL AND u.account_status='active' AND (u.display_name LIKE %s OR u.display_name LIKE %s)"
    role = lambda code: ("SELECT u.id, u.display_name name FROM access_role ar JOIN user_role ur ON ur.access_role_id=ar.id "
                         f"JOIN user_account u ON u.id=ur.user_account_id WHERE ar.role_code='{code}' AND {live} LIMIT 5")
    out = []

    def add(kind, page, rows, sub):
        out.extend({"kind": kind, "page": page, "id": r["id"], "name": r["name"], "sub": r.get("sub") or sub} for r in rows)
    add("Company", "employer", db.rows("SELECT o.id, o.organisation_name name, i.industry_name sub FROM organisation o LEFT JOIN industry i ON i.id=o.industry_id "
        "WHERE o.organisation_type<>'institution' AND o.deleted_at IS NULL AND (o.organisation_name LIKE %s OR o.organisation_name LIKE %s) LIMIT 6", (first, inner)), "")
    add("Recruiter", "recruiter", db.rows("SELECT u.id, u.display_name name, o.organisation_name sub FROM recruiter_mapping m JOIN user_account u ON u.id=m.recruiter_user_id "
        f"JOIN organisation o ON o.id=m.organisation_id WHERE m.is_active AND {live} LIMIT 5", (first, inner)), "")
    add("Consultant", "consultant", db.rows(role("consultant"), (first, inner)), "Recruitment consultant")
    add("Gig worker", "gig-worker", db.rows("SELECT g.id, u.display_name name, g.profile_summary sub FROM gig_worker_profile g JOIN user_account u ON u.id=g.user_account_id "
        f"WHERE g.is_active AND {live} LIMIT 5", (first, inner)), "")
    add("Candidate", "candidate", db.rows("SELECT c.id, u.display_name name, c.headline sub FROM user_account u STRAIGHT_JOIN candidate_profile c ON c.user_account_id=u.id "
        f"WHERE {live} AND c.deleted_at IS NULL AND c.profile_visibility<>'private' LIMIT 6", (first, inner)), "")
    return out
