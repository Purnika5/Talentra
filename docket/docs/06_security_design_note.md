# Security design note (B75 to B79, B81)

## What is protected, and how

The class of every column is in the [data dictionary](02_data_dictionary.md).

| Module | Data | Approach | State |
|---|---|---|---|
| Administration | Password | Hashed with scrypt and a salt for each password | Works in the website. The sample accounts hold placeholders, except the demo accounts. |
| Administration | Identity check | Only the outcome and the token of the service. The number itself is never stored. | Schema and sample data |
| Administration | Email address and phone number of an account | In clear, because the login and messages need them. Access only through the website or masked in `v_masked_user` (`an***@example.test`, `+91******10`). | Works |
| Organisation | Tax and registration numbers | Token: a keyed hash (HMAC-SHA-256) and the last four characters. The key is outside the database, in `.site_key`. | Works |
| Profile | Contact details of a candidate | `contact_value_encrypted`: AES-256-GCM with 12 random bytes per value. Each value is tied to its candidate and kind, so a changed or copied value cannot be opened. | Works: `talentra_web/vault.py`. A company sees a contact only after a download or an application, and only if the candidate allows it. |
| Profile | Current and expected salary | Class Sensitive. No role and no view shows them. | Works |
| Licences | Session and device | Only the hash of the token. A stolen copy of the database opens no session. | Works |
| Payments | Gateway references | References only. No card or bank data anywhere. | Works |
| Notifications, community | Contact details | Deliveries hold the id of the person, not the address. The support form refuses texts that look like a card number. | Works |
| Gig marketplace | Worker | The company sees the name and the ratings. | Works |
| Analytics | Candidate | `dim_candidate` has a band and a city, no name and no birth date. | Works |

## The key for contact details

| | |
|---|---|
| Where | `talentra_website/.contact_key`, 256 random bits, made once by the upgrade. Not in the database and not in Git. |
| Who uses it | Only the website, at the moment a contact is shown to somebody who may see it, and the upgrade tool |
| If it is lost | The encrypted contacts cannot be read any more. Keep a copy apart from the database backup. |
| If it is stolen together with a backup | The contacts can be read. In production the key belongs in a key service, which also records every use. |
| Changing it | Values start with the version `v1:`. A second version can be added while old values stay readable. **This is prepared, not built.** |

The email address and phone number in `user_account` stay in clear, because people log in with them. Encrypting the disk (`ENCRYPTION='Y'` in InnoDB) would protect them against a stolen disk.

## Threat model

| Threat | Control | Tested |
|---|---|---|
| A recruiter reads or changes jobs of another company | Check in the access layer, trigger on the company, `sp_company_job` | Yes |
| A blocked company still finds the candidate | One rule for every candidate query, triggers on views, downloads, shortlists and outreach | Yes |
| Someone changes the audit trail or a ledger | Triggers refuse UPDATE and DELETE for every user. The website's user has no such right either. | Yes |
| An administrator changes data directly in SQL | Triggers write the change to `audit_event` with the MySQL user name | Yes |
| Guessing passwords | Pause of 15 minutes after repeated wrong passwords, the same answer for unknown accounts, slow hash | Yes, in the website |
| Shared accounts | Device limit checked under a lock, refusals are logged | Yes, 10 logins at the same moment |
| Spending money twice | Wallet row is locked, unique idempotency keys | Yes |
| SQL injection | All values are parameters. The SQL workspace for admins runs one reading statement in a read-only transaction. | Yes |
| A stolen backup | Passwords, sessions, tax numbers and identity numbers are hashes or tokens. Contact details are encrypted. **Names and the login email address and phone number are readable**, so backups must be encrypted. | No |
| Personal data kept too long | `sp_anonymise_user`, `sp_apply_retention` | Yes, on test data |

The match score uses skills, experience, place and pay only. Companies do not see the salary and the cities a candidate wishes for.

## What is not covered

- **A MySQL root user can drop a trigger** and then change the audit trail. The audit trail should also be copied to a system that this user cannot reach.
- `TRUNCATE` does not fire triggers. Only a user with the right to DROP can run it; the website's user cannot.
- The website has no HTTPS and answers on one computer only.
- Data files are not encrypted. InnoDB can do it (`ENCRYPTION='Y'`) with a key service.

## Test results

`results/access_and_rule_test_*.md` lists every test with the answer of MySQL. Run them again with `python docket/tools/docket_tool.py test --database talentra_smoke`.
