# Talentra website

A website on top of the `talentra` MySQL database. It runs on your own computer only. People log in, and each role gets its own pages and rights.

## First time: set it up (Windows)

Load the sample data first (`RUN_STEPS.md`) and wait until the generator has finished.

1. Make sure MySQL is running: press the Windows key, type `services.msc`, and check that **MySQL80** says *Running*.
2. Open Command Prompt and run this, with the path of this folder on your computer. Leave out `talentra_smoke` to use the full database `talentra`.

   ```
   cd /d D:\talencia_internship\talentra_website
   setup_website.bat talentra_smoke
   ```

3. Type the MySQL **root** password and press Enter. The letters stay invisible while you type; that is normal.
4. Choose a password for the new MySQL user `talentra_app`, and type it twice. The website uses this user, never root.
5. Answer `y` when it asks about new dates. Nearly all open sample jobs are past their closing date, and nobody can apply for those.
6. Keep the list of demo accounts that it prints. Their password is `TalentraDemo2026`.

Run the setup once for each database. You can run it again at any time, for example to choose another password.

## Every time: start it

```
start_website.bat talentra_smoke
```

Type the `talentra_app` password. The browser opens **http://127.0.0.1:8000**. Click **Log in**, then one of the demo accounts. Keep the black window open while you use the site.

## If something goes wrong

| Message | What to do |
|---|---|
| wrong user name or password (1045) | Run `setup_website.bat` first, or type the `talentra_app` password again. |
| no access to that database (1044) | Run `setup_website.bat` with the name of that database. |
| database does not exist (1049) | Load the schema file in MySQL Workbench first. |
| MySQL is not running (2003) | Start **MySQL80** in `services.msc`. |
| The database has no data yet | Run the data generator (`RUN_STEPS.md`). |
| Port 8000 is already in use | Close the other black window. |

## Who can do what

The rights come from the tables `role_permission` and `permission`.

| Role | Can do |
|---|---|
| Guest | Look at jobs, gigs and companies, use the smart tools |
| Candidate | Profile, resume versions, self-assessment, apply, follow and withdraw applications, answer offers, saved jobs, job alerts, block people and companies |
| Gig worker | A separate profile with services, rates and times, apply for gigs |
| Employer, Account Admin | Post jobs with questions, move applicants from applied to joined, find candidates, shortlist, write to many, answer consultants, post gigs, team and seats, wallet |
| Recruiter | The same for the jobs of the own company, without team, recharge and consultant requests |
| Consultant | Ask to source for jobs that are open to consultants, propose candidates |
| Placement Officer | See and write to the students of the own college, college numbers |
| Admin, Super Admin | Verify companies, suspend users, tickets, audit trail, fixed lists, all numbers |

## How the docket's rules are kept

| Rule | How |
|---|---|
| Rights are not only hidden buttons | `server.py` checks the permission before each function, and each function checks that the record belongs to the person. Refusals are logged. |
| Device limit | Counted at login with the user's row locked. A refused login goes to `login_attempt` and `audit_event`. |
| Logs and ledgers only grow | The MySQL user `talentra_app` has no right to change or delete rows in them. |
| Passwords and tax numbers | Passwords are stored as scrypt hashes, tax numbers as keyed tokens. Card and bank details are never asked for. |
| Blocked means invisible | The privacy rules are in one place, `talentra_web/people.py`, and every candidate query uses them. |
| No made-up values | A salary that is not disclosed is `NULL` and shown as "Not disclosed". Times are stored in UTC. |
| Languages | Labels come from `ui_translation`. A missing label is shown in English. |

## Job categories

The schema has no column for the eight categories, so they follow from the job itself. The rules are at the top of `talentra_web/jobs.py`. One job can be in several categories, for example permanent and remote. Gig and project work has its own tables.

## Files

| File | What it does |
|---|---|
| `setup.py` | The one-time setup |
| `server.py` | The web server, cookies and the permission check |
| `talentra_web/auth.py` | Registration, login, devices, team |
| `talentra_web/candidate.py`, `jobs.py`, `company.py`, `people.py`, `consultant.py`, `gigs.py`, `campus.py`, `common.py`, `admin.py` | One file for each area |
| `talentra_web/core.py`, `db.py` | Form rules, wallet, notifications, transactions |
| `talentra_web/words.py` | Hindi and Telugu labels |
| `talentra_web/profiles.py`, `averages.py`, `tools.py` | The numbers pages and the smart tools |
| `static/` | The pages. The colours are at the top of `style.css`. |

## Limits

- It answers only on this computer and has no HTTPS. Do not put it on the internet as it is.
- Email addresses and phone numbers are not confirmed with a code, messages stay inside the site, and wallet payments are test payments.
- Daily and weekly job alerts arrive at once, like instant ones.
- There is no page for community posts and referrals.
- The Hindi and Telugu labels cover the main buttons and forms, not every sentence. A native speaker should check them.
- Do not run the generator with `--resume` on a database that the website has written to.
- The smart tools use fixed rules, not AI.
