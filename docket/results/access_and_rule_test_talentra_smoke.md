# Access and rule test: talentra_smoke

28 December 2026, 11:12. **67 passed, 0 failed, 0 skipped.** Each test tries something that is not allowed and expects MySQL to refuse it. Everything is undone afterwards.

| Module | Test | Result | Answer of MySQL |
|---|---|---|---|
| Append-only | change a row of audit_event | Pass | audit_event is append-only |
| Append-only | delete a row of audit_event | Pass | audit_event is append-only |
| Append-only | change a row of wallet_ledger | Pass | wallet_ledger is append-only |
| Append-only | delete a row of wallet_ledger | Pass | wallet_ledger is append-only |
| Append-only | change a row of profile_view_history | Pass | profile_view_history is append-only |
| Append-only | delete a row of profile_view_history | Pass | profile_view_history is append-only |
| Append-only | change a row of profile_download_history | Pass | profile_download_history is append-only |
| Append-only | delete a row of profile_download_history | Pass | profile_download_history is append-only |
| Append-only | change a row of application_status_history | Pass | application_status_history is append-only |
| Append-only | delete a row of application_status_history | Pass | application_status_history is append-only |
| Append-only | change a row of login_attempt | Pass | login_attempt is append-only |
| Append-only | delete a row of login_attempt | Pass | login_attempt is append-only |
| Append-only | change a row of credit_consumption | Pass | credit_consumption is append-only |
| Append-only | delete a row of credit_consumption | Pass | credit_consumption is append-only |
| Append-only | change a row of candidate_activity_log | Pass | candidate_activity_log is append-only |
| Append-only | delete a row of candidate_activity_log | Pass | candidate_activity_log is append-only |
| Append-only | change a row of employer_shortlist_history | Pass | employer_shortlist_history is append-only |
| Append-only | delete a row of employer_shortlist_history | Pass | employer_shortlist_history is append-only |
| Payments | change the amount of an order | Pass | payment_order: amount, currency, person and reference never change. Add a refund instead |
| Payments | delete an invoice | Pass | invoice: financial records are never deleted |
| Wallet | spend more than the balance | Pass | wallet_ledger: the balance is too low |
| Wallet | a reversal without the original entry | Pass | wallet_ledger: a reversal must point to an entry of the same wallet |
| Codes | a status that is not in the code list | Pass | job_requirement.job_status is not an active code of reference_code.job_status |
| Codes | the right word in the wrong case | Pass | job_requirement.job_status is not an active code of reference_code.job_status |
| Subscriptions | two periods at the same time | Pass | subscription_period: this licence has a period at that time already |
| Gig marketplace | book a worker twice for the same time | Pass | gig_assignment: the worker is booked at that time already |
| Licences | more people than seats | Pass | licence_seat: all seats of this licence are taken |
| Sourcing | a consultant asks for a job that is not open to consultants | Pass | sourcing_request: this job is not open to consultants |
| Organisation | a recruiter posts a job for another company | Pass | job_requirement: the person does not belong to this company |
| Blocking | a blocked person views the candidate | Pass | profile_view_history: this candidate blocked the person or the company |
| Blocking | a blocked person downloads the candidate | Pass | profile_download_history: this candidate blocked the person or the company |
| Administration | the recruiter role gets the right to register candidates | Pass | role_permission: this role may not register candidates |
| Profile | a recruiter registers a candidate | Pass | candidate_profile: only the candidate can register |
| Standards | an email address with capital letters | Pass | Check constraint 'chk_user_account_email' is violated. |
| Standards | a phone number that is not E.164 | Pass | Check constraint 'chk_user_account_phone' is violated. |
| Standards | a salary of zero for 'not disclosed' | Pass | Check constraint 'chk_job_requirement_salary_known' is violated. |
| Profile | an accomplishment of a kind that is not in the code list | Pass | candidate_accomplishment.accomplishment_type_code is not an active code of reference_code.accomplishment_type |
| Profile | link a skill to a position of another candidate | Pass | The skill and the position belong to different candidates |
| Search | names and titles have a full-text index | Pass | 3 tables |
| Analytics | the daily refresh is switched on | Pass | event enabled, scheduler ON |
| Audit | change a password in SQL | Pass | 1 new audit row, credential.change |
| Audit | suspend an account in SQL | Pass | 1 new audit row, user_account.status |
| Audit | revoke a device in SQL | Pass | 1 new audit row, device.revoke |
| Encryption | no contact detail without encryption | Pass | 0 rows |
| Encryption | the key opens the values | Pass | 200 of 200 opened |
| Encryption | a value copied to another candidate cannot be opened | Pass | refused |
| Encryption | a changed value cannot be opened | Pass | refused |
| Devices | ten logins at once with a limit of two | Pass | 2 sessions opened, 8 refused: user_session: device limit reached |
| Roles | guest may run: SELECT * FROM v_published_jobs LIMIT 1 | Pass | 1 row(s) returned |
| Roles | guest may not run: SELECT * FROM user_account LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'user_account' |
| Roles | guest may not run: SELECT * FROM job_application LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'job_application' |
| Roles | recruiter may run: CALL sp_company_job(1) | Pass | 0 row(s) returned |
| Roles | recruiter may run: CALL sp_visible_candidate(1,1,5) | Pass | 0 row(s) returned |
| Roles | recruiter may not run: SELECT * FROM job_requirement LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'job_requirement' |
| Roles | recruiter may not run: SELECT * FROM candidate_contact LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'candidate_contact' |
| Roles | recruiter may not run: DELETE FROM audit_event LIMIT 1 | Pass | DELETE command denied to user 'talentra_role_test'@'localhost' for table 'audit_event' |
| Roles | consultant may run: SELECT * FROM v_consultant_job LIMIT 1 | Pass | 1 row(s) returned |
| Roles | consultant may not run: SELECT * FROM job_requirement LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'job_requirement' |
| Roles | consultant may not run: SELECT * FROM wallet LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'wallet' |
| Roles | analyst may run: SELECT * FROM agg_kpi_day LIMIT 1 | Pass | 1 row(s) returned |
| Roles | analyst may not run: SELECT * FROM candidate_profile LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'candidate_profile' |
| Roles | analyst may not run: UPDATE fact_application SET application_count=2 LIMIT 1 | Pass | UPDATE command denied to user 'talentra_role_test'@'localhost' for table 'fact_application' |
| Roles | auditor may run: SELECT * FROM audit_event LIMIT 1 | Pass | 1 row(s) returned |
| Roles | auditor may run: SELECT * FROM v_masked_user LIMIT 1 | Pass | 1 row(s) returned |
| Roles | auditor may not run: SELECT * FROM credential LIMIT 1 | Pass | SELECT command denied to user 'talentra_role_test'@'localhost' for table 'credential' |
| Roles | auditor may not run: UPDATE audit_event SET outcome='x' LIMIT 1 | Pass | UPDATE command denied to user 'talentra_role_test'@'localhost' for table 'audit_event' |
| Roles | auditor may not run: INSERT INTO audit_event(action_code,entity_name) VALUES('x','x') | Pass | INSERT command denied to user 'talentra_role_test'@'localhost' for table 'audit_event' |
