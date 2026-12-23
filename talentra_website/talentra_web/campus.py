"""Placement officers see the students of their own college, and no other candidates."""
from __future__ import annotations

from .core import need_org, route, whole
from .people import ALIVE, BASE, FOUND, UNBLOCKED


@route("students", perm="campus.manage_drives")
def students(me, q, db):
    """A student belongs to the college when an education entry on their profile has the college's name. Private profiles stay hidden."""
    before = whole(q, "before", "Page", required=False)
    rows = db.rows(f"SELECT c.id, u.display_name name, c.headline, ci.name city, e.field_of_study field, e.end_date until, c.completion_score score, "
                   "(SELECT COUNT(*) FROM job_application a WHERE a.candidate_profile_id=c.id) applied, (SELECT COUNT(*) FROM job_application a WHERE a.candidate_profile_id=c.id AND a.application_status IN ('offered','joined')) offers "
                   f"{BASE} JOIN candidate_education e ON e.candidate_profile_id=c.id WHERE e.institution_name=%s AND {ALIVE} AND {FOUND} AND {UNBLOCKED}" + (" AND c.id<%s" if before else "") +
                   " ORDER BY c.id DESC LIMIT 51", (me.org["name"] if need_org(me) else "", me.id, me.org_id, *([before] if before else [])))
    return {"college": me.org["name"], "rows": rows[:50], "more": len(rows) > 50}
