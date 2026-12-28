"""Smart tools: Easy Job Search, Recruiter Check, Salary Guide and Scam Shield. All of them are plain rules plus SQL."""
from __future__ import annotations

import datetime as dt
import random
import re

from .db import marks

OPEN_JOBS = ("FROM job_requirement j JOIN organisation o ON o.id=j.organisation_id WHERE j.job_status='open' AND j.publish_state='published' "
             "AND j.deleted_at IS NULL AND o.account_status='active' AND o.deleted_at IS NULL")

CITY_ALIAS = {"bangalore": "Bengaluru", "blr": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "bombay": "Mumbai", "madras": "Chennai",
              "calcutta": "Kolkata", "vizag": "Visakhapatnam", "trivandrum": "Thiruvananthapuram", "cochin": "Kochi", "mysore": "Mysuru",
              "mangalore": "Mangaluru", "hyd": "Hyderabad"}
ROLE_ALIAS = {  # everyday words -> job roles in the database
    "developer": ["Software Engineer", "Python Developer", "Java Developer", "Frontend Developer", "Backend Developer", "Full Stack Developer", "Mobile App Developer", ".NET Developer"],
    "software developer": ["Software Engineer", "Full Stack Developer", "Backend Developer", "Frontend Developer"],
    "programmer": ["Software Engineer", "Python Developer", "Java Developer"], "coder": ["Software Engineer", "Python Developer", "Java Developer"],
    "app developer": ["Mobile App Developer"], "android developer": ["Mobile App Developer"], "ios developer": ["Mobile App Developer"],
    "front end": ["Frontend Developer"], "back end": ["Backend Developer"], "frontend": ["Frontend Developer"], "backend": ["Backend Developer"],
    "full stack": ["Full Stack Developer"], "tester": ["QA Engineer"], "testing": ["QA Engineer"], "qa": ["QA Engineer"],
    "designer": ["UI/UX Designer"], "ux designer": ["UI/UX Designer"], "ui designer": ["UI/UX Designer"], "dba": ["Database Administrator"],
    "driver": ["Delivery Driver"], "delivery": ["Delivery Driver"], "delivery boy": ["Delivery Driver"], "accounts": ["Accountant"],
    "accountant": ["Accountant"], "sales": ["Sales Executive"], "customer care": ["Customer Support Associate"], "call centre": ["Customer Support Associate"],
    "call center": ["Customer Support Associate"], "customer support": ["Customer Support Associate"], "hr": ["HR Recruiter"], "recruiter": ["HR Recruiter"],
    "marketing": ["Digital Marketing Specialist"], "writer": ["Content Writer"], "warehouse": ["Warehouse Associate"], "devops": ["DevOps Engineer"],
    "machine learning engineer": ["ML Engineer"], "manager": ["Project Manager"], "analyst": ["Data Analyst", "Business Analyst"],
    "trainee": ["Graduate Engineer Trainee"], "technician": ["Apprentice Technician"], "engineer": ["Software Engineer", "Data Engineer", "ML Engineer", "DevOps Engineer", "Cloud Engineer", "QA Engineer", "Mechanical Design Engineer"],
}
LEVELS = {"junior": "Junior", "jr": "Junior", "senior": "Senior", "sr": "Senior", "lead": "Lead", "associate": "Associate"}
EMPLOYMENT = {"full time": "full_time", "permanent": "full_time", "contract": "contract", "contractual": "contract", "part time": "part_time",
              "internship": "internship", "intern": "internship", "apprenticeship": "apprentice", "apprentice": "apprentice"}
WORK = {"work from home": "remote", "wfh": "remote", "remote": "remote", "hybrid": "hybrid", "on site": "onsite", "onsite": "onsite", "in office": "onsite"}
WORK_LABEL = {"remote": "Work from home", "hybrid": "Hybrid", "onsite": "At the workplace"}
FILLER = set("a an and the in at on for of to with near around my me i am im we want need looking look find search show give get any some job jobs work working "
             "role roles position positions vacancy vacancies opening openings hiring company companies pay paying salary ctc package is are please "
             "or from who that as good best new area city location based only years year yrs month monthly per annum rs inr rupees "
             "experience exp minimum least".split())


def squash(text):
    """Lower case, hyphens to spaces, single spaces, padded with spaces."""
    t = text.lower().replace("₹", " ").replace("-", " ").replace("–", " ")
    t = re.sub(r"[?!;:()\"']", " ", t)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    t = re.sub(r",|\.(?=\s|$)", " ", t)
    return " " + re.sub(r"\s+", " ", t).strip() + " "


def yearly(num, unit, period, partner_unit=""):
    """Turn '60k', '10 lakh' or '45000 a month' into rupees a year."""
    unit = unit or partner_unit or ""
    v = float(num)
    if unit in ("k", "thousand"):
        v *= 1_000
    elif unit in ("l", "lakh", "lakhs", "lac", "lacs", "lpa"):
        v *= 100_000
    elif unit in ("cr", "crore", "crores"):
        v *= 10_000_000
    if period:
        monthly = "month" in period
    else:
        monthly = v < 200_000 and unit not in ("l", "lakh", "lakhs", "lac", "lacs", "lpa")
    return v * 12 if monthly else v


NUM = r"(\d+(?:\.\d+)?)\s*(k|thousand|lpa|lakhs?|lacs?|l|crores?|cr)?\b"
PERIOD = r"(?:\s*(per month|a month|monthly|/ ?month|per annum|a year|per year|yearly|/ ?year|pa\b))?"


def understand(db, query):
    m = db.masters()
    t = squash(query)
    chips, f = [], {}

    def take(pattern):
        nonlocal t
        hit = re.search(pattern, t)
        if hit:
            t = t[:hit.start()] + " " + t[hit.end():]
            t = re.sub(r"\s+", " ", t)
            t = t if t.startswith(" ") else " " + t
        return hit

    def money_label(v):
        return f"{v / 100000:.2f}".rstrip("0").rstrip(".") + " lakh a year"

    # experience first, so that "3 years" is not read as money
    h = take(r"(?<=\s)(\d{1,2})\s*(?:\+|plus)?\s*(?:years?|yrs?)(?:\s+(?:of\s+)?(?:experience|exp))?(?=\s)")
    if h:
        f["exp"] = int(h[1])
        chips.append(["exp", f"Experience: {h[1]} year{'' if h[1] == '1' else 's'}"])
    h = take(r"(?:between |from )?" + NUM + r"\s*(?:to|and| )\s*" + NUM + PERIOD)
    if h and (h[2] or h[4] or float(h[1]) >= 1000):
        lo, hi = yearly(h[1], h[2], h[5], h[4]), yearly(h[3], h[4], h[5], h[2])
        f["min"], f["max"] = min(lo, hi), max(lo, hi)
        chips.append(["pay", f"Salary: {money_label(f['min'])} to {money_label(f['max'])}"])
    else:
        up = r"(above|over|more than|at least|minimum|min|atleast|starting|greater than|>)"
        down = r"(below|under|less than|upto|up to|maximum|max|within|<)"
        h = take(up + r"\s*(?:rs\.?|inr)?\s*" + NUM + PERIOD)
        if h:
            f["min"] = yearly(h[2], h[3], h[4])
            chips.append(["pay", f"Salary: over {money_label(f['min'])}"])
        h2 = take(down + r"\s*(?:rs\.?|inr)?\s*" + NUM + PERIOD)
        if h2:
            f["max"] = yearly(h2[2], h2[3], h2[4])
            chips.append(["pay", f"Salary: under {money_label(f['max'])}"])
        if not h and not h2:
            h = take(r"(?<=\s)" + NUM + PERIOD)
            if h and (h[2] or h[3]):
                f["min"] = yearly(h[1], h[2], h[3])
                chips.append(["pay", f"Salary: over {money_label(f['min'])}"])

    def word(w):
        return r"(?<=\s)" + re.escape(squash(w).strip()) + r"s?(?=\s)"

    for w, code in sorted(WORK.items(), key=lambda x: -len(x[0])):
        if "work" not in f and take(word(w)):
            f["work"] = code
            chips.append(["work", WORK_LABEL[code]])
    for w, code in sorted(EMPLOYMENT.items(), key=lambda x: -len(x[0])):
        if "emp" not in f and take(word(w)):
            f["emp"] = code
            chips.append(["emp", code.replace("_", " ").capitalize()])
    if take(r"(?<=\s)(fresher|freshers|fresh graduate|no experience|entry level)(?=\s)"):
        f["fresher"] = True
        chips.append(["fresher", "Freshers welcome"])

    cities = {c["name"].lower(): c for c in m["cities"]}
    names = {**{k: k for k in cities}, **{a: n.lower() for a, n in CITY_ALIAS.items() if n.lower() in cities}}
    ids, shown = [], []
    for w in sorted(names, key=len, reverse=True):
        if take(word(w)):
            c = cities[names[w]]
            if c["id"] not in ids:
                ids.append(c["id"])
                shown.append(c["name"])
    if ids:
        f["cities"] = ids
        chips.append(["cities", ("City: " if len(ids) == 1 else "Cities: ") + ", ".join(shown)])

    roles = {r["name"]: r["id"] for r in m["roles"]}
    phrases = {squash(n).strip(): [n] for n in roles}
    for a, targets in ROLE_ALIAS.items():
        have = [n for n in targets if n in roles]
        if have:
            phrases.setdefault(a, have)
    skills = {squash(s["name"]).strip(): s for s in m["skills"]}
    for a, n in {"js": "javascript", "node": "node.js", "reactjs": "react", "ml": "machine learning", "gcp": "google cloud", "k8s": "kubernetes", "dotnet": ".net"}.items():
        if n in skills:
            skills.setdefault(a, skills[n])

    def take_role(candidates):
        for w in sorted(candidates, key=len, reverse=True):
            if "roles" not in f and take(word(w)):
                f["roles"] = [roles[n] for n in phrases[w]]
                chips.append(["roles", "Job: " + (phrases[w][0] if len(phrases[w]) == 1 else w)])
    take_role([p for p in phrases if " " in p])          # full names such as "data engineer" win over the skill inside them
    for w, code in LEVELS.items():
        if "level" not in f and take(word(w)):
            f["level"] = code
            chips.append(["level", f"Level: {code}"])
    got = []
    for w in sorted(skills, key=len, reverse=True):
        if w == "go" and not re.search(r"\bgo (lang|developer|engineer|programmer|job)", t):
            continue
        if w in phrases and w not in ("sales",) and " " not in w and w in ROLE_ALIAS:
            continue
        if take(word(w)) and skills[w]["id"] not in [g["id"] for g in got]:
            got.append(skills[w])
    take_role([p for p in phrases if " " not in p])
    if got:
        f["skills"] = [g["id"] for g in got[:5]]
        chips.append(["skills", ("Skill: " if len(got) == 1 else "Skills: ") + ", ".join(g["name"] for g in got[:5])])
    unknown = [w for w in t.split() if w not in FILLER and not re.fullmatch(r"[\W\d]+", w)]
    return f, chips, unknown


def _where(f):
    sql, args = "", []
    if "cities" in f:
        sql += f" AND j.city_id IN ({marks(f['cities'])})"
        args += f["cities"]
    if "roles" in f:
        sql += f" AND j.job_role_id IN ({marks(f['roles'])})"
        args += f["roles"]
    for s in f.get("skills", []):
        sql += " AND EXISTS (SELECT 1 FROM job_skill k WHERE k.job_requirement_id=j.id AND k.skill_id=%s)"
        args.append(s)
    if "work" in f:
        sql += " AND j.work_type_id=(SELECT id FROM work_type WHERE code=%s)"
        args.append(f["work"])
    if "emp" in f:
        sql += " AND j.employment_type_id=(SELECT id FROM employment_type WHERE code=%s)"
        args.append(f["emp"])
    if "level" in f:
        sql += " AND j.job_title LIKE %s"
        args.append(f["level"] + " %")
    if f.get("fresher"):
        sql += " AND j.min_experience_months < 12"
    if "exp" in f:
        sql += " AND j.min_experience_months <= %s AND (j.max_experience_months IS NULL OR j.max_experience_months >= %s)"
        args += [f["exp"] * 12, f["exp"] * 12]
    if "min" in f:
        sql += " AND j.currency_code='INR' AND j.max_salary >= %s"
        args.append(f["min"])
    if "max" in f:
        sql += " AND j.currency_code='INR' AND j.min_salary <= %s"
        args.append(f["max"])
    return sql, args


def middle(values, share):
    if not values:
        return None
    pos = (len(values) - 1) * share
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


RANKED = 300                                    # "best match first" compares the newest jobs up to this number


def jobs(db, query, offset=0, size=8, extra=None, extra_args=(), pick=None, sort="newest", rank=None):
    """`extra` is a fixed condition from our own code, such as a job category. `pick` holds the filters that were chosen, which win over the words.
    `rank` gives the match scores of some jobs for the candidate who asks."""
    f, chips, unknown = understand(db, query) if query else ({}, [], [])
    base = OPEN_JOBS + (f" AND ({extra})" if extra else "")
    f = {**f, **(pick or {})}
    chips = [c for c in chips if c[0] not in {"pay" if k == "min" else k for k in pick or ()}]        # a filter says it already
    where, args = _where(f)
    args = [*extra_args, *args]
    found = db.rows("SELECT j.id, j.organisation_id org, j.min_salary lo, j.max_salary hi, j.currency_code cur, j.closing_date c, j.published_at p "
                    + base + where, args)
    today = dt.date.today().isoformat()
    found.sort(key=lambda r: r["p"] or "", reverse=True)
    if sort == "pay":
        found.sort(key=lambda r: (r["cur"] == "INR", r["hi"] or 0), reverse=True)
    fit = {}
    if sort == "match" and rank:
        fit = rank([r["id"] for r in found[:RANKED]])
        found.sort(key=lambda r: fit[r["id"]]["score"] if r["id"] in fit else -1, reverse=True)
    found.sort(key=lambda r: bool(r["c"] and r["c"] < today))        # jobs that still take applications first
    pay = sorted((r["lo"] + r["hi"]) / 24 for r in found if r["cur"] == "INR" and r["lo"] is not None and r["hi"] is not None)
    out = {"understood": [c[1] for c in chips], "unknown": unknown, "total": len(found), "companies": len({r["org"] for r in found}),
           "pay": {"typical": middle(pay, .5), "low": middle(pay, .25), "high": middle(pay, .75), "n": len(pay)}, "jobs": [], "hints": []}
    page = [r["id"] for r in found[offset:offset + size]]
    if page:
        rows = {r["id"]: r for r in db.rows(
            "SELECT j.id, j.job_title title, o.organisation_name org, o.id org_id, o.verification_status ver, c.name city, w.code work, e.display_name emp, "
            "j.min_experience_months exp, j.published_at posted, j.closing_date closes, j.positions_count openings, j.min_salary lo, j.max_salary hi, j.currency_code cur, "
            "(SELECT COUNT(*) FROM job_application a WHERE a.job_requirement_id=j.id) applied FROM job_requirement j JOIN organisation o ON o.id=j.organisation_id "
            "LEFT JOIN city c ON c.id=j.city_id LEFT JOIN work_type w ON w.id=j.work_type_id LEFT JOIN employment_type e ON e.id=j.employment_type_id "
            f"WHERE j.id IN ({marks(page)})", page)}
        sk = {}
        for r in db.rows(f"SELECT k.job_requirement_id j, s.id, s.skill_name n FROM job_skill k JOIN skill s ON s.id=k.skill_id WHERE k.job_requirement_id IN ({marks(page)}) ORDER BY n", page):
            sk.setdefault(r["j"], []).append([r["n"], r["id"] in f.get("skills", [])])
        if rank and not all(i in fit for i in page):
            fit = {**fit, **rank(page)}
        for i in page:
            r = rows[i]
            if i in fit:
                r["match"] = fit[i]["score"]
            r["skills"], r["work"], r["closed"] = sk.get(i, []), WORK_LABEL.get(r["work"], r["work"]), bool(r["closes"] and r["closes"] < today)
            out["jobs"].append(r)
    if not found and len(chips) > 1:                  # say which word to drop, and what that would give
        for key, label in dict((c[0], c[1]) for c in chips).items():
            less = {k: v for k, v in f.items() if (k != key or k in (pick or {})) and not (key == "pay" and k in ("min", "max"))}
            w2, a2 = _where(less)
            n = db.value("SELECT COUNT(*) " + base + w2, [*extra_args, *a2])
            if n:
                out["hints"].append([label, n])
        out["hints"].sort(key=lambda h: -h[1])
    return out


# ---------------------------------------------------------------- Recruiter Check
def phone_digits(text):
    d = re.sub(r"\D", "", text or "")
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    return d if len(d) == 10 else None


def recruiter_check(db, phone):
    d = phone_digits(phone)
    if not d:
        return {"level": "input", "title": "That is not a 10-digit mobile number", "reasons": ["Type 10 digits. +91 or 0 in front is fine."]}
    u = db.row("SELECT id, display_name name, account_status st FROM user_account WHERE phone_e164=%s AND deleted_at IS NULL", ("+91" + d,))
    if not u:
        return {"level": "careful", "title": "This number is not on Talentra", "reasons": [
            "No Talentra account uses it.", "It may still be a real person, but Talentra cannot confirm that they are a recruiter.",
            "Do not pay money or send documents before you have checked the company yourself."]}
    m = db.row("SELECT m.is_active, m.valid_to, o.id oid, o.organisation_name org, o.verification_status ver, o.account_status acc FROM recruiter_mapping m "
               "JOIN organisation o ON o.id=m.organisation_id WHERE m.recruiter_user_id=%s ORDER BY m.is_active DESC, m.valid_from DESC LIMIT 1", (u["id"],))
    if m:
        bad = []
        if u["st"] != "active":
            bad.append(f"The recruiter's own account is {u['st']}.")
        if not m["is_active"]:
            bad.append("They no longer recruit for this company.")
        if m["ver"] != "verified":
            bad.append(f"The company is not verified. Its check is {m['ver']}.")
        if m["acc"] != "active":
            bad.append(f"The company's account is {m['acc']}.")
        who = {"name": u["name"], "org": m["org"], "org_id": m["oid"]}
        if bad:
            return {"level": "careful", "title": f"Be careful: {u['name']} recruits for {m['org']}, but not everything checks out", "reasons": bad, **who}
        return {"level": "good", "title": f"Real recruiter: {u['name']} from {m['org']}", "reasons": [
            "The number belongs to an active recruiter account.", "The company is verified and active.",
            "Caller numbers can be faked. If something feels wrong, call the company back yourself."], **who}
    role = db.value("SELECT ar.role_code FROM user_role ur JOIN access_role ar ON ar.id=ur.access_role_id WHERE ur.user_account_id=%s ORDER BY ar.role_code='consultant' DESC LIMIT 1", (u["id"],))
    if role == "consultant":
        return {"level": "careful", "title": f"This is a consultant: {u['name']}", "reasons": [
            "Consultants find people for several companies. They do not work for the company itself.", "Ask which company the job is at, and check that company."]}
    return {"level": "bad", "title": "This is not a recruiter", "reasons": [
        "The number belongs to a Talentra account that cannot recruit for any company.", "For privacy, the name is not shown."]}


def example_phone(db, kind):
    live = "is_active AND EXISTS (SELECT 1 FROM organisation o JOIN user_account u ON u.id=recruiter_mapping.recruiter_user_id WHERE o.id=recruiter_mapping.organisation_id "
    uid = None
    if kind == "recruiter":
        uid = db.random_id("recruiter_mapping", live + "AND o.verification_status='verified' AND o.account_status='active' AND u.account_status='active')", column="recruiter_user_id")
    elif kind == "unverified":
        uid = db.random_id("recruiter_mapping", live + "AND o.verification_status<>'verified')", column="recruiter_user_id")
    elif kind == "consultant":
        uid = db.random_id("user_role", "access_role_id=(SELECT id FROM access_role WHERE role_code='consultant')", column="user_account_id")
    elif kind == "candidate":
        uid = db.random_id("candidate_profile", "deleted_at IS NULL", column="user_account_id")
    elif kind == "unknown":
        for _ in range(5):                      # a made-up number in the block the sample data uses
            d = f"7099{random.randint(0, 999999):06d}"
            if not db.value("SELECT 1 FROM user_account WHERE phone_e164=%s LIMIT 1", ("+91" + d,)):
                return {"phone": d}
    p = db.value("SELECT phone_e164 FROM user_account WHERE id=%s", (uid,)) if uid else None
    return {"phone": phone_digits(p) if p else None}


# ---------------------------------------------------------------- Salary Guide
EXPERIENCE = [("Freshers", 0, 12), ("1 to 2 years", 12, 36), ("3 to 4 years", 36, 60), ("5 years or more", 60, 10_000)]


def salary(db, role_id, city_id=None):
    m = db.masters()
    role = next((r for r in m["roles"] if r["id"] == role_id), None)
    city = next((c for c in m["cities"] if c["id"] == city_id), None) if city_id else None
    if not role or (city_id and not city):
        return {"error": "Pick a job and a city from the lists."}
    cur = {"US": "USD", "GB": "GBP"}.get(city["cc"], "INR") if city else "INR"
    rows = db.rows("SELECT j.city_id city, j.min_experience_months x, j.min_salary lo, j.max_salary hi " + OPEN_JOBS +
                   " AND j.job_role_id=%s AND j.currency_code=%s AND j.min_salary IS NOT NULL AND j.max_salary IS NOT NULL", (role_id, cur))
    mid = lambda rs: sorted((r["lo"] + r["hi"]) / 24 for r in rs)
    here = [r for r in rows if not city or r["city"] == city_id]
    v = mid(here)
    name = {c["id"]: c["name"] for c in m["cities"]}
    by_city = {}
    for r in rows:
        by_city.setdefault(r["city"], []).append(r)
    need = 5 if len(rows) >= 200 else 1             # a city needs a few jobs before its pay means something
    towns = sorted(((name.get(c, "Unknown"), middle(mid(rs), .5), len(rs)) for c, rs in by_city.items() if len(rs) >= need), key=lambda x: -x[1])
    levels = [[label, middle(mid(rs), .5), len(rs)] for label, a, b in EXPERIENCE if (rs := [r for r in here if a <= (r["x"] or 0) < b])]
    return {"role": role["name"], "city": city["name"] if city else "India", "cur": cur, "n": len(v), "typical": middle(v, .5), "low": middle(v, .25),
            "high": middle(v, .75), "top": max((r["hi"] / 12 for r in here), default=None), "levels": levels, "cities": [list(t) for t in towns[:6]], "city_min": need}


# ---------------------------------------------------------------- Scam Shield
SIGNS = [  # (points, title, pattern, may be cancelled by "no", "never", "without" just before it)
    (45, "Asks for money", r"registration fee|processing fee|security deposit|refundable (?:deposit|amount|fee)|training fee|joining fee|application fee|uniform (?:fee|charges)|laptop (?:fee|charges)|"
                           r"pay (?:rs\.?|inr|₹)\s*[\d,]+(?![\d,]|\s*(?:k|lakhs?|lpa|per (?:month|year|annum)|a (?:month|year)|monthly|yearly)\b|\s*(?:to|-|–)\s*(?:rs|inr|₹|\d))|(?:deposit|transfer|send) (?:rs\.?|inr|₹|money)|fee of (?:rs\.?|inr|₹)|pay (?:a |the )?(?:small )?(?:fee|amount|deposit)|google ?pay|phonepe|paytm|\bupi\b", True),
    (35, "Asks for private details", r"\botp\b|\bcvv\b|atm (?:card|pin)|card (?:number|details)|bank (?:account )?(?:details|password)|net ?banking|(?:send|share).{0,25}(?:aadhaar|aadhar|pan card|passport)", True),
    (20, "Promises a job without a real interview", r"no interview|without (?:any )?interview|direct (?:joining|selection)|guaranteed (?:job|placement|income|selection)|100 ?% (?:job|placement|guarantee)|you (?:are|have been) selected", False),
    (15, "Pushes you to hurry", r"urgent(?:ly)?|act (?:now|fast)|limited (?:seats|slots)|last (?:day|chance)|only today|today only|within \d+ (?:hours?|minutes?)|immediately|hurry", True),
    (20, "Easy money for little work", r"earn (?:rs\.?|inr|₹)?\s*[\d,]+k?.{0,15}(?:daily|per day|a day|per hour|weekly|per week)|(?:like|rate|review)s? (?:youtube |instagram )?(?:videos|hotels|products)|data entry from home|no (?:skills?|experience) (?:needed|required)|part[- ]time income|double your", False),
    (12, "Wants to move to a private chat", r"(?:whats ?app|telegram).{0,20}(?:only|me|now|on|at|group|channel)|(?:contact|message|text|join).{0,20}(?:whats ?app|telegram)|t\.me/|wa\.me/", True),
    (12, "Uses a shortened link", r"\b(?:bit\.ly|tinyurl\.com|cutt\.ly|rb\.gy|t\.co|is\.gd|goo\.gl|shorturl\.at)/[\w-]+", False),
    (12, "Uses a free email address for a company", r"[\w.+-]+@(?:gmail|yahoo|outlook|hotmail|rediffmail|proton(?:mail)?)\.\w+", False),
]
NOT_BEFORE = re.compile(r"\b(?:no|not|never|don't|do not|does not|doesn't|without|won't|will not|free of)\b[^.!?\n]{0,40}$", re.I)
COMPANY = re.compile(r"\b([A-Z][\w&'-]*(?:\s+[A-Z][\w&'-]*){0,4}\s+(?:Pvt\.?\s+Ltd|Private\s+Limited|Ltd|Limited|LLP|Inc)\b\.?(?:\s*\(\d+\))?)")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?|0)?([6-9]\d{4}[\s-]?\d{5})(?!\d)")
PAY = re.compile(r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lpa|crore)?(?:\s*(?:to|-|–)\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lpa|crore)?)?\s*(per day|a day|daily|per hour|an hour|per week|a week|weekly|per month|a month|monthly|per annum|a year|per year|yearly)?", re.I)


def scam(db, text):
    text = text.strip()
    if len(text) < 20:
        return {"level": "input", "score": None, "title": "Paste the whole message", "reasons": [], "checks": []}
    reasons, checks, score = [], [], 0
    for points, title, pattern, can_negate in SIGNS:
        for h in re.finditer(pattern, text, re.I):
            if can_negate and NOT_BEFORE.search(text[max(0, h.start() - 60):h.start()]):
                continue
            score += points
            reasons.append({"points": points, "title": title, "detail": f"It says “{' '.join(h.group(0).split())}”."})
            break
    good = 0
    for d in list(dict.fromkeys(phone_digits(p) for p in PHONE.findall(text)))[:3]:
        if not d:
            continue
        r = recruiter_check(db, d)
        checks.append({"level": r["level"], "title": f"Phone {d}", "detail": r["title"]})
        if r["level"] == "good":
            good += 1
        else:
            pts = 25 if r["level"] == "bad" else 15
            score += pts
            reasons.append({"points": pts, "title": "The phone number does not check out", "detail": f"{d}: {r['title']}."})
    for name in list(dict.fromkeys(" ".join(c.split()) for c in COMPANY.findall(text)))[:3]:
        # drop leading words such as "At" or "Join" until a company matches
        parts, org = name.rstrip(".").split(" "), None
        for i in range(len(parts) - 1):
            guess = " ".join(parts[i:]).replace("%", "").replace("_", "")
            org = db.row("SELECT id, organisation_name name, verification_status ver, account_status acc FROM organisation WHERE deleted_at IS NULL AND "
                         "(organisation_name=%s OR organisation_name LIKE %s) ORDER BY verification_status='verified' DESC LIMIT 1", (guess, guess + " (%"))
            if org:
                break
        if org and org["ver"] == "verified" and org["acc"] == "active":
            good += 1
            checks.append({"level": "good", "title": org["name"], "detail": "Verified company on Talentra. Anyone can use its name, so check the sender too."})
        elif org:
            score += 15
            checks.append({"level": "careful", "title": org["name"], "detail": "On Talentra, but not verified or not active."})
            reasons.append({"points": 15, "title": "The company is not verified", "detail": f"{org['name']} is on Talentra, but its check is not complete."})
        else:
            score += 15
            checks.append({"level": "careful", "title": name, "detail": "Not found on Talentra."})
            reasons.append({"points": 15, "title": "The company is not on Talentra", "detail": f"No company called {name} was found."})
    role = _role_in(db, text)
    h = PAY.search(re.sub(r"(?:fee|deposit|charges?|pay)\s+(?:of\s+)?(?:rs\.?|inr|₹)\s*[\d,]+", " ", text, flags=re.I))
    if role and h:
        guide = salary(db, role["id"])
        value = _month_pay(h)
        if value and guide.get("n", 0) >= 5:
            line = f"The message offers about ₹{_in(value)} a month. {role['name']} jobs on Talentra mostly pay ₹{_in(guide['low'])} to ₹{_in(guide['high'])}."
            if value > guide["top"] * 1.25:
                score += 25
                checks.append({"level": "bad", "title": "Pay", "detail": line})
                reasons.append({"points": 25, "title": "The pay is too good to be true", "detail": f"{line} The best one pays ₹{_in(guide['top'])}."})
            else:
                checks.append({"level": "good", "title": "Pay", "detail": line})
    score = min(100, score)
    if score >= 50:
        level, title = "bad", "High risk. This looks like a scam."
    elif score >= 15:
        level, title = "careful", "Be careful. Some things do not check out."
    elif good:
        level, title = "good", "Low risk. No warning signs found."
    else:
        level, title = "careful", "Not enough to go on. No warning signs, but nothing could be confirmed either."
    return {"level": level, "score": score, "title": title, "reasons": sorted(reasons, key=lambda r: -r["points"]), "checks": checks}


def _in(v):
    """12,34,567 grouping."""
    s = str(int(round(v)))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    return re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," + tail


def _month_pay(h):
    unit, period = (h[4] or h[2] or "").lower(), (h[5] or "").lower()
    v = float((h[3] or h[1]).replace(",", "") or 0)
    v *= {"k": 1e3, "lpa": 1e5, "crore": 1e7}.get(unit, 1e5 if unit.startswith("lakh") else 1)
    if "day" in period or period == "daily":
        return v * 26
    if "hour" in period:
        return v * 8 * 26
    if "week" in period:
        return v * 52 / 12
    if any(w in period for w in ("annum", "year")) or unit in ("lpa", "crore") or (not period and v >= 200_000):
        return v / 12
    return v


def _role_in(db, text):
    t = squash(text)
    hits = [r for r in db.masters()["roles"] if squash(r["name"]) in t]
    if hits:
        return max(hits, key=lambda r: len(r["name"]))
    by = {r["name"]: r for r in db.masters()["roles"]}
    for a, targets in sorted(ROLE_ALIAS.items(), key=lambda x: -len(x[0])):
        if len(targets) == 1 and f" {a} " in t and targets[0] in by:
            return by[targets[0]]
    return None


def sample_message(db, kind):
    real = kind == "real"
    for _ in range(6):
        jid = db.random_id("job_requirement", "job_status='open' AND publish_state='published' AND deleted_at IS NULL AND currency_code='INR' AND min_salary IS NOT NULL "
                           "AND EXISTS (SELECT 1 FROM organisation o WHERE o.id=job_requirement.organisation_id AND o.verification_status='verified' AND o.account_status='active')")
        if not jid:
            return {"text": None}
        j = db.row("SELECT j.job_title title, j.min_salary lo, j.max_salary hi, c.name city, o.organisation_name org, u.display_name who, u.phone_e164 phone FROM job_requirement j "
                   "JOIN organisation o ON o.id=j.organisation_id JOIN user_account u ON u.id=j.created_by_user_id LEFT JOIN city c ON c.id=j.city_id WHERE j.id=%s", (jid,))
        if not real:
            break
        if recruiter_check(db, j["phone"])["level"] == "good":
            break
    else:
        return {"text": None}
    city = f" in {j['city']}" if j["city"] else ""
    if real:
        return {"text": f"Hello, this is {j['who']} from {j['org']}. We are hiring for the job of {j['title']}{city}. The pay is ₹{_in(j['lo'] / 12)} to ₹{_in(j['hi'] / 12)} a month. "
                        f"There are two interview rounds. We never ask for any fee. To apply, call me on {phone_digits(j['phone'])}."}
    phone, fee = example_phone(db, "unknown")["phone"], random.choice([999, 1499, 1999, 2500])
    return {"text": random.choice([
        f"URGENT hiring! {j['title']}{city}. You have been selected without interview. Salary ₹{_in(j['hi'] / 12 * 4)} per month. Pay ₹{fee} registration fee today only to confirm your seat. WhatsApp me on {phone}.",
        f"Congratulations! Your profile is chosen for {j['title']}{city}. Pay ₹{_in(j['hi'] / 12 * 5)} a month, guaranteed job. Send your Aadhaar and bank details with a refundable deposit of ₹{fee} within 2 hours. Contact hr.jobs@gmail.example or {phone}.",
        f"Limited seats! {j['title']} work from home, no experience needed. Earn ₹{_in(random.choice([5000, 8000, 12000]))} per day. Join on Telegram now: bit.ly/job-offer. Processing fee ₹{fee} by UPI. Call {phone}."])}
