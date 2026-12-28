# Performance report: talentra

28 December 2026, 10:34

| What | Value |
|---|---|
| Hardware and engine | Test server (cloud): 2 CPU cores, Intel Xeon 2.1 GHz, 8 GB RAM; MySQL 8.0.46-0ubuntu0.24.04.6, buffer pool 4.00 GB |
| Data on disk | 0.10 GB rows, 0.08 GB indexes |
| Rows in candidate_profile | 10,000 |
| Rows in job_requirement | 1,000 |
| Rows in job_application | 50,000 |
| Rows in application_status_history | 123,500 |
| Rows in notification_delivery | 20,000 |

Method: one connection, one first run, then up to 200 runs with 50 different example values (at most 60 seconds per query). Times are in milliseconds, measured in the client and include fetching the rows.

## Query set

| Query | Kind | Runs | First run | p50 | p95 | p99 | Pages read from disk |
|---|---|---|---|---|---|---|---|
| Q1 Log in by email | lookup | 200 | 0.45 | 0.09 | 0.17 | 0.21 | 25 |
| Q2 Open jobs for a role in a city | functional | 200 | 0.66 | 0.14 | 0.19 | 0.25 | 5 |
| Q3 Applicants of a job by status | functional | 200 | 5.33 | 0.26 | 0.91 | 1.61 | 295 |
| Q4 Applications of a candidate | functional | 200 | 0.58 | 0.14 | 0.29 | 0.31 | 39 |
| Q5 Candidates with a skill, city and experience | performance | 200 | 3.40 | 0.60 | 1.20 | 1.86 | 187 |
| Q6 Open sessions of a person | transactional | 200 | 0.46 | 0.10 | 0.24 | 0.29 | 19 |
| Q7 Balance of a wallet | transactional | 200 | 0.50 | 0.11 | 0.24 | 0.39 | 17 |
| Q8 Newest messages of a person | functional | 200 | 0.38 | 0.11 | 0.22 | 0.25 | 35 |
| Q9 Is a gig worker free? | transactional | 200 | 1.78 | 0.13 | 0.24 | 0.38 | 22 |
| Q10 History of a profile's views | functional | 200 | 0.43 | 0.10 | 0.19 | 0.24 | 16 |
| Q11 Hiring funnel of the whole platform | performance | 200 | 34.18 | 20.69 | 21.54 | 21.89 | 98 |
| Q12 The same funnel from the aggregate | performance | 200 | 1.69 | 0.21 | 0.24 | 0.25 | 4 |
| Q13 People by the start of any name | functional | 200 | 3.81 | 0.35 | 0.40 | 0.54 | 22 |

## Execution plans

| Query | Plan (table: access, index, rows) |
|---|---|
| Q1 Log in by email | user_account: const, uq_user_account_email, 1 rows |
| Q2 Open jobs for a role in a city | job_requirement: ref, idx_job_requirement_job_role_id_city_id, 2 rows, Using where; Using filesort |
| Q3 Applicants of a job by status | a: ref, idx_job_application_job_requirement_id_application_status, 40 rows; c: eq_ref, PRIMARY, 1 rows |
| Q4 Applications of a candidate | a: ref, idx_job_application_candidate_profile_id_applied_at, 5 rows, Backward index scan; j: eq_ref, PRIMARY, 1 rows |
| Q5 Candidates with a skill, city and experience | c: range, idx_candidate_profile_current_city_id_total_experience_months, 46 rows, Using index condition; Using where; s: eq_ref, uq_candidate_skill_candidate_profile_id_skill_id, 1 rows, Using index |
| Q6 Open sessions of a person | user_session: ref, idx_user_session_user_account_id_ended_at_revoked_at, 1 rows, Using where; Using index |
| Q7 Balance of a wallet | wallet_ledger: ref, idx_wallet_ledger_wallet_id_entry_time, 13 rows |
| Q8 Newest messages of a person | notification_delivery: ref, idx_notification_delivery_user_account_id_delivery_status, 2 rows, Using index; Using filesort |
| Q9 Is a gig worker free? | a: ref, idx_gig_application_gig_worker_profile_id, 5 rows; s: eq_ref, uq_gig_assignment_gig_application_id, 1 rows, Using where; g: eq_ref, PRIMARY, 1 rows, Using where |
| Q10 History of a profile's views | profile_view_history: ref, idx_profile_view_history_candidate_profile_id_viewed_at, 1 rows, Backward index scan |
| Q11 Hiring funnel of the whole platform | fact_application: ALL, no index, 49,840 rows, Using temporary |
| Q12 The same funnel from the aggregate | agg_application_month: ALL, no index, 294 rows, Using temporary |
| Q13 People by the start of any name | user_account: fulltext, idx_user_account_display_name, 1 rows, Using where; Ft_hints: no_ranking |

## One index for each module, before and after

'Without' hides the index from the optimiser (`ALTER INDEX … INVISIBLE`) and makes it visible again afterwards. Median of the runs, in milliseconds.

| Module | Index | Rows in the table | Without | With | Faster | Plan without the index |
|---|---|---|---|---|---|---|
| Master data | idx_city_state_id_name | 31 | 0.10 | 0.09 | no clear gain | city: ALL, no index, 31 rows, Using where; Using filesort |
| Profile | idx_candidate_profile_current_city_id_total_experience_months | 10,000 | 1.79 | 0.16 | 11x | candidate_profile: ALL, no index, 9,906 rows, Using where |
| Jobs and Applications | idx_job_application_candidate_profile_id_applied_at | 50,000 | 1.39 | 0.13 | 10x | j: ALL, no index, 974 rows, Using temporary; Using filesort; a: eq_ref, uq_job_application_job_requirement_id_candidate_profile_id, 1 rows |
| Administration | idx_audit_event_actor_user_id_event_time | 14,569 | 2.39 | 0.18 | 13x | audit_event: ALL, no index, 14,703 rows, Using where; Using filesort |
| Organisation and account | idx_recruiter_mapping_recruiter_user_id_organisation_id | 330 | 0.16 | 0.09 | 2x | recruiter_mapping: ALL, no index, 330 rows, Using where |
| Gig marketplace | idx_gig_request_gig_status_starts_at | 500 | 0.24 | 0.10 | 2x | gig_request: ALL, no index, 500 rows, Using where; Using filesort |
| Licences, devices, sessions | idx_user_session_user_account_id_ended_at_revoked_at | 15,232 | 1.98 | 0.10 | 21x | user_session: ALL, no index, 15,219 rows, Using where |
| Sourcing | idx_sourcing_request_consultant_user_id_request_status | 300 | 0.18 | 0.10 | 2x | sourcing_request: ALL, no index, 300 rows, Using where |
| Subscriptions, wallet, payments | idx_wallet_ledger_wallet_id_entry_time | 5,930 | 0.96 | 0.12 | 8x | wallet_ledger: ALL, no index, 5,835 rows, Using where |
| Notifications, preferences, community | idx_notification_delivery_user_account_id_delivery_status | 20,000 | 3.46 | 0.10 | 35x | notification_delivery: ALL, no index, 20,030 rows, Using where |
| Analytics | idx_fact_application_applied_date_key_status_code | 50,000 | 7.21 | 0.27 | 26x | fact_application: ALL, no index, 49,840 rows, Using where; Using temporary |

## Largest indexes

| Table | Index | MB |
|---|---|---|
| application_status_history | PRIMARY | 12 |
| resume_version | PRIMARY | 7 |
| job_application | PRIMARY | 6 |
| application_status_history | idx_application_status_history_changed_by_user_id | 6 |
| fact_application | PRIMARY | 5 |
| candidate_skill | PRIMARY | 4 |
| application_status_history | idx_application_status_history_job_application_id_changed_at | 4 |
| candidate_experience | PRIMARY | 4 |
| candidate_experience_skill | uq_candidate_experience_skill_candidate_experience_id | 3 |
| candidate_job_activity | PRIMARY | 3 |
| candidate_profile | PRIMARY | 3 |
| candidate_contact | PRIMARY | 3 |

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

**Q13 People by the start of any name**

```sql
SELECT id, display_name FROM user_account WHERE MATCH(display_name) AGAINST(? IN BOOLEAN MODE) AND deleted_at IS NULL LIMIT 20;
```

