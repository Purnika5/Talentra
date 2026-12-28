# Design and justification

This document delivers the schema justification that the docket asks for (B1 to B3, B16 to B19, sections 2, 3 and 5). The tables themselves are in [02_data_dictionary.md](02_data_dictionary.md).

> The docket copy we have ends after section 7. It refers to section 8 (KPIs), section 10 (performance method and recovery time) and section 12 (scale), which are not in it. What we assume instead is in [09](09_assumptions_sections_8_10_12.md).

## B1: Database provider

**MySQL 8.0 with InnoDB.**

| Reason | What it means here |
|---|---|
| Row locks inside transactions | Device limit, seats, wallet balance, gig bookings and subscription periods are checked while the parent row is locked. Ten logins at the same moment open only two sessions (see the test results). |
| Clustered primary keys | Rows arrive in id order, so 5 million applications load without page splits, and lookups by id need one read. |
| Invisible indexes | We could measure each index with and without its use, without building it again. |
| Team knowledge and tools | MySQL Workbench was available on the laptop. |

**What we gave up.** PostgreSQL has exclusion constraints, which prevent overlapping periods without a trigger, partial indexes, and row-level security. MySQL has none of the three. We replaced them with triggers that lock the parent row, and with procedures and views for each role.

## B2 and B3: Modules

The eleven modules of the docket are used as they are. Profile, Jobs and Applications, and Master data are common. The owners are in the data dictionary. Every table belongs to exactly one module; the script that writes the dictionary stops if one is missing.

## Which workflows are central

| Central to the schema | Why |
|---|---|
| Registration, profile, resume | Everything else refers to a person |
| Job posting, application, status tracking | The hiring pipeline is the "single view" that the problem statement asks for |
| Gig request, application, assignment | The primary revenue category |
| Wallet, credits, subscription, payment | Money needs the strictest rules |
| Login, devices, roles, blocking, audit | Every other workflow depends on them |

| Secondary | Why |
|---|---|
| Notifications, job alerts | They follow from other events and could be rebuilt. They are high in volume, so they are kept apart from the pipeline. |
| Support tickets, FAQs, community, referrals | Useful, but no other table depends on them |
| Self-assessment, courses, certificates | They enrich a profile; a profile works without them |

## Gig work: a separate subsystem

Gigs have their own tables (`gig_request`, `gig_application`, `gig_assignment` and six more). They do not share `job_requirement` and `job_application`.

| | Separate subsystem (chosen) | One shared model |
|---|---|---|
| **Integrity** | Start, end and price are NOT NULL with check constraints. The rule "never booked twice" needs only gig tables. | These columns would be NULL for 100,000 permanent jobs, and the checks would need "only if it is a gig" everywhere. |
| **Reporting** | A report over both needs a UNION. `fact_application` and `fact_gig` share the dimensions for date and company, which solves this in the star schema. | One table answers "all work on the platform" directly. |
| **Future change** | The gig lifecycle (handoff, reconciled earnings, rating) can change without touching the hiring pipeline. | A change for gigs risks the pipeline of all other jobs. |
| **Cost** | Two sets of tables, and two places for a change that affects both | Fewer tables |

We chose the separate subsystem because the docket gives gigs a separate worker profile, a price, a time window and an external fulfilment system. Little is left to share. The user account is shared: one person can be a candidate and a gig worker.

## The other job categories

General staffing, professional staffing, permanent, apprentice, campus, consultant marketplace and managed remote work share `job_requirement`. They follow from `employment_type_id`, `work_type_id`, `job_role_id`, the experience range and `consultant_open`. One job can be in several categories, for example permanent and remote, so a single category column would be wrong.

## Where each privilege is enforced

| Rule of section 3 | In the database | In the access layer (`talentra_website`) |
|---|---|---|
| Rights of a role | `role_permission`; the five MySQL roles `talentra_..._role` see only views and procedures | `server.py` checks the permission before every function |
| Recruiter: only own company | `trg_job_requirement_company_bi/_bu`, `sp_company_job` | `own_job()` in `company.py` |
| Consultant: only open jobs | `trg_sourcing_request_open_bi`, `trg_sourcing_shortlist_open_bi`, `v_consultant_job` | `consultant.py` |
| Blocked party cannot see the candidate | `trg_..._blocked_bi` on views, downloads, shortlists, proposals and outreach; `sp_visible_candidate` | One rule in `people.py`, used by every candidate query |
| Recruiter cannot register candidates | `trg_candidate_profile_register_bi`, `trg_role_permission_recruiter_bi` | There is no such function |
| Audit trail | Append-only triggers; changes made directly in SQL are recorded by `trg_..._audit_...` | `tx.audit()` in every sensitive function |

**What the database cannot do.** All website users share one MySQL user, so MySQL does not know which person asks. Reading rules for a single person are therefore enforced in the access layer. The procedures take the person's id from it and trust it.

**Sub-roles inside a company** (posting, interviewing, pipeline) are out of scope. To add them later: new rows in `access_role` and `role_permission`, and a nullable `access_role_id` in `organisation_user`, so that a right can depend on the company. No existing table would change its meaning.

## Concurrency: the mechanism

Every rule that counts or compares rows works in the same way, in a trigger: **lock the parent row with `SELECT ... FOR UPDATE`, check, then insert or refuse.** Two transactions for the same parent wait for each other; others are not affected.

| Rule | Row that is locked |
|---|---|
| Device limit | `user_account` |
| Seats of a licence | `subscription_licence` |
| Subscription periods do not overlap | `subscription_licence` |
| Gig windows do not overlap | `gig_worker_profile` |
| Wallet never below zero | `wallet` |

**Device limit.** A session counts while it is not ended, not revoked and was used in the last 12 hours. The limit is `max_devices_per_user` of the person's licence, or 2 without a licence. A place becomes free by logging out, by revoking the session or device, or after 12 hours without use. `sp_open_session` and the website write a refused login to `login_attempt` and `audit_event`.

## Deleting and keeping data

The rule for each entity is in the table `retention_rule` and in the data dictionary.

- **Soft delete:** `user_account`, `candidate_profile`, `organisation`, `job_requirement` have `deleted_at`. The `v_active_...` views and the queries of the website leave these rows out.
- **On request:** the website closes the account at once. `sp_anonymise_user` removes the name, email address, phone number, contacts, education, experience and resume text. Applications and money records stay, without a name.
- **On inactivity:** `sp_apply_retention` does the same 30 days after a deletion request, and after 36 months without a login.
- The nightly event `ev_apply_retention` is **switched off** on delivery, because it removes data for good. `ALTER EVENT ev_apply_retention ENABLE;` starts it.

The periods are our proposal. The company's legal team has to confirm them.

## Analytics layer

A star schema: `fact_application` (one row per application) and `fact_gig` (one row per assignment), with `dim_date`, `dim_job`, `dim_organisation` and `dim_candidate`. The dimensions are slowly changing, type 2: `effective_from`, `effective_to`, `is_current`, with a unique key on the business id and `effective_from`. `dim_candidate` holds an experience band and a city, and no name.

Five aggregates are filled only by `sp_refresh_analytics`. The refresh adds new facts, follows changed statuses, writes a new version of a job whose title changed, and then rebuilds the aggregates. `ev_refresh_analytics` runs it once a day. A laptop is not always on at night, so the event looks every hour and works only if the values of today are missing. The page *Stakeholder KPIs* also shows six values for each of the last 12 months.

Section 8 with the KPI list is missing from our copy. We defined 24 KPIs by stakeholder. They are on the page *Stakeholder KPIs* of the website, each with its meaning and SQL.

## Match score

The website compares a candidate with a job and shows a score from 0 to 100 with its reasons (`talentra_web/match.py`).

| Part | Points | Rule |
|---|---|---|
| Skills | 60 | Share of the job's skills that the candidate has. A required skill counts twice. |
| Experience, place and pay | 40 | 20 for the years, 15 for the city or work from home, 5 for the wished salary. They count only in the same share as the skills fit. |

**Decisions.** It is worked out when it is needed and not stored, so it is never out of date and needs no table. It uses no name, age, gender or language. It sorts and explains, and never rejects anyone. A company does not see the wishes about salary and places. **What we gave up:** sorting by match compares only the newest 300 jobs of a search.

## Partitioning plan (B73)

Two tables grow without an end: `job_application` (100 million at full scale) and `notification_delivery`.

| | `job_application` | `notification_delivery` |
|---|---|---|
| Partition by | `RANGE` on `applied_at`, one per quarter | `RANGE` on `queued_at`, one per month |
| Gain | Old quarters can be archived; reports over a period read few partitions | Deleting 12-month-old messages becomes `DROP PARTITION`, which takes seconds instead of millions of row deletes |
| Cost in MySQL | A partitioned table can have **no foreign keys**, and every unique key must contain the partition column. We would lose `uq_job_application_...` (one application per job and candidate) and the links from interviews, offers and history. | The two foreign keys are lost. No table points to it. |
| Decision | **Not partitioned.** Integrity of the pipeline is worth more. The queries of the pages read by candidate or by job, and would have to look into every partition. Move finished applications older than 3 years to an archive table instead. | **Partition at full scale**, before the table passes about 100 million rows. Not needed for the laptop data. |

Names would be `p_2027_01`. High-volume writes (B57): deliveries are written in batches, the primary key grows in order, and the table has only one index besides its keys.

## Deviations from section 5

Each one is a decision, with its reason and its risk.

| # | Rule | Deviation | Reason | Risk and what we do about it |
|---|---|---|---|---|
| 1 | 1: foreign keys are named `<table>_id` | Columns with a role: `consultant_user_id`, `recruiter_user_id`, `added_by_user_id`, `parent_organisation_id`, `location_city_id`, `content_language_id`... | Several columns point to the same table; the rule would give them the same name. | A reader may look for a table `consultant_user`. The dictionary lists the target of every column. |
| 2 | 1: index names | Two names would be longer than the 64 characters MySQL allows. The last column is left out. | Limit of MySQL | None: the columns are in the dictionary. |
| 3 | 1: primary keys are named `id` | `dim_date.date_key`, `dim_job.job_key`, `dim_organisation.organisation_key`, `dim_candidate.candidate_key` | Usual in star schemas; keeps the key apart from the business id | None: only the analytics layer uses them. |
| 4 | 2: foreign keys | `audit_event`, `external_reference`, `wallet_ledger`, `credit_consumption` and `social_share_event` hold a table name and an id | One column refers to many tables | A reference can point nowhere. Rows are never deleted from the tables they mostly refer to. |
| 5 | 3: enumerations in a lookup table | One shared table `reference_code` for 73 columns. Triggers check the value instead of foreign keys. | 50 small tables with the same columns would add 50 joins and no information | Triggers cost time on every insert, and `LOAD DATA` or a replica with other settings could skip nothing but must run them. The test and the validation report check all columns. |
| 6 | 3: enumerations | Codes that arrive from outside or from the program (`provider_code`, `gateway_code`, `notification_type`, `event_type`, `action_code`, `destination_code`, `qualification.level_code`) have no code list | A new provider or event must not stop an incoming message | Spelling mistakes are possible. They are written by programs, never typed by people. |
| 7 | 3: timestamps with the time zone of the source | Not stored. All times are UTC and are shown in the time zone of the viewer's browser. | Only interviews and gigs in person depend on a place, and the place is known from the city | An interview could be shown in the viewer's time, not in the time of the place. |
| 8 | 4: four audit columns | Missing in the four `dim_` tables and the five `agg_` tables | Only the refresh writes them. Dimensions have `effective_from`; aggregates have `refreshed_at`. | None |
| 9 | 4: retention "implemented" | Implemented, but the event is switched off | It removes personal data for good. A person has to decide. | Data is kept too long until somebody switches it on. |
| 10 | 3: person name | `candidate_profile` has `first_name` and a nullable `last_name` | Employers in India ask for both. People with one name leave `last_name` empty; `display_name` holds the full name in the person's own order. | None |
