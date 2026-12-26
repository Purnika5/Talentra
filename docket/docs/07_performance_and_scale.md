# Performance and full scale (B65, B70 to B74, B80)

> **Read this first.** These measurements were made on small data: 1,000 candidates on our laptop, and 1,000 and 10,000 candidates on a test server with 2 CPU cores and 8 GB of memory. The docket asks for 1 million candidates and 5 million applications on the laptop, and does **not** accept a projection without that. The projection below is therefore a first estimate. To replace it, load the full data, upgrade it, and run `python docket_tool.py measure --database talentra`.

The full reports with plans and query texts: [10,000 candidates](../results/performance_talentra.md), [1,000 candidates on the laptop](../results/performance_talentra_smoke.md).

## Measured on our laptop, 26 December 2026

Windows 11, 12 CPU cores, MySQL 8.0.41 with a buffer pool of 0.12 GB. Data: 1,000 candidates, 100 jobs, 5,000 applications. 200 runs for each query, times in milliseconds.

| Query | p50 | p95 | p99 |
|---|---|---|---|
| Q1 Log in by email | 0.09 | 0.21 | 0.33 |
| Q2 Open jobs for a role in a city | 0.17 | 0.77 | 0.81 |
| Q3 Applicants of a job by status | 0.31 | 0.97 | 1.19 |
| Q4 Applications of a candidate | 0.16 | 0.73 | 0.87 |
| Q5 Candidates with a skill, city and experience | 0.32 | 1.25 | 1.57 |
| Q6 Open sessions of a person | 0.11 | 0.59 | 0.62 |
| Q7 Balance of a wallet | 0.13 | 0.62 | 0.68 |
| Q8 Newest messages of a person | 0.15 | 0.38 | 0.71 |
| Q9 Is a gig worker free? | 0.17 | 0.74 | 0.80 |
| Q10 History of a profile's views | 0.12 | 0.51 | 0.61 |
| Q11 Hiring funnel of the whole platform | 11.35 | 14.68 | 16.18 |
| Q12 The same funnel from the aggregate | 0.42 | 1.47 | 1.84 |

Every query stays below [our assumed limits](09_assumptions_sections_8_10_12.md). On this small data that is easy, and it says nothing about 1 million candidates. The buffer pool is still MySQL's small default; it has to be raised before the full data is measured.

On the same laptop: 63 of 63 [rule tests](../results/access_and_rule_test_talentra_smoke.md) passed, 0 [data checks](../results/validation_talentra_smoke.md) failed, and the [backup](../results/backup_and_restore_talentra_smoke.md) was restored with all 114 tables and 80,127 rows the same. Repeat all of it with `RUN_ALL_CHECKS.bat`.

## How the queries grow: test server, p95 in milliseconds

| Query | 5,000 applications | 50,000 applications | How it grows |
|---|---|---|---|
| Q1 Log in by email | 0.14 | 0.13 | Not with the data: one row by a unique key |
| Q2 Open jobs for a role in a city | 0.19 | 0.43 | With the open jobs of one role and city |
| Q3 Applicants of a job by status | 0.48 | 0.32 | Limited to 100 rows |
| Q4 Applications of a candidate | 0.20 | 0.28 | With the applications of one person |
| Q5 Candidates with a skill, city and experience | 0.56 | 1.67 | **With the candidates of one city** |
| Q6 Open sessions of a person | 0.16 | 0.17 | No |
| Q7 Balance of a wallet | 0.17 | 0.19 | With the entries of one wallet |
| Q8 Newest messages of a person | 0.20 | 0.14 | With the messages of one person |
| Q9 Is a gig worker free? | 0.27 | 0.18 | With the gigs of one worker |
| Q10 Views of a profile | 0.19 | 0.13 | Limited to 50 rows |
| Q11 Hiring funnel from all facts | 2.95 | 25.92 | **In step with the table: 10 times the rows, 9 times as long** |
| Q12 The same from the aggregate | 0.54 | 0.36 | No: it reads one row per month and status |

## One index for each module, 10,000 candidates

| Module | Index on | Without | With | Faster |
|---|---|---|---|---|
| Master data | `city` (state, name) | 0.23 ms | 0.11 ms | 2x |
| Profile | `candidate_profile` (city) | 2.00 ms | 0.17 ms | 12x |
| Jobs and Applications | `job_application` (candidate, applied at) | 1.98 ms | 0.21 ms | 9x |
| Administration | `audit_event` (actor, time) | 3.15 ms | 0.13 ms | 25x |
| Organisation and account | `recruiter_mapping` (recruiter, company) | 0.22 ms | 0.11 ms | 2x |
| Gig marketplace | `gig_request` (status, start) | 0.35 ms | 0.12 ms | 3x |
| Licences, devices, sessions | `user_session` (person, ended, revoked) | 2.20 ms | 0.10 ms | 22x |
| Sourcing | `sourcing_request` (consultant, status) | 0.34 ms | 0.12 ms | 3x |
| Subscriptions, wallet, payments | `wallet_ledger` (wallet, time) | 1.34 ms | 0.19 ms | 7x |
| Notifications | `notification_delivery` (person, status, time) | 4.69 ms | 0.21 ms | 22x |
| Analytics | `fact_application` (date, status) | 9.21 ms | 0.44 ms | 21x |

The gain grows with the table, because without the index MySQL reads all of it. For `city`, `recruiter_mapping` and `sourcing_request` the tables are too small to show much.

## First estimate for full scale: 10 million candidates, 100 million applications

**Model.** Size grows in step with the rows. A lookup by index reads three to five pages at any size. A full scan grows in step with the rows.

| | Measured per row | At full scale |
|---|---|---|
| `job_application` with its indexes | about 310 bytes | about 31 GB |
| `application_status_history` (2.5 rows per application) | about 175 bytes | about 43 GB |
| `candidate_profile` | about 360 bytes | about 3.6 GB |

These three tables alone are about 78 GB. A laptop gives MySQL a few GB of memory, so most index lookups will have to read from the disk: expect a few milliseconds instead of a few tenths.

**The query that gets worse first is Q11**, the funnel over all facts. It took 25 ms for 50,000 rows, which is 0.5 microseconds per row. For 100 million rows that is about **50 seconds** in memory, and longer from the disk. The answer is in the design already: Q12 reads `agg_application_month` and does not grow.

**Of the queries behind a page, it is Q5**, the candidate search. MySQL starts from the city and checks each candidate there. With 31 cities, one city holds about 320,000 of 10 million candidates. A frequent skill finds 20 people quickly; a rare one makes MySQL check nearly all of them. What we would do: an index on (`current_city_id`, `total_experience_months`), and above that size a search engine beside MySQL.

## Backup and restore

| | 81,000 rows |
|---|---|
| Backup with mysqldump | about 1 second, 11 MB |
| Restore | about 3 seconds |
| Compared | 114 tables, triggers, views, procedures, events and keys are all the same |

The recovery time that the docket allows is in its section 10, which our copy does not have; we assume [4 hours](09_assumptions_sections_8_10_12.md). At full scale `mysqldump` would take hours to restore. A physical backup (MySQL Enterprise Backup or Percona XtraBackup) with the binary log is the right tool there.
