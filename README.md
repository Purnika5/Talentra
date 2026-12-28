# Talentra

A MySQL 8 database for a job search and staffing platform, with a website on top. Made for the Talentra Database Design Hackathon.

**Website: https://purnika5.github.io/Talentra/demo/**

**[Project page](https://purnika5.github.io/Talentra/)** · **[Documentation](#documentation)**

[![Overview page of the data studio](docs/images/overview.png)](https://purnika5.github.io/Talentra/demo/)

All people, companies and numbers are synthetic. The online demo works like the real website: search, log in as nine roles, apply, post jobs and run SQL. It runs in your own browser on sample data, and your changes stay in your tab. The full version with MySQL runs on your own computer.

## What it does

- **Hiring pipeline:** profiles, jobs, screening questions, applications, interviews, offers, with the full history of every step
- **Gig marketplace:** a separate subsystem with time windows, prices, bookings and ratings
- **Nine roles:** guest, candidate, employer, recruiter, consultant, placement officer, account admin, admin, super admin
- **Match score:** how well a candidate and a job fit, with the reasons, for candidates and companies
- **Applicant board:** drag a person from step to step
- **Data studio for admins:** 24 KPIs, trends of the last 12 months, read-only SQL workspace, table explorer, 3D schema, hiring simulator, query timings
- **Money:** subscriptions, payments and a wallet ledger that only grows
- **Light and dark:** a dark mode for every page
- **Three languages:** status codes and labels in English, Hindi and Telugu

| Stakeholder KPIs | 3D schema |
|---|---|
| ![KPIs](docs/images/kpis.png) | ![3D schema](docs/images/schema.png) |

## In numbers

| | |
|---|---|
| Tables | 116, in 11 modules and an optional one |
| Foreign keys | 162 |
| Check constraints | 51 |
| Triggers | 163 |
| Automated rule tests | 67, all passed |

MySQL itself refuses to change a log or ledger, to book a gig worker twice, to exceed a device limit, to overdraw a wallet, or to show a candidate to a company the candidate blocked. Candidate contact details are encrypted with AES-256.

## Run it on your computer

You need Windows, [Python 3](https://www.python.org/downloads/) and MySQL Server 8.0.16 or later with MySQL Workbench. This is the small version with about 70,000 rows; it takes a few minutes.

**1. Get the project**

```
git clone https://github.com/Purnika5/Talentra.git
cd Talentra
python -m pip install mysql-connector-python cryptography
```

**2. Create the user for the data generator.** In MySQL Workbench, as root, with a password of your own:

```sql
CREATE USER 'talentra_seed'@'localhost' IDENTIFIED BY '<your password>';
```

**3. Create the tables.** In Workbench, open `talentra_smoke_schema.sql` and execute all of it.

**4. Fill them**

```
python talentra_seed_all_tables.py --user talentra_seed --database talentra_smoke --scale 0.001
```

**5. Add the rules and the encryption.** It asks for the MySQL root password and ends with `67 passed, 0 failed`.

```
.\UPGRADE_DATABASE.bat
```

**6. Prepare the website, once.** Choose a password for the MySQL user `talentra_app`. Keep the list of demo accounts that it prints.

```
.\talentra_website\setup_website.bat talentra_smoke
```

**7. Start it**

```
.\START_TALENTRA.bat
```

Your browser opens the site by itself. Choose a demo account; the setup window shows the password. To see the project without installing anything, open https://purnika5.github.io/Talentra/demo/.

> The upgrade makes the file `talentra_website/.contact_key`. Keep a copy: without it nobody can read the encrypted contacts. Git ignores it on purpose. Never publish it.

Larger data and the full 66 million rows: [RUN_STEPS.md](RUN_STEPS.md). Problems: [website guide](talentra_website/README.md#if-something-goes-wrong).

## Documentation

| Document | What is in it |
|---|---|
| **[Project page and demo](https://purnika5.github.io/Talentra/)** | The quickest way to see the project |
| [How everything works](WORKFLOW.md) | Every file, frontend and backend |
| [Website guide](talentra_website/README.md) | Setup, roles, data studio |
| [Data generator](RUN_STEPS.md) | Steps and volumes |
| [Design decisions](docket/docs/01_design_decisions.md) | Database choice, gigs, privileges, retention, deviations |
| [Data dictionary](docket/docs/02_data_dictionary.md) | Every table, column, key and rule, with diagrams |
| [Rule compliance](docket/docs/03_rule_compliance.md) | Data standards and coverage |
| [Integration boundaries](docket/docs/04_integration_boundaries.md) | Ownership, failures, duplicates |
| [Competitor benchmark](docket/docs/05_competitor_benchmark.md) | Naukri, Monster, LinkedIn |
| [Security design note](docket/docs/06_security_design_note.md) | Personal data, threat model, encryption |
| [Performance and scale](docket/docs/07_performance_and_scale.md) | Measurements and estimate |
| [Backlog status](docket/docs/08_backlog_status.md) | What is done and what is open |
| [Online demo](demo_tools/README.md) | How the demo works without a server, and what is different |
| [Test results](docket/results) | Written by the tools |

## Project structure

```
Talentra
├── talentra_mysql8_schema.sql      98 base tables, database talentra
├── talentra_smoke_schema.sql       the same for the small database talentra_smoke
├── talentra_seed_all_tables.py     data generator
├── UPGRADE_DATABASE.bat            adds 16 tables, the rules and the encryption
├── START_TALENTRA.bat              starts the website
├── talentra_website/               Python server and pages, no framework
├── docket/                         upgrade SQL, tools, documents, test results
└── docs/                           project page and online demo (GitHub Pages)
```

**Built with** MySQL 8, Python (standard library, mysql-connector, cryptography), and plain HTML, CSS and JavaScript.

## Limits

- The website is made for one computer. It has no HTTPS and must not be put on the internet as it is.
- Performance was measured on small data (up to 10,000 candidates). The full size of 1 million candidates was not measured yet.
- Payments are test payments. Email addresses and phone numbers are not confirmed.
- The Hindi and Telugu texts were not checked by a native speaker.

 

Font: [Inter Tight](talentra_website/static/fonts/OFL-LICENSE.txt), SIL Open Font Licence.
