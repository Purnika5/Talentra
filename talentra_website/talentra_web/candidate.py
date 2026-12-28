"""The candidate's own pages: profile, resume, self-assessment and blocking. Everything here works on the signed-in person only."""
from __future__ import annotations

import json

from .core import Bad, NotFound, choice, day, id_list, in_order, lookup, need_candidate, route, text, whole, yes
from .db import known, marks, now

VISIBILITY = ("public", "limited", "private")
LISTS = {
    "skill": ("candidate_skill", "SELECT k.id, s.skill_name a, k.proficiency_level b, k.years_experience c FROM candidate_skill k JOIN skill s ON s.id=k.skill_id WHERE k.candidate_profile_id=%s ORDER BY c DESC"),
    "language": ("candidate_language", "SELECT k.id, l.language_name a, k.proficiency_level b FROM candidate_language k JOIN language l ON l.id=k.language_id WHERE k.candidate_profile_id=%s ORDER BY a"),
    "education": ("candidate_education", "SELECT k.id, k.institution_name a, CONCAT_WS(', ', q.qualification_name, k.field_of_study) b, k.start_date s, k.end_date e FROM candidate_education k "
                  "LEFT JOIN qualification q ON q.id=k.qualification_id WHERE k.candidate_profile_id=%s ORDER BY s DESC"),
    "experience": ("candidate_experience", "SELECT k.id, k.job_title a, k.employer_name b, k.start_date s, k.end_date e, k.is_current now FROM candidate_experience k WHERE k.candidate_profile_id=%s ORDER BY s DESC"),
    "project": ("candidate_project", "SELECT k.id, k.project_name a, CONCAT_WS(', ', k.role_name, k.outcome) b, k.start_date s, k.end_date e FROM candidate_project k WHERE k.candidate_profile_id=%s ORDER BY s DESC"),
    "accomplishment": ("candidate_accomplishment", "SELECT k.id, k.title a, CONCAT_WS(', ', k.issuer_name, k.description) b, k.accomplishment_type_code c, k.achieved_on e FROM candidate_accomplishment k WHERE k.candidate_profile_id=%s ORDER BY e DESC, k.id DESC"),
}
KINDS = ("publication", "patent", "award", "volunteering", "test_score")


def details(db, cid):
    d = {name: db.rows(sql, (cid,)) if known(db, table) else [] for name, (table, sql) in LISTS.items()}
    links = db.rows("SELECT x.candidate_experience_id e, x.candidate_skill_id k FROM candidate_experience_skill x JOIN candidate_experience e ON e.id=x.candidate_experience_id WHERE e.candidate_profile_id=%s", (cid,)) if known(db, "candidate_experience_skill") else []
    for r in d["experience"]:                       # which skills belong to a position, and the other way round
        r["skills"] = [{"id": k["id"], "name": k["a"]} for k in d["skill"] if {"e": r["id"], "k": k["id"]} in links]
    for k in d["skill"]:
        k["used"] = [r["a"] for r in d["experience"] if {"e": r["id"], "k": k["id"]} in links]
    return d


@route("profile", perm="profile.edit_own")
def profile(me, q, db):
    cid = need_candidate(me)
    p = db.row("SELECT first_name, last_name, date_of_birth, headline, summary, current_city_id city_id, profile_visibility visibility, completion_score score, resume_visibility, total_experience_months months "
               "FROM candidate_profile WHERE id=%s", (cid,))
    return {"profile": p, "lists": details(db, cid), "privacy": privacy(db, me.id)}


def privacy(db, uid):
    v = db.value("SELECT privacy_settings FROM user_preference WHERE user_account_id=%s", (uid,))
    return {"searchable": True, "show_phone": False, "show_email": False, **(json.loads(v) if v else {})}


def rescore(tx, cid):
    """The profile score is the share of ten things that are filled in. Months of experience follow from the work history."""
    p = tx.row("SELECT headline, summary, current_city_id city, date_of_birth dob FROM candidate_profile WHERE id=%s", (cid,))
    n = {k: tx.value(f"SELECT COUNT(*) FROM {t} WHERE candidate_profile_id=%s", (cid,)) for k, (t, _) in LISTS.items() if known(tx, t)}
    resume = tx.value("SELECT COUNT(*) FROM resume_version WHERE candidate_profile_id=%s", (cid,))
    done = [True, p["headline"], p["summary"], p["city"], p["dob"], n["skill"] >= 3, n["language"], n["education"], n["experience"] or n["project"], resume]
    months = tx.value("SELECT COALESCE(SUM(GREATEST(TIMESTAMPDIFF(MONTH,start_date,COALESCE(end_date,UTC_DATE())),0)),0) FROM candidate_experience WHERE candidate_profile_id=%s", (cid,))
    tx.update("candidate_profile", cid, completion_score=sum(10 for d in done if d), total_experience_months=int(months))


@route("profile-save", perm="profile.edit_own", write=True)
def profile_save(me, q, tx):
    cid = need_candidate(me)
    first, last = text(q, "first_name", "First name", 74), text(q, "last_name", "Last name", 74, required=False)
    dob, see = day(q, "date_of_birth", "Date of birth", required=False), choice(q, "visibility", "who can see your profile", VISIBILITY)
    if dob and not 14 <= (now().date() - dob).days / 365.25 <= 100:
        raise Bad("You must be at least 14 years old.", field="date_of_birth")
    tx.update("candidate_profile", cid, first_name=first, last_name=last, date_of_birth=dob, headline=text(q, "headline", "Headline", 250, required=False),
              summary=text(q, "summary", "About you", 4000, required=False), current_city_id=lookup(tx, "city", whole(q, "city_id", "City", required=False), "a city", "city_id", False),
              profile_visibility=see, resume_visibility=yes(q, "resume_visibility"))
    tx.update("user_account", me.id, display_name=" ".join(filter(None, (first, last))))
    settings = json.dumps({**privacy(tx, me.id), **{k: yes(q, k) for k in ("searchable", "show_phone", "show_email")}})
    if not tx.run("UPDATE user_preference SET profile_visibility=%s, privacy_settings=%s, updated_by=%s, updated_at=UTC_TIMESTAMP() WHERE user_account_id=%s", (see, settings, me.id, me.id)):
        if not tx.value("SELECT id FROM user_preference WHERE user_account_id=%s", (me.id,)):
            tx.insert("user_preference", user_account_id=me.id, profile_visibility=see, privacy_settings=settings)
    rescore(tx, cid)
    tx.audit("candidate_profile.update", "candidate_profile", cid)
    return {"ok": True}


@route("profile-add", perm="profile.edit_own", write=True)
def profile_add(me, q, tx):
    cid, kind = need_candidate(me), choice(q, "kind", "a section", LISTS)
    table = LISTS[kind][0]
    if not known(tx, table):
        raise Bad("This section comes with the database upgrade. Run UPGRADE_DATABASE.bat first.")
    if tx.value(f"SELECT COUNT(*) FROM {table} WHERE candidate_profile_id=%s", (cid,)) >= 50:
        raise Bad("That list is full.")
    if kind in ("skill", "language"):
        other = whole(q, "ref_id", kind.capitalize())
        lookup(tx, kind, other, f"a {kind}", "ref_id")
        if tx.value(f"SELECT id FROM {table} WHERE candidate_profile_id=%s AND {kind}_id=%s", (cid, other)):
            raise Bad(f"This {kind} is on your profile already.", field="ref_id")
        level = choice(q, "level", "a level", ("beginner", "intermediate", "advanced", "expert") if kind == "skill" else ("basic", "conversational", "fluent", "native"))
        extra = {"years_experience": whole(q, "years", "Years", 0, 60, required=False)} if kind == "skill" else {}
        tx.insert(table, candidate_profile_id=cid, **{f"{kind}_id": other}, proficiency_level=level, **extra)
    elif kind == "accomplishment":
        on = day(q, "end", "Date", required=False)
        if on and on > now().date():
            raise Bad("The date is in the future.", field="end")
        tx.insert(table, candidate_profile_id=cid, accomplishment_type_code=choice(q, "type", "a kind", KINDS), title=text(q, "title", "Title", 200), issuer_name=text(q, "place", "Given by", 150, required=False),
                  achieved_on=on, description=text(q, "about", "Description", 1000, required=False))
    else:
        start, end = day(q, "start", "Start date", required=kind == "experience"), day(q, "end", "End date", required=False)
        in_order(start, end, "The end date is before the start date.", "end")
        if start and start > now().date():
            raise Bad("The start date is in the future.", field="start")
        dates = {"start_date": start, "end_date": end}
        if kind == "education":
            tx.insert(table, candidate_profile_id=cid, institution_name=text(q, "place", "College or school", 200), field_of_study=text(q, "field", "Field of study", 150, required=False),
                      qualification_id=lookup(tx, "qualification", whole(q, "ref_id", "Qualification"), "a qualification", "ref_id"), **dates)
        elif kind == "experience":
            tx.insert(table, candidate_profile_id=cid, job_title=text(q, "title", "Job title", 150), employer_name=text(q, "place", "Company", 200), is_current=end is None,
                      employment_type_id=lookup(tx, "employment_type", whole(q, "ref_id", "Job type", required=False), "a job type", "ref_id", False),
                      description=text(q, "about", "What you did", 2000, required=False), **dates)
        else:
            tx.insert(table, candidate_profile_id=cid, project_name=text(q, "title", "Project name", 200), role_name=text(q, "field", "Your role", 150, required=False),
                      outcome=text(q, "about", "Result", 500, required=False), project_type="candidate", **dates)
    rescore(tx, cid)
    return {"ok": True}


@route("profile-remove", perm="profile.edit_own", write=True)
def profile_remove(me, q, tx):
    cid, kind = need_candidate(me), choice(q, "kind", "a section", LISTS)
    entry = whole(q, "id", "Entry")
    if kind in ("skill", "experience") and known(tx, "candidate_experience_skill") and tx.value(f"SELECT id FROM {LISTS[kind][0]} WHERE id=%s AND candidate_profile_id=%s", (entry, cid)):
        tx.run(f"DELETE FROM candidate_experience_skill WHERE candidate_{kind}_id=%s", (entry,))
    if not tx.run(f"DELETE FROM {LISTS[kind][0]} WHERE id=%s AND candidate_profile_id=%s", (entry, cid)):
        raise NotFound("That entry is gone already.")
    rescore(tx, cid)
    return {"ok": True}


@route("skills-used", perm="profile.edit_own", write=True)
def skills_used(me, q, tx):
    """Which of their skills a candidate used in one position. The list replaces the one before."""
    cid, job, ids = need_candidate(me), whole(q, "id", "Position"), id_list(q, "skills", 50)
    if not known(tx, "candidate_experience_skill"):
        raise Bad("This comes with the database upgrade. Run UPGRADE_DATABASE.bat first.")
    if not tx.value("SELECT id FROM candidate_experience WHERE id=%s AND candidate_profile_id=%s", (job, cid)):
        raise NotFound("That position is gone already.")
    if ids and tx.value(f"SELECT COUNT(*) FROM candidate_skill WHERE candidate_profile_id=%s AND id IN ({marks(ids)})", (cid, *ids)) != len(ids):
        raise Bad("Choose skills from your own profile.", field="skills")
    tx.run("DELETE FROM candidate_experience_skill WHERE candidate_experience_id=%s", (job,))
    for k in ids:
        tx.insert("candidate_experience_skill", candidate_experience_id=job, candidate_skill_id=k)
    return {"ok": True}


# ---------------------------------------------------------------- resume
@route("resumes", perm="resume.create")
def resumes(me, q, db):
    cid = need_candidate(me)
    return {"templates": db.rows("SELECT id, template_name name FROM resume_template WHERE is_active ORDER BY id"),
            "rows": db.rows("SELECT id, version_number n, resume_title title, is_current now, created_at, resume_body body FROM resume_version WHERE candidate_profile_id=%s ORDER BY version_number DESC LIMIT 20", (cid,))}


@route("resume-draft", perm="resume.create")
def resume_draft(me, q, db):
    """A resume text made from the profile. The person can edit it before saving."""
    cid = need_candidate(me)
    p, d = db.row("SELECT c.headline, c.summary, ci.name city FROM candidate_profile c LEFT JOIN city ci ON ci.id=c.current_city_id WHERE c.id=%s", (cid,)), details(db, cid)
    span = lambda r: f" ({(r['s'] or '')[:7]} to {'now' if not r['e'] else r['e'][:7]})" if r["s"] else ""
    parts = [me.name, " · ".join(filter(None, (p["headline"], p["city"])))]
    for title, lines in (("ABOUT", [p["summary"]] if p["summary"] else []), ("SKILLS", [", ".join(r["a"] for r in d["skill"])] if d["skill"] else []),
                         ("EXPERIENCE", [f"{r['a']}, {r['b']}{span(r)}" + (f"\n  Skills: {', '.join(k['name'] for k in r['skills'])}" if r["skills"] else "") for r in d["experience"]]), ("EDUCATION", [f"{r['a']}: {r['b']}{span(r)}" for r in d["education"]]),
                         ("PROJECTS", [f"{r['a']}{': ' + r['b'] if r['b'] else ''}" for r in d["project"]]), ("ACCOMPLISHMENTS", [r["a"] + (f", {r['b']}" if r["b"] else "") + (f" ({r['e'][:4]})" if r["e"] else "") for r in d["accomplishment"]]), ("LANGUAGES", [", ".join(f"{r['a']} ({r['b']})" for r in d["language"])] if d["language"] else [])):
        if lines:
            parts.append("\n" + title + "\n" + "\n".join(lines))
    return {"title": f"{me.name}, resume"[:200], "body": "\n".join(x for x in parts if x)}


@route("resume-save", perm="resume.create", write=True)
def resume_save(me, q, tx):
    cid = need_candidate(me)
    tx.row("SELECT id FROM candidate_profile WHERE id=%s FOR UPDATE", (cid,))
    n = (tx.value("SELECT MAX(version_number) FROM resume_version WHERE candidate_profile_id=%s", (cid,)) or 0) + 1
    tx.run("UPDATE resume_version SET is_current=FALSE, updated_by=%s WHERE candidate_profile_id=%s AND is_current", (me.id, cid))
    rid = tx.insert("resume_version", candidate_profile_id=cid, resume_template_id=lookup(tx, "resume_template", whole(q, "template_id", "Template"), "a template", "template_id"), version_number=n,
                    resume_title=text(q, "title", "Title", 200), resume_body=text(q, "body", "Resume text", 20000), is_current=True,
                    content_language_id=tx.value("SELECT id FROM language WHERE language_code=%s", (me.lang,)))
    rescore(tx, cid)
    tx.audit("resume_version.create", "resume_version", rid)
    return {"id": rid}


# ---------------------------------------------------------------- self-assessment
SELF = {"Self-assessment: Career Interests": ["I know which kind of job I want next.", "I enjoy learning new tools.", "I like solving problems with other people.", "I have read about the companies I apply to.", "I can explain my strengths in two sentences."],
        "Self-assessment: Work Style": ["I plan my day before I start.", "I finish work on time.", "I ask for help when I am stuck.", "I stay calm when plans change.", "I check my own work before I hand it over."]}


@route("assessments", perm="profile.edit_own")
def assessments(me, q, db):
    return {"tests": [{**r, "questions": SELF[r["name"]]} for r in db.rows("SELECT id, assessment_name name FROM assessment WHERE is_active") if r["name"] in SELF],
            "rows": db.rows("SELECT a.assessment_name name, k.score, k.maximum_score top, k.completed_at FROM candidate_assessment k JOIN assessment a ON a.id=k.assessment_id WHERE k.candidate_profile_id=%s "
                            "ORDER BY k.completed_at DESC LIMIT 20", (need_candidate(me),))}


@route("assessment-save", perm="profile.edit_own", write=True)
def assessment_save(me, q, tx):
    a, marks_ = tx.row("SELECT id, assessment_name name FROM assessment WHERE id=%s AND is_active", (whole(q, "id", "Test"),)), q.get("answers")
    if not a or a["name"] not in SELF:
        raise NotFound("That test is not available.")
    if not isinstance(marks_, list) or len(marks_) != len(SELF[a["name"]]) or not all(str(m) in "12345" and len(str(m)) == 1 for m in marks_):
        raise Bad("Answer every question with 1 to 5.")
    score = sum(int(m) for m in marks_) * 100 // (5 * len(marks_))
    tx.insert("candidate_assessment", candidate_profile_id=need_candidate(me), assessment_id=a["id"], score=score, maximum_score=100, completed_at=now())
    return {"score": score}


# ---------------------------------------------------------------- blocking
@route("blocks", perm="user.block")
def blocks(me, q, db):
    return {"rows": db.rows("SELECT b.id, COALESCE(o.organisation_name,u.display_name) name, IF(o.id IS NULL,'Person','Company') kind, b.reason, b.created_at FROM block_list b "
                            "LEFT JOIN organisation o ON o.id=b.blocked_organisation_id LEFT JOIN user_account u ON u.id=b.blocked_user_id WHERE b.blocker_user_id=%s ORDER BY b.id DESC", (me.id,))}


@route("block", perm="user.block", write=True)
def block(me, q, tx):
    """Only employers, recruiters and consultants can be blocked, and whole companies."""
    oid, uid = whole(q, "org_id", "Company", required=False), whole(q, "user_id", "Person", required=False)
    if bool(oid) == bool(uid):
        raise Bad("Choose a company or a person.")
    if oid and not tx.value("SELECT id FROM organisation WHERE id=%s AND organisation_type<>'institution'", (oid,)):
        raise NotFound("This company is not on Talentra.")
    if uid and not tx.value("SELECT ur.id FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ur.user_account_id=%s AND ar.role_code IN ('employer','recruiter','consultant') LIMIT 1", (uid,)):
        raise Bad("Only employers, recruiters and consultants can be blocked.")
    col, val = ("blocked_organisation_id", oid) if oid else ("blocked_user_id", uid)
    if tx.value(f"SELECT id FROM block_list WHERE blocker_user_id=%s AND {col}=%s", (me.id, val)):
        raise Bad("You have blocked them already.")
    b = tx.insert("block_list", blocker_user_id=me.id, reason=text(q, "reason", "Reason", 500, required=False), **{col: val})
    tx.audit("block.add", "block_list", b, **{col: val})
    return {"ok": True}


@route("unblock", perm="user.block", write=True)
def unblock(me, q, tx):
    b = whole(q, "id", "Block")
    if not tx.run("DELETE FROM block_list WHERE id=%s AND blocker_user_id=%s", (b, me.id)):
        raise NotFound("That block is gone already.")
    tx.audit("block.remove", "block_list", b)
    return {"ok": True}


@route("people-who-contacted", perm="user.block")
def contacted(me, q, db):
    """Recruiters and consultants who opened or downloaded this profile, so that the person can block them."""
    return {"rows": db.rows("SELECT u.id, u.display_name name, o.id org_id, o.organisation_name org, MAX(v.viewed_at) at FROM profile_view_history v JOIN user_account u ON u.id=v.viewer_user_id "
                            "LEFT JOIN organisation_user m ON m.user_account_id=u.id AND m.valid_to IS NULL LEFT JOIN organisation o ON o.id=m.organisation_id WHERE v.candidate_profile_id=%s "
                            "GROUP BY u.id, u.display_name, o.id, o.organisation_name ORDER BY at DESC LIMIT 15", (need_candidate(me),))}
