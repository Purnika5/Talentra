"""Match score: how well a candidate and a job fit, from 0 to 100, with the reasons.

Plain rules on data that both sides entered themselves. It never uses name, age, gender or language, and it never decides anything:
it sorts and explains. The skills decide: they give up to 60 points, and experience, place and pay together up to 40 more, but only in
the same share as the skills fit. Somebody without any of the skills gets 0. A part that nobody filled in is left out instead of counted as zero.
"""
from __future__ import annotations

from .db import known, marks

SKILLS, EXPERIENCE, PLACE, PAY = 60, 20, 15, 5          # what each part is worth; the last three make up the other 40


def jobs(db, ids):
    """What the score needs to know about these jobs."""
    if not ids:
        return {}
    out = {r["id"]: {**r, "skills": []} for r in db.rows(
        "SELECT j.id, j.min_experience_months lo, j.max_experience_months hi, j.city_id city, c.name city_name, w.code work, j.max_salary pay, j.currency_code cur "
        f"FROM job_requirement j LEFT JOIN city c ON c.id=j.city_id LEFT JOIN work_type w ON w.id=j.work_type_id WHERE j.id IN ({marks(ids)})", ids)}
    for r in db.rows(f"SELECT k.job_requirement_id j, k.skill_id id, s.skill_name name, k.is_mandatory must FROM job_skill k JOIN skill s ON s.id=k.skill_id WHERE k.job_requirement_id IN ({marks(ids)}) ORDER BY k.is_mandatory DESC, s.skill_name", ids):
        out[r["j"]]["skills"].append(r)
    return out


def people(db, ids):
    """What the score needs to know about these candidates."""
    if not ids:
        return {}
    out = {r["id"]: {**r, "skills": set(), "cities": {r["city"]} - {None}, "moves": False, "pay": None, "cur": None} for r in db.rows(
        f"SELECT id, total_experience_months months, current_city_id city FROM candidate_profile WHERE id IN ({marks(ids)})", ids)}
    for r in db.rows(f"SELECT candidate_profile_id c, skill_id s FROM candidate_skill WHERE candidate_profile_id IN ({marks(ids)})", ids):
        out[r["c"]]["skills"].add(r["s"])
    if known(db, "candidate_career_preference"):
        for r in db.rows(f"SELECT candidate_profile_id c, expected_salary pay, currency_code cur, is_willing_to_relocate moves FROM candidate_career_preference WHERE candidate_profile_id IN ({marks(ids)})", ids):
            out[r["c"]].update(pay=r["pay"], cur=r["cur"], moves=bool(r["moves"]))
        for r in db.rows(f"SELECT candidate_profile_id c, city_id FROM candidate_preferred_city WHERE candidate_profile_id IN ({marks(ids)})", ids):
            out[r["c"]]["cities"].add(r["city_id"])
    return out


def _years(months):
    return "no experience" if not months else f"{months} months" if months < 12 else f"{months / 12:.1f}".rstrip("0").rstrip(".") + (" year" if months == 12 else " years")


def score(job, person, own=True):
    """`own` is the candidate's own view. A company sees neither the wishes about pay nor the wishes about places."""
    parts = []                                          # name, points, out of, reason
    have = [s["name"] for s in job["skills"] if s["id"] in person["skills"]]
    lack = [s["name"] for s in job["skills"] if s["id"] not in person["skills"]]
    if job["skills"]:
        weight = lambda s: 2 if s["must"] else 1
        full = sum(map(weight, job["skills"]))
        got = sum(weight(s) for s in job["skills"] if s["id"] in person["skills"])
        parts.append(("Skills", SKILLS * got / full, SKILLS, f"{len(have)} of {len(job['skills'])} skills"))
    lo, hi, months = job["lo"] or 0, job["hi"], person["months"] or 0
    if months < lo:
        parts.append(("Experience", EXPERIENCE * months / lo, EXPERIENCE, f"{_years(months)}, the job asks for {_years(lo)}"))
    elif hi is not None and months > hi:
        parts.append(("Experience", EXPERIENCE * .7, EXPERIENCE, f"{_years(months)}, more than the job asks for"))
    else:
        parts.append(("Experience", EXPERIENCE, EXPERIENCE, f"{_years(months)}, as the job asks"))
    if job["work"] == "remote":
        parts.append(("Place", PLACE, PLACE, "Work from home"))
    elif job["city"] and person["cities"]:
        near, wish = job["city"] == person["city"], job["city"] in person["cities"]
        if near or (own and wish):
            parts.append(("Place", PLACE, PLACE, f"In {job['city_name']}" if near else f"{job['city_name']} is a city you chose"))
        elif own and person["moves"]:
            parts.append(("Place", PLACE * .6, PLACE, f"In {job['city_name']}, and you are willing to move"))
        else:
            parts.append(("Place", 0, PLACE, f"In {job['city_name']}, another city"))
    if own and person["pay"] and job["pay"] and person["cur"] == job["cur"]:
        parts.append(("Pay", PAY * min(1, job["pay"] / person["pay"]), PAY, "Reaches the salary you want" if job["pay"] >= person["pay"] else "Below the salary you want"))
    rest = [p for p in parts if p[0] != "Skills"]
    other = sum(p[1] for p in rest) / sum(p[2] for p in rest)
    skill = got / full if job["skills"] else None
    return {"score": round(100 * other if skill is None else skill * (SKILLS + (100 - SKILLS) * other)), "have": have, "lack": lack,
            "parts": [{"name": n, "share": round(100 * a / b), "why": why} for n, a, b, why in parts]}


def for_candidate(db, candidate, ids):
    """Scores of these jobs for one candidate."""
    me = people(db, [candidate]).get(candidate)
    return {i: score(j, me) for i, j in jobs(db, ids).items()} if me else {}


def for_job(db, job, ids):
    """Scores of these candidates for one job, as the company may see them."""
    j = jobs(db, [job]).get(job)
    return {i: score(j, p, own=False) for i, p in people(db, ids).items()} if j else {}
