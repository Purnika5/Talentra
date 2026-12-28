#!/usr/bin/env python3
"""Writes docs/02_data_dictionary.md from the live database, so that the document always matches the schema.

    python make_dictionary.py --database talentra_smoke
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import mysql.connector

OUT = Path(__file__).resolve().parent.parent / "docs" / "02_data_dictionary.md"

# The eleven modules of docket section 7, plus the optional one: name, owner, tables with their purpose and delete rule.
S, H, A = "soft delete (deleted_at)", "hard delete", "append-only"
K = "kept; closed by status"
MODULES = [
    ("Master data", "Team", [("country", "Countries with phone code", "switched off, never deleted"), ("state", "States of a country", "switched off, never deleted"), ("city", "Cities with coordinates", "switched off, never deleted"), ("language", "Interface and content languages", "switched off, never deleted"),
        ("skill", "Skills", "switched off, never deleted"), ("qualification", "Education levels", "switched off, never deleted"), ("industry", "Industries", "switched off, never deleted"), ("job_role", "Job roles", "switched off, never deleted"), ("employment_type", "Full time, contract, apprentice...", "switched off, never deleted"),
        ("work_type", "On-site, hybrid, remote", "switched off, never deleted"), ("ui_translation", "One row per interface text and language", "switched off, never deleted"), ("reference_code", "One row per allowed value of every enumeration", "switched off, never deleted"), ("reference_code_translation", "Display name of a code per language", H)]),
    ("Profile", "Team", [("candidate_profile", "One profile per candidate", S), ("candidate_contact", "Contact values, encrypted or as a token", H), ("candidate_education", "Education", H), ("candidate_experience", "Work experience", H), ("candidate_skill", "Skills with level", H), ("candidate_language", "Languages with level", H),
        ("candidate_project", "Candidate and gig projects with role, time and outcome", H), ("candidate_accomplishment", "Publications, patents, awards, volunteering, test scores", H), ("candidate_experience_skill", "In which position a skill was used", H), ("candidate_certification", "Licences and certificates", H), ("candidate_career_preference", "Notice period, salary, relocation", H), ("candidate_preferred_city", "Cities where the person wants to work", H), ("resume_template", "Resume layouts", "switched off, never deleted"),
        ("resume_version", "Every saved resume", "anonymised"), ("assessment", "Tests that can be taken", "switched off, never deleted"), ("candidate_assessment", "Scores", "added only (no right to change or delete)"), ("course_enrolment", "Courses", H), ("profile_view_history", "Who viewed a profile, and when", A), ("candidate_activity_log", "Logins, changes, downloads", A)]),
    ("Jobs and Applications", "Team", [("job_requirement", "A job with its status and publish state", S), ("job_skill", "Skills that a job needs", H), ("job_position", "Openings of a job per place", K), ("questionnaire", "Screening questionnaire of a job", K), ("questionnaire_question", "Its questions", K), ("application_answer", "Answers of an applicant", K),
        ("job_application", "One candidate applies for one job", K), ("application_status_history", "Every step of an application", A), ("interview", "Interviews", K), ("job_offer", "Offer, answer and joining date", K), ("employer_shortlist", "Shortlist and bookmarks of a company", K), ("employer_shortlist_history", "Every change of a shortlist entry", A), ("candidate_job_activity", "Searches, views, saved jobs", "added only (no right to change or delete)")]),
    ("Administration", "Member A", [("user_account", "One login per person", S), ("credential", "Password hash", "anonymised"), ("access_role", "The nine actors, and the gig worker rights", K), ("permission", "Single rights", K), ("user_role", "Roles of a person", H), ("role_permission", "Rights of a role", H), ("consent_record", "Consents with version and time", K),
        ("audit_event", "Sensitive actions", A), ("system_error_log", "Technical errors", H), ("block_list", "Who blocks which person or company", H), ("identity_verification", "Outcome and token of an identity check", K), ("retention_rule", "Delete and retention rule of each entity", K)]),
    ("Organisation and account", "Member B", [("organisation", "Employers, clients, consultancies, colleges, with a parent", S), ("organisation_detail", "Size, year, description", K), ("organisation_identifier", "Tax and registration numbers as tokens", K), ("organisation_location", "Offices", H), ("organisation_user", "Members and account admins, with dates", K), ("recruiter_mapping", "Which recruiter works for which company, with dates", K)]),
    ("Gig marketplace", "Member C", [("gig_worker_profile", "Separate profile of a gig worker", K), ("gig_service", "Services with a rate", H), ("gig_availability", "Free times", H), ("gig_request", "A gig with time window and price", K), ("gig_application", "A worker applies", K), ("gig_assignment", "Accepted work and its handoff reference", K),
        ("gig_earning_reconciliation", "Earnings reported by the fulfilment system", K), ("gig_worker_list", "Favourites and blacklist", H), ("gig_rating", "Rating of finished work", K)]),
    ("Licences, seats, devices and sessions", "Member A", [("subscription_licence", "Licence with its limits", K), ("licence_seat", "Who has a seat", K), ("registered_device", "Devices of a person", K), ("user_session", "Open and closed sessions", H + " after 12 months"), ("login_attempt", "Every login attempt", A)]),
    ("Sourcing and consultant requests", "Member B", [("sourcing_request", "A consultant asks to source for a job", K), ("sourcing_shortlist", "People a consultant proposes", K), ("outreach_batch", "One bulk message", K), ("outreach_recipient", "Its recipients", K)]),
    ("Subscriptions, wallet, payments and download history", "Member C", [("subscription_plan", "Plans", "switched off, never deleted"), ("plan_entitlement", "What a plan includes", K), ("subscription_period", "Paid periods and renewals", K), ("payment_order", "Payments", "never deleted"), ("invoice", "Invoices", "never deleted"), ("payment_refund", "Refunds", "never deleted"), ("wallet", "One wallet per person", K),
        ("wallet_ledger", "Every movement of money", A), ("credit_consumption", "What credits were used for", A), ("profile_download_history", "Who downloaded which profile, and the ledger entry", A)]),
    ("Notifications, preferences and community", "Team", [("user_preference", "Channels, language, privacy", K), ("job_alert_preference", "Job alerts", "switched off"), ("notification", "A message", H + " after 12 months"), ("notification_delivery", "Its delivery to each person and channel", H + " after 12 months"), ("community_post", "Posts", "hidden by status"), ("community_reaction", "Reactions", H),
        ("support_ticket", "Support tickets", K), ("faq", "Questions and answers", "switched off"), ("referral_event", "Referrals", K), ("external_event", "Events received from other systems", K), ("external_reference", "Ids of our rows in other systems", K), ("company_data_reference", "Company ratings and salary data with source", K), ("social_share_event", "Shares to social networks", "added only")]),
    ("Analytics layer and reporting marts", "Team", [("dim_date", "Calendar", "rebuilt"), ("dim_job", "Jobs, SCD type 2", "versioned"), ("dim_organisation", "Companies, SCD type 2", "versioned"), ("dim_candidate", "Candidates without a name, SCD type 2", "versioned"), ("fact_application", "One row per application", "rebuilt"), ("fact_gig", "One row per gig assignment", "rebuilt"),
        ("agg_application_month", "Applications by month and status", "rebuilt"), ("agg_organisation_month", "Applications by company and month", "rebuilt"), ("agg_gig_month", "Gigs by month", "rebuilt"), ("agg_kpi_day", "KPI values by day", "rebuilt")]),
    ("Tier 3 (optional)", "Team", [("agg_job_trend_month", "Trending jobs: top 10 roles of a month", "rebuilt"), ("feature_flag", "Switches for new functions", K)]),
]

# Why a column may be NULL. 'table.column' wins over 'column'.
WHY = {
    "candidate_accomplishment.issuer_name": "Not stated, for example volunteering.", "candidate_accomplishment.achieved_on": "Not stated.",
    "about_text": "Not written yet.", "accepted_at": "The offer is not accepted (yet).", "actor_user_id": "The system did it, or the person was not logged in.", "actual_amount": "Not reported by the fulfilment system yet.", "address_line": "Unknown; the city is enough for a location.", "assigned_to_user_id": "Nobody has taken the ticket yet.",
    "attempted_email": "Known account: the person is in user_account_id.", "available_from": "Not stated; follows from the notice period.", "blocked_organisation_id": "Not applicable: a person is blocked. A check demands exactly one of the two.", "blocked_user_id": "Not applicable: a company is blocked. A check demands exactly one of the two.",
    "cancelled_at": "Not cancelled.", "category": "A general question.", "changed_by_user_id": "The system changed it.", "city_id": "Not stated, for example a remote job or an alert for all cities.", "city_name": "The candidate stated no city.", "closing_date": "Drafts, and jobs that stay open until filled.", "company_size_code": "Not stated.", "completed_at": "Not finished yet.",
    "completed_date_key": "The gig is not finished yet.", "completed_on": "Not finished, or dropped.", "component": "The error did not name a component.", "consultant_user_id": "The company asks all consultants; nobody has taken it.", "content_language_id": "The language is not known (rule group 7).", "coordinate_source": "The city has no coordinates. A check links the three columns.",
    "correlation_id": "The error belongs to no request.", "credential_reference": "The issuer gave no number.", "currency_code": "There is no amount. A check demands a currency as soon as there is one.", "current_city_id": "Not stated.", "current_salary": "Not disclosed. Never stored as 0.", "date_of_birth": "Optional personal data; not asked at registration.",
    "default_rate": "Rates are on the single services.", "deleted_at": "Not deleted.", "delivered_at": "Not delivered (yet).", "description": "Optional text.", "details": "The action needs no more facts.", "device_name": "The browser did not say what it is.", "effective_to": "This is the current version.", "employer_shortlist_id": "The company has not put the person on its own shortlist yet.",
    "employment_type_id": "Unknown in old or imported rows.", "employment_type_name": "Unknown in the source row.", "end_date": "Still going on.", "ended_at": "Still open, or revoked instead.", "entity_id": "The action is about no single row, for example a refused page.", "error_code": "The error has no code.", "error_message": "There was no error.", "estimated_amount": "Not reported by the fulfilment system.",
    "expected_salary": "Not disclosed. Never stored as 0.", "experience_band": "Unknown in the source row.", "expires_at": "The offer has no last day.", "expires_on": "The certificate does not expire.", "external_handoff_reference": "Not handed over yet.", "external_status": "Not handed over yet.", "failure_reason": "The login worked.", "feedback": "Not written yet.",
    "field_of_study": "Not applicable, for example at school.", "founded_year": "Not stated.", "gateway_refund_reference": "The gateway has not answered yet.", "grade_scale": "No grade was given.", "grade_value": "No grade was given.", "headline": "Not written yet.", "industry_id": "Not stated.", "industry_name": "Unknown in the source row.", "ip_address": "The system did it.",
    "issued_at": "The offer is a draft.", "issued_on": "Not stated.", "job_requirement_id": "Not applicable: a search is about no single job.", "job_role_id": "Not stated, or an alert for all roles.", "job_role_name": "Unknown in the source row.", "joined_at": "The person has not joined (yet).", "keep_months": "Kept as long as other rows refer to it.", "keyword": "The alert uses role and city only.",
    "kpi_value": "There is no data for this KPI: unknown is not zero.", "language_id": "Not stated: the default language (English) is used.", "last_login_at": "Never logged in.", "last_name": "People with a single name. No assumption about names (rule group 3).", "last_synced_at": "Not synchronised yet.", "latitude": "No coordinates for this city. Mapping is optional.", "level_code": "The qualification has no level.",
    "location_city_id": "Anywhere, or the city of the job.", "location_or_link": "Not applicable for a phone interview.", "longitude": "No coordinates for this city. Mapping is optional.", "max_experience_months": "No upper limit.", "max_salary": "Not disclosed, or no upper limit. Never stored as 0.", "maximum_score": "Not scored yet.", "message": "The worker wrote nothing.", "metadata": "The activity needs no more facts.",
    "min_salary": "Not disclosed. Never stored as 0.", "note": "Optional text.", "notice_period_days": "Not stated. 0 means: can start at once.", "offered_salary": "The offer is a draft.", "old_status": "The first entry has no status before it.", "options_json": "Not applicable: only choice questions have options.", "organisation_id": "The person acts alone, for example a consultant.",
    "original_entry_id": "Not applicable: only a reversal refers to another entry. A check demands it there.", "outcome": "Not stated.", "paid_at": "Not paid.", "parent_organisation_id": "The company has no parent.", "password_changed_at": "Never changed.", "payload": "The title says everything.", "payload_reference": "The payload was not kept.", "phone_code": "Unknown.",
    "phone_country_code": "There is no phone number. A check links the two.", "phone_e164": "The person logs in by email and gave no number.", "place_reference": "No reference from the mapping service.", "postal_code": "Unknown.", "preferred_language_id": "Not chosen: the default language (English) is used.", "privacy_settings": "Not changed: the strict defaults of the application are used.",
    "processed_at": "Not processed yet.", "proficiency_level": "Not stated.", "profile_summary": "Not written yet.", "projected_amount": "Not reported by the fulfilment system.", "proposed_amount": "The worker accepts the price of the request.", "provider_name": "Own test, or the provider is unknown.", "provider_reference": "Not sent yet, or an in-app message.", "published_at": "Never published.",
    "purpose": "Not stated.", "qualification_id": "Not in the list of qualifications.", "rating_value": "Not applicable: a salary row.", "reason": "The person need not give one.", "reference_id": "A manual entry refers to no row.", "reference_type": "A manual entry refers to no row.", "referred_user_id": "The invited person has not registered yet.", "released_at": "The seat is in use.", "remarks": "Optional text.",
    "renewed_from_id": "The first period of a licence.", "request_message": "Optional text.", "resolved_at": "Not answered yet.", "responded_at": "Not answered yet.", "response_reference": "The provider has not answered yet.", "result_reference": "The provider gave no reference.", "resume_template_id": "Uploaded or imported text without a layout.", "resume_version_id": "Imported application without a resume.",
    "review": "Only stars were given.", "revoked_at": "Not revoked.", "role_name": "Not stated.", "salary_max": "Not applicable: a rating row, or no upper limit.", "salary_min": "Not applicable: a rating row.", "scheduled_at": "Sent at once.", "score": "Not finished yet.", "source_code": "The way is unknown.", "source_ip": "The consent was imported.", "source_reference": "The source gave no reference.",
    "source_updated_at": "The other system does not say when it changed.", "start_date": "The person does not remember, or did not state it.", "started_at": "The work has not started.", "started_on": "Not started.", "state_code": "The state has no official code.", "subscription_period_id": "Not applicable: a wallet recharge.", "summary": "Not written yet.", "template_body": "The layout is built into the application.",
    "total_amount": "Not reported by the fulfilment system yet.", "user_account_id": "The email address belongs to no account.", "valid_to": "Still valid.", "verified_at": "Not verified (yet).", "wallet_ledger_id": "The download was free, for example an own applicant.", "website": "The company has none, or did not state it.", "withdrawn_at": "Not withdrawn.", "work_type_id": "Not stated.", "years_experience": "Not stated.",
    "created_by": "The system or the generator made the row, or it was a self-registration.", "updated_by": "The system or the generator changed it last.",
}

SENSITIVE = {"password_hash", "session_token_hash", "device_fingerprint_hash", "identifier_token", "verification_token", "contact_value_encrypted", "gateway_reference", "gateway_refund_reference", "idempotency_key", "response_reference", "current_salary", "expected_salary", "offered_salary"}
PERSONAL = {"email", "phone_e164", "phone_country_code", "display_name", "first_name", "last_name", "date_of_birth", "attempted_email", "ip_address", "source_ip", "resume_body", "resume_title", "summary", "headline", "profile_summary", "employer_name", "institution_name", "feedback", "credential_reference", "location_or_link", "answer_text", "metadata", "device_name", "request_message", "remarks",
            "post_text", "message", "review", "reason", "note", "privacy_settings", "field_of_study", "grade_value", "certification_name", "payload"}
PERSONAL_TABLES = {"candidate_accomplishment", "candidate_experience_skill", "candidate_profile", "candidate_education", "candidate_experience", "candidate_project", "candidate_certification", "candidate_career_preference", "candidate_preferred_city", "candidate_assessment", "course_enrolment", "support_ticket", "candidate_skill", "candidate_language"}
PUBLIC_TABLES = {"country", "state", "city", "language", "skill", "qualification", "industry", "job_role", "employment_type", "work_type", "ui_translation", "reference_code", "reference_code_translation", "faq", "subscription_plan", "plan_entitlement", "job_skill", "job_position", "gig_request", "organisation_detail", "questionnaire", "questionnaire_question", "resume_template", "assessment", "dim_date"}
PUBLIC = {("organisation", c) for c in ("organisation_name", "organisation_type", "website", "industry_id", "verification_status")} | {("job_requirement", c) for c in "job_title job_description job_role_id industry_id employment_type_id work_type_id city_id positions_count min_experience_months max_experience_months min_salary max_salary currency_code published_at closing_date content_language_id".split()}


def klass(t, c):
    if c in SENSITIVE:
        return "Sensitive"
    if t in PUBLIC_TABLES and c not in ("created_by", "updated_by", "created_at", "updated_at"):
        return "Public"
    if (t, c) in PUBLIC:
        return "Public"
    if c in ("id", "created_at", "created_by", "updated_at", "updated_by", "deleted_at"):
        return "Internal"
    if c in PERSONAL or t in PERSONAL_TABLES or c.endswith("user_id") or c in ("user_account_id", "candidate_profile_id"):
        return "Personal"
    return "Internal"


def domain(t, c, kind, fk, codes):
    if c in ("id", "date_key", "job_key", "organisation_key", "candidate_key") or fk or c.endswith("_by") and kind.startswith("bigint"):
        return "Identifier"
    if (t, c) in codes:
        return f"Enumeration: {codes[t, c]}"
    if kind == "tinyint(1)":
        return "Boolean flag"
    if c in ("email", "attempted_email"):
        return "Email address"
    if c == "phone_e164":
        return "Phone number (E.164)"
    if c in ("display_name", "first_name", "last_name") and t in ("user_account", "candidate_profile"):
        return "Person name"
    if c in ("latitude", "longitude"):
        return "Coordinates, 7 decimals (about 1 cm), WGS 84"
    if c in ("identifier_token",):
        return "Tax or registration identifier, as a token"
    if kind.startswith("decimal"):
        return "Percentage, 0 to 100" if c in ("completion_score", "rollout_percent") else "Money" if re.search(r"amount|salary|rate$|price", c) else "Number, fixed precision"
    if kind == "date":
        return "Date"
    if kind in ("datetime", "timestamp"):
        return "Timestamp, UTC"
    if kind == "json":
        return "Structured detail (JSON)"
    if kind in ("text", "longtext"):
        return "Free text, unbounded: content written by people"
    if c in ("translation_key",):
        return "UI label key"
    if re.search(r"(_code|_type|_status|_level|_scale)$", c):
        return "Code"
    if kind.startswith(("varchar", "char")):
        return f"Free text, at most {re.search(r'[0-9]+', kind)[0]} characters"
    if kind.startswith("varbinary"):
        return "Encrypted or binary value"
    return "Number"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--database", default="talentra_smoke")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--db-port", type=int, default=3306)
    ap.add_argument("--admin", default="root")
    a = ap.parse_args()
    pw = os.environ.get("TALENTRA_ADMIN_PASSWORD")
    if pw is None:
        pw = getpass.getpass(f"Password of the MySQL user {a.admin}: ")
    con = mysql.connector.connect(host=a.host, port=a.db_port, user=a.admin, password=pw, database=a.database)
    cur = con.cursor()

    def rows(sql):
        cur.execute(sql.replace("@db", f"'{a.database}'"))
        return [tuple(v.decode() if isinstance(v, (bytes, bytearray)) else v for v in r) for r in cur.fetchall()]
    cols = defaultdict(list)
    for t, c, k, n, d, x in rows("SELECT table_name,column_name,column_type,is_nullable,column_default,extra FROM information_schema.columns WHERE table_schema=@db ORDER BY table_name,ordinal_position"):
        cols[t].append((c, k, n == "YES", d, x))
    base = {r[0] for r in rows("SELECT table_name FROM information_schema.tables WHERE table_schema=@db AND table_type='BASE TABLE'")}
    fks = rows("SELECT k.table_name,k.column_name,k.referenced_table_name,k.referenced_column_name,r.update_rule,r.delete_rule FROM information_schema.key_column_usage k JOIN information_schema.referential_constraints r ON r.constraint_schema=k.table_schema AND r.constraint_name=k.constraint_name AND r.table_name=k.table_name WHERE k.table_schema=@db AND k.referenced_table_name IS NOT NULL ORDER BY 1,2")
    fk = {(t, c): (rt, rc) for t, c, rt, rc, _, _ in fks}
    idx = rows("SELECT table_name,index_name,MAX(non_unique),GROUP_CONCAT(column_name ORDER BY seq_in_index SEPARATOR ', ') FROM information_schema.statistics WHERE table_schema=@db GROUP BY 1,2 ORDER BY 1,3,2")
    chk = rows("SELECT t.table_name,c.constraint_name,c.check_clause FROM information_schema.check_constraints c JOIN information_schema.table_constraints t ON t.constraint_schema=c.constraint_schema AND t.constraint_name=c.constraint_name WHERE c.constraint_schema=@db ORDER BY 1,2")
    trg = rows("SELECT event_object_table,trigger_name FROM information_schema.triggers WHERE trigger_schema=@db ORDER BY 1,2")
    text = (Path(__file__).resolve().parent.parent / "talentra_docket_upgrade.sql").read_text("utf-8-sig")
    codes = {(t, c): d for t, c, d in re.findall(r"MESSAGE_TEXT='(\w+)\.(\w+) is not an active code of reference_code\.(\w+)'", text)}
    listed = [t for _, _, ts in MODULES for t, _, _ in ts]
    if set(listed) != base or len(listed) != len(set(listed)):
        sys.exit(f"Not in the module list: {sorted(base - set(listed))}. Not in the database: {sorted(set(listed) - base)}")
    missing = sorted({f"{t}.{c}" for t in base for c, _, n, _, _ in cols[t] if n and f"{t}.{c}" not in WHY and c not in WHY})
    if missing:
        sys.exit("No reason written for these nullable columns: " + ", ".join(missing))
    owner = {t: m for m, _, ts in MODULES for t, _, _ in ts}
    total = sum(len(cols[t]) for t in base)
    o = ["# Data dictionary", "", f"Written by `tools/make_dictionary.py` from the database itself: **{len(base)} tables, {total:,} columns, {len(fks)} foreign keys, {sum(r[2] == 0 and r[1] != 'PRIMARY' for r in idx)} unique constraints, {len(chk)} check constraints, {len(trg)} triggers**. Do not edit it by hand.", "",
         "It delivers the entity lists, relationship models, column lists, keys and constraints of backlogs B4 to B59.", "", "**How to read it**", "",
         "- Every surrogate key is a 64-bit unsigned integer. Every foreign key uses `ON UPDATE RESTRICT` and `ON DELETE RESTRICT` (MySQL shows the same rule as `NO ACTION`).", "- *Class* is the sensitive data class of rule group 6: Public, Internal, Personal or Sensitive.", "- *NULL means* is the written justification that rule group 5 asks for. An empty cell means NOT NULL.",
         "- Four columns are the same in every business table and are not repeated: `created_at` and `updated_at` (timestamp, UTC, NOT NULL), `created_by` and `updated_by` (user id, NULL when the system or the generator did it). Class: Internal.", "", "## Modules", ""]
    o += ["| Module | Owner | Tables |", "|---|---|---|"] + [f"| [{m}](#{re.sub(r'[^a-z0-9 -]', '', m.lower()).replace(' ', '-')}) | {w} | {len(ts)} |" for m, w, ts in MODULES] + [""]
    for m, w, ts in MODULES:
        names = [t for t, _, _ in ts]
        o += [f"## {m}", "", f"Owner: {w}", "", "### Entities", "", "| Entity | Purpose | How rows are removed |", "|---|---|---|"] + [f"| `{t}` | {p} | {d} |" for t, p, d in ts] + ["", "### Relationships", ""]
        inside = [r for r in fks if r[0] in names]
        if inside:
            o += ["```mermaid", "erDiagram"]
            for t, c, rt, rc, _, _ in inside:
                null = next(n for cc, _, n, _, _ in cols[t] if cc == c)
                uniq = any(i[0] == t and i[2] == 0 and i[3] == c for i in idx)
                o.append(f"  {rt} {'|o' if null else '||'}--{'o|' if uniq else 'o{'} {t} : {c}")
            o += ["```", ""]
            out = sorted({owner[r[2]] for r in inside} - {m})
            if out:
                o += [f"Links to other modules: {', '.join(out)}.", ""]
        else:
            o += ["These tables have no foreign keys.", ""]
        o += ["### Columns", ""]
        for t in names:
            o += [f"#### {t}", "", "| Column | Type | Domain | Class | Default | NULL means | Refers to |", "|---|---|---|---|---|---|---|"]
            for c, k, n, d, x in cols[t]:
                if c in ("created_at", "updated_at", "created_by", "updated_by"):
                    continue
                ref = fk.get((t, c))
                why = WHY.get(f"{t}.{c}", WHY.get(c, "")) if n else ""
                o.append(f"| `{c}` | {k} | {domain(t, c, k, ref, codes)} | {klass(t, c)} | {'auto' if 'auto_increment' in x else '' if d is None else d} | {why} | {f'`{ref[0]}.{ref[1]}`' if ref else ''} |")
            o.append("")
        o += ["### Keys and constraints", "", "| Table | Unique constraints and indexes | Check constraints | Rules in triggers |", "|---|---|---|---|"]
        esc = lambda s: s.replace("|", "\\|").replace("_utf8mb4\\'", "'").replace("\\'", "'").replace("`", "")
        for t in names:
            ix = "<br>".join(f"`{n}` ({c})" for tt, n, _, c in idx if tt == t and n != "PRIMARY")
            ck = "<br>".join(f"`{n}`: {esc(q)}" for tt, n, q in chk if tt == t)
            tg = "<br>".join(f"`{n}`" for tt, n in trg if tt == t)
            o.append(f"| `{t}` | {ix or '–'} | {ck or '–'} | {tg or '–'} |")
        o.append("")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(o) + "\n", "utf-8")
    print(f"Written: {OUT} ({len(o):,} lines)")


if __name__ == "__main__":
    main()
