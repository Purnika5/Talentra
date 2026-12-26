# Performance report: talentra_smoke

26 December 2026, 14:54

| What | Value |
|---|---|
| Hardware and engine | Windows 11, 12 CPU cores, Intel64 Family 6 Model 154 Stepping 4, GenuineIntel, MySQL 8.0.41, buffer pool 0.12 GB; MySQL 8.0.41, buffer pool 0.12 GB |
| Data on disk | 0.01 GB rows, 0.01 GB indexes |
| Rows in candidate_profile | 1,000 |
| Rows in job_requirement | 100 |
| Rows in job_application | 5,000 |
| Rows in application_status_history | 12,350 |
| Rows in notification_delivery | 2,000 |

Method: one connection, one first run, then up to 200 runs with 50 different example values (at most 60 seconds per query). Times are in milliseconds, measured in the client and include fetching the rows.

## Query set

| Query | Kind | Runs | First run | p50 | p95 | p99 | Pages read from disk |
|---|---|---|---|---|---|---|---|
| Q1 Log in by email | lookup | 200 | 0.35 | 0.09 | 0.21 | 0.33 | 0 |
| Q2 Open jobs for a role in a city | functional | 200 | 0.22 | 0.17 | 0.77 | 0.81 | 0 |
| Q3 Applicants of a job by status | functional | 200 | 1.06 | 0.31 | 0.97 | 1.19 | 0 |
| Q4 Applications of a candidate | functional | 200 | 0.90 | 0.16 | 0.73 | 0.87 | 0 |
| Q5 Candidates with a skill, city and experience | performance | 200 | 1.30 | 0.32 | 1.25 | 1.57 | 0 |
| Q6 Open sessions of a person | transactional | 200 | 0.18 | 0.11 | 0.59 | 0.62 | 0 |
| Q7 Balance of a wallet | transactional | 200 | 0.22 | 0.13 | 0.62 | 0.68 | 0 |
| Q8 Newest messages of a person | functional | 200 | 0.27 | 0.15 | 0.38 | 0.71 | 0 |
| Q9 Is a gig worker free? | transactional | 200 | 0.92 | 0.17 | 0.74 | 0.80 | 0 |
| Q10 History of a profile's views | functional | 200 | 0.19 | 0.12 | 0.51 | 0.61 | 0 |
| Q11 Hiring funnel of the whole platform | performance | 200 | 13.88 | 11.35 | 14.68 | 16.18 | 0 |
| Q12 The same funnel from the aggregate | performance | 200 | 1.55 | 0.42 | 1.47 | 1.84 | 0 |

## Execution plans

| Query | Plan (table: access, index, rows) |
|---|---|
| Q1 Log in by email | user_account: const, uq_user_account_email, 1 rows |
| Q2 Open jobs for a role in a city | job_requirement: ref, idx_job_requirement_job_role_id_city_id, 1 rows, Using where; Using filesort |
| Q3 Applicants of a job by status | a: ref, idx_job_application_job_requirement_id_application_status, 16 rows; c: eq_ref, PRIMARY, 1 rows |
| Q4 Applications of a candidate | a: ref, idx_job_application_candidate_profile_id_applied_at, 3 rows, Backward index scan; j: eq_ref, PRIMARY, 1 rows |
| Q5 Candidates with a skill, city and experience | c: ref, idx_candidate_profile_current_city_id, 18 rows, Using where; s: eq_ref, uq_candidate_skill_candidate_profile_id_skill_id, 1 rows, Using index |
| Q6 Open sessions of a person | user_session: ref, idx_user_session_user_account_id_ended_at_revoked_at, 1 rows, Using where; Using index |
| Q7 Balance of a wallet | wallet_ledger: ref, idx_wallet_ledger_wallet_id_entry_time, 11 rows |
| Q8 Newest messages of a person | notification_delivery: ref, idx_notification_delivery_user_account_id_delivery_status, 3 rows, Using index; Using filesort |
| Q9 Is a gig worker free? | a: ref, idx_gig_application_gig_worker_profile_id, 5 rows; s: eq_ref, uq_gig_assignment_gig_application_id, 1 rows, Using where; g: eq_ref, PRIMARY, 1 rows, Using where |
| Q10 History of a profile's views | profile_view_history: ref, idx_profile_view_history_candidate_profile_id_viewed_at, 2 rows, Backward index scan |
| Q11 Hiring funnel of the whole platform | fact_application: ALL, no index, 5,031 rows, Using temporary |
| Q12 The same funnel from the aggregate | agg_application_month: ALL, no index, 286 rows, Using temporary |

## One index for each module, before and after

'Without' hides the index from the optimiser (`ALTER INDEX … INVISIBLE`) and makes it visible again afterwards. Median of the runs, in milliseconds.

| Module | Index | Rows in the table | Without | With | Faster | Plan without the index |
|---|---|---|---|---|---|---|
| Master data | idx_city_state_id_name | 31 | 0.46 | 0.15 | 3x | city: ALL, no index, 31 rows, Using where; Using filesort |
| Profile | idx_candidate_profile_current_city_id | 1,000 | 0.82 | 0.11 | 7x | candidate_profile: ALL, no index, 1,000 rows, Using where |
| Jobs and Applications | idx_job_application_candidate_profile_id_applied_at | 5,000 | 0.44 | 0.22 | 2x | j: ALL, no index, 100 rows, Using temporary; Using filesort; a: eq_ref, uq_job_application_job_requirement_id_candidate_profile_id, 1 rows |
| Administration | idx_audit_event_actor_user_id_event_time | 1,518 | 0.54 | 0.22 | 2x | audit_event: ALL, no index, 1,508 rows, Using where; Using filesort |
| Organisation and account | idx_recruiter_mapping_recruiter_user_id_organisation_id | 66 | 0.13 | 0.11 | no clear gain | recruiter_mapping: ALL, no index, 66 rows, Using where |
| Gig marketplace | idx_gig_request_gig_status_starts_at | 50 | 0.32 | 0.17 | 2x | gig_request: ALL, no index, 50 rows, Using where; Using filesort |
| Licences, devices, sessions | idx_user_session_user_account_id_ended_at_revoked_at | 1,593 | 0.68 | 0.11 | 6x | user_session: ALL, no index, 1,593 rows, Using where |
| Sourcing | idx_sourcing_request_consultant_user_id_request_status | 30 | 0.57 | 0.13 | 4x | sourcing_request: ALL, no index, 30 rows, Using where |
| Subscriptions, wallet, payments | idx_wallet_ledger_wallet_id_entry_time | 763 | 0.28 | 0.14 | 2x | wallet_ledger: ALL, no index, 763 rows, Using where |
| Notifications, preferences, community | idx_notification_delivery_user_account_id_delivery_status | 2,000 | 0.52 | 0.12 | 4x | notification_delivery: ALL, no index, 2,000 rows, Using where |
| Analytics | idx_fact_application_applied_date_key_status_code | 5,000 | 1.22 | 0.22 | 6x | fact_application: ALL, no index, 5,031 rows, Using where; Using temporary |

## Largest indexes

| Table | Index | MB |
|---|---|---|
| resume_version | PRIMARY | 2 |
| application_status_history | PRIMARY | 2 |
| job_application | PRIMARY | 1 |
| fact_application | PRIMARY | 0 |
| application_status_history | idx_application_status_history_changed_by_user_id | 0 |
| application_status_history | idx_application_status_history_job_application_id_changed_at | 0 |
| candidate_experience | PRIMARY | 0 |
| candidate_skill | PRIMARY | 0 |
| candidate_profile | PRIMARY | 0 |
| job_application | idx_job_application_job_requirement_id_application_status | 0 |
| job_application | uq_job_application_job_requirement_id_candidate_profile_id | 0 |
| notification_delivery | PRIMARY | 0 |

## Query text

**Q1 Log in by email**

```sql
SELECT id, account_status FROM user_account WHERE email=?;
```

**Q2 Open jobs for a role in a city**

```sql
SELECT id, job_title, min_salary, max_salary FROM job_requirement WHERE job_role_id=? AND city_id=? AND job_status='open' AND publish_state='published' ORDER BY published_at DESC LIMIT 20;
```

**Q3 Applicants of a job by status**

```sql
SELECT a.id, c.headline, a.applied_at FROM job_application a JOIN candidate_profile c ON c.id=a.candidate_profile_id WHERE a.job_requirement_id=? AND a.application_status='applied' LIMIT 100;
```

**Q4 Applications of a candidate**

```sql
SELECT a.id, j.job_title, a.application_status FROM job_application a JOIN job_requirement j ON j.id=a.job_requirement_id WHERE a.candidate_profile_id=? ORDER BY a.applied_at DESC LIMIT 50;
```

**Q5 Candidates with a skill, city and experience**

```sql
SELECT c.id, c.headline FROM candidate_skill s JOIN candidate_profile c ON c.id=s.candidate_profile_id WHERE s.skill_id=? AND c.current_city_id=? AND c.total_experience_months>=36 AND c.deleted_at IS NULL AND c.profile_visibility<>'private' LIMIT 20;
```

**Q6 Open sessions of a person**

```sql
SELECT COUNT(*) FROM user_session WHERE user_account_id=? AND ended_at IS NULL AND revoked_at IS NULL;
```

**Q7 Balance of a wallet**

```sql
SELECT SUM(IF(entry_type='debit',-amount,amount)) FROM wallet_ledger WHERE wallet_id=?;
```

**Q8 Newest messages of a person**

```sql
SELECT id, delivery_status, queued_at FROM notification_delivery WHERE user_account_id=? ORDER BY queued_at DESC LIMIT 50;
```

**Q9 Is a gig worker free?**

```sql
SELECT g.id FROM gig_application a JOIN gig_assignment s ON s.gig_application_id=a.id JOIN gig_request g ON g.id=a.gig_request_id WHERE a.gig_worker_profile_id=? AND s.assignment_status<>'cancelled' AND g.starts_at<UTC_TIMESTAMP()+INTERVAL 30 DAY AND g.ends_at>UTC_TIMESTAMP();
```

**Q10 History of a profile's views**

```sql
SELECT viewer_user_id, viewed_at FROM profile_view_history WHERE candidate_profile_id=? ORDER BY viewed_at DESC LIMIT 50;
```

**Q11 Hiring funnel of the whole platform**

```sql
SELECT status_code, SUM(application_count) FROM fact_application GROUP BY status_code;
```

**Q12 The same funnel from the aggregate**

```sql
SELECT status_code, SUM(application_count) FROM agg_application_month GROUP BY status_code;
```

