# Talentra: fill all 98 tables (Windows run steps)

Files in `D:\talencia_internship`:

| File | What it is |
|---|---|
| `talentra_seed_all_tables.py` | The new generator. It fills all 98 tables, so it **replaces** `talentra_full_dataset_generator.py` (do not run the old one any more). |
| `talentra_smoke_schema.sql` | Creates a separate test database `talentra_smoke` for the smoke test. |

What the generator does at `--scale 1.0` (the docket's laptop-scale seed):
1,000,000 candidate profiles (about 1% planted duplicates, about 22% of names in Telugu or Hindi script), 100,000 job requirements, 5,000,000 applications across the whole pipeline (applied, screening, shortlisted, interview, offered, joined, rejected, withdrawn), plus every other module. That is about **66 million rows** in total.

Safety: foreign-key checks stay ON, rows go in parent-first, every batch is its own commit, it only uses SELECT and INSERT, it never updates or deletes, and it only seeds a master table (skills, cities, plans and so on) when that table is completely empty.

Time and space: on a test machine it ran at about 40,000 to 50,000 rows a second. A full test run took 48 minutes and used 19 GB of disk (data plus MySQL logs). On a laptop expect roughly **1 to 3 hours**. Keep about **35 GB free** on the drive that holds MySQL's data (usually `C:`).

---

## Step 1. Open Command Prompt in the scripts folder

Press the Windows key, type `cmd`, press Enter. Then paste:

```
cd /d D:\talencia_internship
```

Make sure the MySQL library is installed (safe to run again):

```
"C:\Users\Dell\AppData\Local\Programs\Python\Python311\python.exe" -m pip install mysql-connector-python
```

## Step 2. Create the smoke-test database (MySQL Workbench, as root)

1. Open MySQL Workbench and connect to **Local instance MySQL80** as `root`.
2. Menu **File > Open SQL Script...** and choose `D:\talencia_internship\talentra_smoke_schema.sql`.
3. Click the yellow lightning bolt (Execute all).
4. You should see green ticks. This creates `talentra_smoke` and gives `talentra_seed` SELECT and INSERT on it. Your real `talentra` database is not touched.

## Step 3. Smoke test (small, about 70,000 rows, under a minute)

Back in Command Prompt. Check first (inserts nothing):

```
"C:\Users\Dell\AppData\Local\Programs\Python\Python311\python.exe" talentra_seed_all_tables.py --user talentra_seed --database talentra_smoke --scale 0.001 --preflight-only
```

Type the `talentra_seed` password at the prompt and press Enter. The letters stay invisible while you type; that is normal.
It should end with `Preflight passed. No rows were inserted.`

Then run it:

```
"C:\Users\Dell\AppData\Local\Programs\Python\Python311\python.exe" talentra_seed_all_tables.py --user talentra_seed --database talentra_smoke --scale 0.001
```

It should end with `ALL TABLES COMPLETE`, a table of row counts, and **INTEGRITY CHECKS where every "must be 0" line shows 0**.

> If the hidden password prompt gives you trouble, type this first in the same window (it lasts only until you close the window), then run the command again:
> `set TALENTRA_DB_PASSWORD=your_talentra_seed_password`

## Step 4. Check the real `talentra` database

```
"C:\Users\Dell\AppData\Local\Programs\Python\Python311\python.exe" talentra_seed_all_tables.py --user talentra_seed --database talentra --scale 1.0 --preflight-only
```

- If it says `Preflight passed`, go to Step 5.
- If it says `user_account already holds rows that were not made by this generator`, the old 5-table generator (or a different scale) already put rows in `talentra`. The new generator will not mix with them. Only if those rows are throwaway test data, empty the database in Workbench as root:
  1. Run: `DROP DATABASE talentra;` **(this permanently deletes everything in `talentra`, including anything typed in by hand)**
  2. **File > Open SQL Script...** `talentra_mysql8_schema.sql` (already in the same folder), then the lightning bolt.
  3. Run: `GRANT SELECT, INSERT ON talentra.* TO 'talentra_seed'@'localhost';`
  4. Repeat Step 4.

## Step 5. Full run (about 66 million rows)

Plug in the charger and stop the laptop from sleeping, then:

```
"C:\Users\Dell\AppData\Local\Programs\Python\Python311\python.exe" talentra_seed_all_tables.py --user talentra_seed --database talentra --scale 1.0
```

It prints progress every few seconds. When it finishes it prints the row counts and the integrity checks.

**If it stops for any reason** (Ctrl+C, sleep, power cut, error), committed batches are kept. Run the same command with `--resume` added:

```
"C:\Users\Dell\AppData\Local\Programs\Python\Python311\python.exe" talentra_seed_all_tables.py --user talentra_seed --database talentra --scale 1.0 --resume
```

Always use the same `--scale` and `--database` when resuming.

## Step 6. Check the result any time (inserts nothing)

```
"C:\Users\Dell\AppData\Local\Programs\Python\Python311\python.exe" talentra_seed_all_tables.py --user talentra_seed --database talentra --scale 1.0 --verify
```

## Step 7. Optional clean-up (Workbench, as root)

```
DROP DATABASE talentra_smoke;
PURGE BINARY LOGS BEFORE NOW();
```

The first line removes only the test database. The second frees the disk space MySQL used to log the big insert.

---

## Volumes at --scale 1.0 (stated distributions for the design document)

| Area | Rows (approx.) |
|---|---|
| Accounts: candidates 1,000,000, recruiters 30,000 (3 per organisation, the first is the account admin), consultants 5,000, gig workers 50,000, placement officers 1,000, admins 20 | 1,086,020 user_account |
| Organisations: 10,000 employers/clients (every 25th has a parent), 500 institutions | 10,500 |
| Candidate detail: contacts 2.0M, education 1.6M, experience 1.4M, skills 4.0M, languages 1.8M, projects 0.8M, resume versions 1.6M, assessments 0.25M, courses 0.4M | about 13.9M |
| Jobs 100,000; job skills 0.4M; positions 0.13M; questionnaires 50k with 200k questions | about 0.8M |
| Applications 5.0M; status history 12.35M; interviews 1.3M; offers 0.4M; employer shortlists 1.5M; fact_application 5.0M | about 25.5M |
| Identity and sessions: credentials, roles, consent 1.6M, devices 1.6M, sessions 1.6M, login attempts 1.6M, audit events 1.5M | about 10M |
| Gig marketplace: 50k requests, 250k applications, about 31k assignments, earnings, ratings, lists | about 0.5M |
| Money: licences, seats, subscription periods 30k, payment orders 0.2M, invoices, refunds, 35k wallets, wallet ledger 0.8M, credit consumption 0.4M, profile downloads 0.3M, profile views 1M | about 3M |
| Notifications 2M deliveries, community, support, referrals, integrations, analytics dimensions | about 6M |

Built-in test cases the integrity checks look for: gig overlap attempts that were rejected (every 50th gig request) with an audit event, device-limit login rejections with an audit event, revoked devices and sessions, non-overlapping subscription periods with renewals and cancellations, ledger reversals that point at the original entry, blocked parties that never appear in views, downloads or outreach, salaries left NULL when not disclosed (never 0), and a slowly changing dimension version for every 10th job.

## Known limits of the generated data

- `created_by` / `updated_by` are filled on jobs and applications only; elsewhere they are NULL.
- Contact values and identity numbers are stored as one-way tokens (synthetic), not real encryption. Password hashes are bcrypt-shaped placeholders, not hashes of real passwords.
- `sourcing_shortlist.employer_shortlist_id` is left NULL.
- The `language` table keeps whatever rows it already has (the schema seeds en, te, hi).

---

## Docket items still open after the data is loaded

The PDF refers to Section 8 (KPIs), Section 10 (performance method and RTO) and Section 12, but the 12-page copy uploaded here ends after Section 7. Ask the organisers for those sections; the analytics marts, performance report and backup test depend on them.

**Design documents (Phases 1 to 4)**
- DB provider decision with reason (B1), agreed module list (B2, B3).
- Per module: entity list, relationship model, column list with type, domain, nullability justification and sensitivity class (Public / Internal / Personal / Sensitive), and keys and constraints (B4 to B59).
- Schema justification document, including the gig decision (separate subsystem, as the schema does) and its trade-offs.
- Section 5 rule compliance table with every deviation, reason and risk. Deviations already visible in the schema: status values are VARCHAR codes, not lookup tables with per-language display names (rule group 3); analytics dim tables have no audit columns (rule group 4); the reserved-keyword check for MySQL and PostgreSQL is not yet written up.
- Section 6 integration boundary table (ownership, stored vs referenced, failure behaviour, idempotency, audit) for all nine boundaries.
- Competitive coverage benchmark against Naukri, Monster and LinkedIn.

**Rules the schema only describes in comments (needs SQL)**
- Device limit at login under concurrent logins (stored procedure with `SELECT ... FOR UPDATE`) and auditing the rejected attempt (B45).
- No overlapping gig windows per worker and no overlapping subscription periods per licence (triggers or procedures) (B35, B47).
- Append-only audit_event, wallet_ledger, download and view history: per-role GRANTs without UPDATE/DELETE, or BEFORE UPDATE/DELETE triggers (B33, B47, B59).
- Recruiter sees only own-company jobs, consultant only consultant-open jobs, blocked parties never see the blocker: views or procedures plus MySQL roles per actor (B33, B46, B59).

**Phase 5 after seeding**
- Fixed query set of about 12 queries with EXPLAIN plans for the top 10 (B65), seed validation report (B66; the generator's `--verify` output is a start), module queries (B67 to B69).
- Performance baseline p50/p95/p99 (B70), one index per module with before/after timing (B71 to B73), partitioning plan for job_application and notification_delivery (B73), extrapolation to 10M profiles and 100M applications naming the first query to degrade (B74).
- PII handling notes (B75 to B77), threat model (B78), access and audit tests (B79), security design note (B81).
- Backup and restore with timing against the RTO (B80), Gate 2 sign-off (B82).
- Analytics marts and aggregates for the Section 8 KPIs (only the base star schema exists).
