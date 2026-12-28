"""Averages over all similar users, and the platform-wide numbers.

These read millions of rows, so they are worked out once in the background, saved in .cache/ and
reused until the amount of data in the database changes.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from .db import Error, explain_error, known

BAND = ("CASE WHEN c.total_experience_months=0 THEN 0 WHEN c.total_experience_months<36 THEN 1 "
        "WHEN c.total_experience_months<60 THEN 2 ELSE 3 END")
BAND_NAMES = ["freshers", "candidates with under 3 years of experience",
              "candidates with 3 to 5 years of experience", "candidates with over 5 years of experience"]
GOOD = "('shortlisted','interview','offered','joined')"
FINGERPRINT_TABLES = ["user_account", "job_requirement", "job_application", "interview", "gig_rating", "wallet_ledger",
                      "application_status_history", "candidate_skill", "profile_view_history", "audit_event", "fact_gig"]
VERSION = 3


def pct(a, b):
    return round(100.0 * float(a or 0) / float(b), 2) if b else None


def per(a, b, digits=2):
    return round(float(a or 0) / float(b), digits) if b else None


def candidate(db):
    out = {}
    for r in db.rows(f"SELECT {BAND} b, COUNT(*) n, AVG(c.completion_score) score FROM candidate_profile c "
                     "WHERE c.deleted_at IS NULL GROUP BY b"):
        out[str(r["b"])] = {"n": r["n"], "completeness": round(r["score"], 1)}

    def add(sql, fill):
        for r in db.rows(sql):
            g = out.get(str(r["b"]))
            if g:
                fill(g, r)
    base = "FROM candidate_profile c JOIN {} WHERE c.deleted_at IS NULL GROUP BY b"
    add(f"SELECT {BAND} b, COUNT(*) n, SUM(a.application_status IN {GOOD}) good " +
        base.format("job_application a ON a.candidate_profile_id=c.id"),
        lambda g, r: g.update(applications=per(r["n"], g["n"]), shortlisted=pct(r["good"], r["n"])))
    add(f"SELECT {BAND} b, COUNT(*) n " + base.format("job_application a ON a.candidate_profile_id=c.id "
        "JOIN interview i ON i.job_application_id=a.id"), lambda g, r: g.update(interviews=per(r["n"], g["n"])))
    add(f"SELECT {BAND} b, COUNT(*) n " + base.format("profile_view_history v ON v.candidate_profile_id=c.id"),
        lambda g, r: g.update(views=per(r["n"], g["n"])))
    add(f"SELECT {BAND} b, COUNT(*) n " + base.format("candidate_skill s ON s.candidate_profile_id=c.id"),
        lambda g, r: g.update(skills=per(r["n"], g["n"])))
    return out


def gig(db):
    n = db.value("SELECT COUNT(*) FROM gig_worker_profile WHERE is_active")
    if not n:
        return {}
    a = db.row("SELECT COUNT(*) n, SUM(a.application_status='accepted') ok FROM gig_application a "
               "JOIN gig_worker_profile g ON g.id=a.gig_worker_profile_id WHERE g.is_active")
    d = db.row("SELECT SUM(s.assignment_status='completed') done, AVG(r.rating) rating FROM gig_assignment s "
               "JOIN gig_application a ON a.id=s.gig_application_id JOIN gig_worker_profile g ON g.id=a.gig_worker_profile_id "
               "LEFT JOIN gig_rating r ON r.gig_assignment_id=s.id WHERE g.is_active")
    e = db.value("SELECT SUM(e.total_amount) FROM gig_earning_reconciliation e JOIN gig_assignment s ON s.id=e.gig_assignment_id "
                 "JOIN gig_application a ON a.id=s.gig_application_id JOIN gig_worker_profile g ON g.id=a.gig_worker_profile_id "
                 "WHERE g.is_active")
    f = db.value("SELECT COUNT(*) FROM gig_worker_list l JOIN gig_worker_profile g ON g.id=l.gig_worker_profile_id "
                 "WHERE g.is_active AND l.list_type='favourite'")
    return {"all": {"n": n, "earned": per(e, n, 1), "finished": per(d["done"], n), "rating": round(d["rating"], 2) if d["rating"] else None,
                    "applied": per(a["n"], n), "accepted": pct(a["ok"], a["n"]), "favourite": per(f, n)}}


def recruiter_and_employer(db):
    rec = db.value("SELECT COUNT(DISTINCT recruiter_user_id) FROM recruiter_mapping WHERE is_active")
    orgs = db.value("SELECT COUNT(*) FROM organisation WHERE organisation_type<>'institution' AND account_status='active' AND deleted_at IS NULL")
    if not rec or not orgs:
        return {}
    j = db.row("SELECT COUNT(*) n, SUM(job_status='filled') filled, SUM(job_status='open') opened FROM job_requirement "
               "WHERE deleted_at IS NULL AND job_status<>'draft'")
    a = db.row(f"SELECT COUNT(*) n, SUM(application_status IN {GOOD}) good, SUM(application_status='joined') joined FROM job_application")
    iv = db.value("SELECT COUNT(*) FROM interview")
    rating = db.value("SELECT AVG(rating_value) FROM company_data_reference WHERE reference_type='rating'")
    dl = db.value("SELECT COUNT(*) FROM profile_download_history")
    return {"recruiter": {"n": rec, "jobs": per(j["n"], rec), "applications": per(a["n"], rec, 1), "shortlisted": pct(a["good"], a["n"]),
                          "interviews": per(iv, rec, 1), "joined": per(a["joined"], rec), "filled": pct(j["filled"], j["n"])},
            "employer": {"n": orgs, "open": per(j["opened"], orgs), "per_job": per(a["n"], j["n"], 1), "joined": per(a["joined"], orgs),
                         "join_rate": pct(a["joined"], a["n"]), "rating": round(rating, 2) if rating else None,
                         "downloads": per(dl, orgs)}}


def consultant(db):
    ids = "(SELECT ur.user_account_id uid FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ar.role_code='consultant') u"
    n = db.value(f"SELECT COUNT(*) FROM {ids}")
    if not n:
        return {}
    r = db.row("SELECT COUNT(*) n, SUM(request_status='accepted') ok FROM sourcing_request WHERE consultant_user_id IS NOT NULL")
    s = db.row("SELECT COUNT(*) n, SUM(s.shortlist_status='accepted_by_employer') ok FROM sourcing_shortlist s "
               "JOIN sourcing_request r ON r.id=s.sourcing_request_id WHERE r.consultant_user_id IS NOT NULL")
    d = db.value(f"SELECT COUNT(*) FROM {ids} JOIN profile_download_history d ON d.actor_user_id=u.uid")
    w = db.value(f"SELECT SUM(IF(l.entry_type='debit',-l.amount,l.amount)) FROM {ids} JOIN wallet w ON w.user_account_id=u.uid "
                 "JOIN wallet_ledger l ON l.wallet_id=w.id")
    return {"all": {"n": n, "requests": per(r["n"], n), "accepted": pct(r["ok"], r["n"]), "proposed": per(s["n"], n),
                    "taken": pct(s["ok"], s["n"]), "downloads": per(d, n), "balance": per(w, n, 1)}}


def college(db):
    """One row per college name in the education history, because students are linked by that name."""
    who = "(SELECT DISTINCT institution_name name, candidate_profile_id cid FROM candidate_education) e"
    out = {r["name"]: {"students": r["n"], "completeness": round(r["score"], 1)} for r in db.rows(
        f"SELECT e.name, COUNT(*) n, AVG(c.completion_score) score FROM {who} JOIN candidate_profile c ON c.id=e.cid "
        "WHERE c.deleted_at IS NULL GROUP BY e.name ORDER BY n DESC LIMIT 200")}
    for r in db.rows(f"SELECT e.name, COUNT(*) n, SUM(a.application_status IN {GOOD}) good, SUM(a.application_status='joined') joined "
                     f"FROM {who} JOIN job_application a ON a.candidate_profile_id=e.cid GROUP BY e.name"):
        g = out.get(r["name"])
        if g:
            g.update(applications=per(r["n"], g["students"]), shortlisted=pct(r["good"], r["n"]), joined=pct(r["joined"], g["students"]))
    for r in db.rows(f"SELECT e.name, AVG(100*t.score/t.maximum_score) s FROM {who} JOIN candidate_assessment t ON t.candidate_profile_id=e.cid "
                     "WHERE t.maximum_score>0 GROUP BY e.name"):
        if r["name"] in out and r["s"] is not None:
            out[r["name"]]["score"] = round(r["s"], 1)
    for r in db.rows("SELECT institution_name name, field_of_study field, COUNT(*) n FROM candidate_education "
                     "WHERE field_of_study IS NOT NULL GROUP BY 1,2 ORDER BY n DESC"):
        if r["name"] in out:
            out[r["name"]].setdefault("fields", []).append([r["field"], r["n"]])
    return out


def platform(db):
    top = ("SELECT {col} label, COUNT(*) value FROM job_requirement j JOIN {t} x ON x.id=j.{fk} "
           "WHERE j.job_status='open' AND j.publish_state='published' AND j.deleted_at IS NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 10")
    pair = lambda sql: [[r["label"], r["value"]] for r in db.rows(sql)]
    return {
        "steps": dict(pair("SELECT new_status label, COUNT(DISTINCT job_application_id) value FROM application_status_history GROUP BY 1")),
        "status": dict(pair("SELECT application_status label, COUNT(*) value FROM job_application GROUP BY 1")),
        "jobs": pair("SELECT job_status label, COUNT(*) value FROM job_requirement WHERE deleted_at IS NULL GROUP BY 1 ORDER BY 2 DESC"),
        "roles": pair(top.format(col="x.role_name", t="job_role", fk="job_role_id")),
        "cities": pair(top.format(col="x.name", t="city", fk="city_id")),
        "months": pair("SELECT applied_date_key DIV 100 label, SUM(application_count) value FROM fact_application "
                       "WHERE applied_date_key IS NOT NULL GROUP BY 1 ORDER BY 1"),
        "gigs": pair("SELECT gig_status label, COUNT(*) value FROM gig_request GROUP BY 1 ORDER BY 2 DESC"),
        "logins": pair("SELECT COALESCE(failure_reason,'unknown') label, COUNT(*) value FROM login_attempt WHERE NOT success GROUP BY 1 ORDER BY 2 DESC"),
        "overlaps": db.value("SELECT COUNT(*) FROM audit_event WHERE action_code='gig_assignment.overlap_blocked'"),
        "people": db.value("SELECT COUNT(*) FROM user_account WHERE deleted_at IS NULL"),
        "companies": db.value("SELECT COUNT(*) FROM organisation WHERE organisation_type<>'institution' AND deleted_at IS NULL"),
    }


def kpis(db):
    from .studio import work_out
    return work_out(db)


PARTS = [("platform", platform), ("gig", gig), ("company", recruiter_and_employer), ("consultant", consultant),
         ("candidate", candidate), ("college", college), ("kpis", kpis)]


class Averages:
    def __init__(self, db, folder: Path, address: str):
        safe = "".join(ch if ch.isalnum() else "_" for ch in f"{address}_{db.name}")
        self.db, self.file = db, folder / f"{safe}.json"
        self.data, self.errors, self.mark = {}, {}, None
        self.running, self.checked = False, 0.0
        self._lock = threading.Lock()

    @staticmethod
    def close(a, b):
        """True when the data grew by less than 2%, as in normal use of the site. Then the saved averages are still good."""
        return bool(a and b) and len(a) == len(b) and a[0] == b[0] and all(abs(x - y) <= max(50, 0.02 * max(x, y)) for x, y in zip(a[1:], b[1:]))

    def fingerprint(self):
        return [10 * VERSION + known(self.db, "agg_application_month")] + [self.db.value(f"SELECT COALESCE(MAX(id),0) FROM {t}") for t in FINGERPRINT_TABLES]

    def refresh(self, force=False):
        """Start the background work if the data changed since the last time."""
        with self._lock:
            if self.running or (not force and time.time() - self.checked < 60):
                return
            self.running, self.checked = True, time.time()
        threading.Thread(target=self._work, args=(force,), daemon=True).start()

    def _work(self, force):
        try:
            mark = self.fingerprint()
            if not force and self.close(mark, self.mark):
                return
            if not force and self.mark is None and self.file.exists():
                try:
                    saved = json.loads(self.file.read_text(encoding="utf-8"))
                    if self.close(saved["mark"], mark):
                        self.data, self.mark = saved["data"], saved["mark"]
                        return
                except (ValueError, KeyError, OSError):
                    pass
            self.data, self.errors = {}, {}
            for name, fn in PARTS:
                t = time.time()
                try:
                    self.data[name] = fn(self.db)
                    print(f"  averages: {name} ready in {time.time() - t:.1f}s", flush=True)
                except Error as err:
                    self.errors[name] = explain_error(err)
                    print(f"  averages: {name} failed: {self.errors[name]}", flush=True)
            if not self.errors:
                self.mark = mark
                try:
                    self.file.parent.mkdir(exist_ok=True)
                    self.file.write_text(json.dumps({"mark": mark, "data": self.data}, ensure_ascii=False), encoding="utf-8")
                except OSError as err:
                    print(f"  averages could not be saved: {err}", flush=True)
        except Error as err:
            print("  averages:", explain_error(err), flush=True)
        finally:
            self.running = False

    def state(self):
        return {"running": self.running, "ready": list(self.data), "total": len(PARTS), "errors": self.errors}
