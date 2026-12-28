# Rule compliance table (section 5)

State of a database after `UPGRADE_DATABASE.bat`. The numbers in the last column refer to the [deviations](01_design_decisions.md#deviations-from-section-5), each with its reason and risk.

| Rule group | Design complies | How it is done | Deviation with reason |
|---|---|---|---|
| 1: Naming conventions | Yes, with deviations | snake_case and singular names everywhere. Indexes are `idx_<table>_<column>`, unique constraints `uq_<table>_<column>`. | 1 (role names in foreign keys), 2 (two names too long), 3 (keys of the star schema) |
| 2: Keys and constraints | Yes, with one deviation | Every key is a 64-bit unsigned integer. Natural keys are unique constraints. 162 foreign keys with RESTRICT for update and delete. 51 check constraints. Limits are checked by triggers under a row lock. | 4 (references by table name and id) |
| 3: Standard domains | Yes, with deviations | Email in lowercase and unique, phone in E.164 with a country field, money as DECIMAL(14,2) with a currency, coordinates with 7 decimals and a source, all enforced by checks. 73 code columns are checked against `reference_code`, with names in English, Hindi and Telugu. | 5 (triggers instead of foreign keys for codes), 6 (codes from outside), 7 (time zone of the source), 10 (first and last name) |
| 4: Audit and lifecycle | Yes, with deviations | Four audit columns in all business tables, `retention_rule` for each entity, append-only triggers on nine tables, `sp_anonymise_user` and `sp_apply_retention` | 8 (star schema), 9 (retention event is off) |
| 5: Nullability and unknown values | Yes | Every nullable column has a written reason in the data dictionary; the script stops if one is missing. A salary that is not disclosed is NULL; 0 is refused. | None |
| 6: Sensitive data classification | Yes | Every column has a class in the data dictionary | None. Contact details are encrypted, see the [security note](06_security_design_note.md). |
| 7: Multilingual data | Yes | utf8mb4 everywhere. `ui_translation` has one row per key and language; a missing one falls back to English. Job texts and resumes store their language. | None |
| 8: Naming of physical objects | Yes | `v_` views, `trg_` triggers, `sp_` procedures, `ev_` events, `p_` partitions, `dim_`, `fact_` and `agg_` for analytics. MySQL has no materialised views; the `agg_` tables take their place. | None |
| Reserved keyword check | Yes | No table or column is a reserved word of MySQL 8.0 (checked against `information_schema.keywords`) or of PostgreSQL (checked against its list of reserved words). | None. `language`, `code`, `name`, `description` and a few more are keywords without being reserved. |
| 9: Licensing, devices, and sessions | Yes | `max_users` and `max_devices_per_user` with checks above 0. The limit is enforced at login under a lock; refusals and revocations are audited. | None |
| 10: Money, subscriptions, and history | Yes | Ledger and histories are append-only. A reversal must point to its original entry. Periods cannot overlap. A download refers to its ledger entry. | None |

## Coverage of section 4

| Tier | Domains | Covered |
|---|---|---|
| 1: Mandatory | 19 | All |
| 2: Expected | 13 | All. The activity log and the shortlist history were missing and are now filled by triggers. |
| 3: Optional | 5 | All: salary benchmarks and company ratings (`company_data_reference`), trending jobs (`agg_job_trend_month`), dashboard aggregates (`agg_...`), feature flags (`feature_flag`) |

## Coverage gap register

What we found missing when we compared the first 98 tables with the docket, and what happened to it.

| Gap | State |
|---|---|
| Status values were free text | Closed: `reference_code`, `reference_code_translation` and triggers |
| Append-only, overlaps, seats, device limit and blocking were only comments in the schema or rules of the website | Closed: triggers |
| No activity log for candidates, no history of shortlists | Closed: `candidate_activity_log`, `employer_shortlist_history` |
| Answers to screening questions were stored only as JSON | Closed: `application_answer` |
| Notice period, salary wishes, preferred cities, certificates, company size | Closed: four new tables |
| No aggregates for KPIs | Closed: five `agg_` tables and `sp_refresh_analytics` |
| No retention process | Closed, but switched off until somebody decides on the periods |
| No database roles | Closed: five roles |
| Contact details held placeholders instead of encrypted values | Closed: AES-256-GCM in `talentra_web/vault.py` |
| Publications, patents, awards, volunteering, test scores | Closed: `candidate_accomplishment` |
| Skill linked to a position | Closed: `candidate_experience_skill`, with a trigger that refuses a position of another candidate |
| Recommendations | **Open.** Listed in the [benchmark](05_competitor_benchmark.md) |
