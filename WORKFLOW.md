# Talentra project workflow

Last updated: 23 December 2026

## Overview

Talentra is a recruitment platform built around one MySQL 8 database. The database covers candidates, companies, jobs, applications, consultants, gig work, payments and analytics in 98 tables. A Python program fills those tables with made-up data, and a website lets people log in and use them.

The work happens in two stages. In the first stage the database is prepared: the tables are created, the sample data is loaded, and the website gets its own MySQL user. This is done once for each database. In the second stage the website runs. Every click in the browser goes to a Python server, which checks the request, reads or changes the database, and sends the answer back.

```mermaid
flowchart TB
  subgraph prepare["Prepare once, in this order"]
    schema["<b>Schema file (.sql)</b><br/>Creates the 98 empty tables"]
    generator["<b>talentra_seed_all_tables.py</b><br/>Fills the tables with made-up data"]
    setup["<b>setup.py</b><br/>Adds the website user, labels, demo logins"]
    schema --> generator --> setup
  end
  subgraph run["Every click on the website"]
    frontend["<b>Frontend: static folder</b><br/>Draws pages and forms in the browser"]
    server["<b>server.py</b><br/>Checks who is asking and what they may do"]
    backend["<b>Backend: talentra_web folder</b><br/>Applies the rules and runs the SQL"]
    frontend <--> server <--> backend
  end
  mysql[("<b>MySQL 8 database</b><br/>98 tables")]
  setup --> mysql
  backend <--> mysql
```

The frontend never talks to MySQL directly. It only sends requests to `server.py`, so every rule is checked in the backend even if someone changes the page in their browser.

The website uses plain HTML, CSS and JavaScript in front and Python's own web server behind. The only package to install is `mysql-connector-python`, which lets Python talk to MySQL.

## Database and sample data

The database comes first, because the website has nothing to show until the tables exist and hold data. The schema files, the generator and the run steps are in the main folder of this repository.

### The schema files

A schema file is a list of SQL commands that creates the tables, their keys and their constraints. `talentra_mysql8_schema.sql` creates the full database, called `talentra`. `talentra_smoke_schema.sql` creates the same 98 tables in a separate test database, called `talentra_smoke`. The test database makes it possible to try everything on a small amount of data without touching the full one.

Both files are run in MySQL Workbench as the root user. They also add a few starting values, such as the nine roles, three countries and three languages.

| Table group | Tables | What it holds |
| --- | --- | --- |
| Master data | 11 | Cities, skills, job roles, languages, translated labels |
| Identity, access and organisations | 15 | Accounts, passwords, roles, permissions, companies, audit trail |
| Candidate profile | 12 | Education, experience, skills, resumes, assessments |
| Jobs and applications | 11 | Jobs, screening questions, applications, interviews, offers |
| Blocking, sourcing and consultants | 5 | Block lists, consultant requests, bulk messages |
| Gig marketplace | 9 | Gig profiles, requests, assignments, ratings |
| Licences, devices and sessions | 7 | Plans, seats, registered devices, logins |
| Subscriptions, payments and wallet | 9 | Payments, invoices, wallet entries, profile views and downloads |
| Notifications, community and support | 9 | Notifications, job alerts, support tickets, FAQs |
| External references | 4 | Links to outside systems and company ratings |
| Analytics | 6 | Star schema: four dimension tables and two fact tables |

### The data generator

`talentra_seed_all_tables.py` fills all 98 tables. It works from parent tables to child tables, so a job application is only added after its candidate and its job exist. MySQL's foreign key checks stay on the whole time, which means a wrong link would stop the program instead of being stored.

The `--scale` option sets the amount of data. A scale of 0.001 gives a small test of about 70,000 rows. A scale of 1.0 gives the full set of about 66 million rows, with 1 million candidate profiles, 100,000 jobs and 5 million applications.

Three more options make the run safe. `--preflight-only` checks the connection and the tables without adding anything. `--resume` continues a run that was stopped. `--verify` counts the rows and checks that the data follows the rules.

The generator logs in as the MySQL user `talentra_seed`, which can read and add rows but cannot change or delete them.

### Supporting files

`RUN_STEPS.md` gives the commands for this stage in order, for Windows. `requirements.txt` names the Python package that the generator needs.

## Setting up and starting the website

The website is in the `talentra_website` folder. It needs one setup for each database, and after that a single command starts it.

### One-time setup

`setup_website.bat` is the file to run on Windows. It finds Python, installs the MySQL package if it is missing, and then starts `setup.py`, which does the actual work. `setup.py` logs in to MySQL as root and does four things:

1. It creates a MySQL user called `talentra_app` for the website. This user only gets the rights that the website needs. For example, it can add rows to the audit trail and the wallet ledger, but it can never change or delete them.
2. It copies the English, Hindi and Telugu labels from `words.py` into the table `ui_translation`.
3. It picks a suitable sample account for each kind of user, gives it a demo password, and prints the list.
4. If the person agrees, it moves old closing dates of open sample jobs and gigs into the future, so that people can apply for them.

The demo account names are saved in a small file called `.demo.json`, so the login page can offer them. No password is saved in a file.

### Starting the site

`start_website.bat` is used every time. It finds Python in the same way and starts `server.py`, which asks for the password of `talentra_app`, connects to MySQL and opens the site in the browser. The site runs for as long as the black window stays open.

### Other files in the folder

`requirements.txt` names the one Python package that the site needs. `README.md` holds the setup steps, a table of error messages with their fixes, and the rights of each role. `.gitignore` keeps files that belong to one computer out of GitHub.

## Frontend

The frontend is everything in the `static` folder. These files are sent to the browser and run there. Their job is to show pages, collect what the person types, and pass it to the backend.

The site is a single page. The browser loads `index.html` once, and JavaScript then changes the content as the person moves around. The part of the address after `#` says which screen to show. For example, `#jobs` shows the job search and `#wallet` shows the wallet.

### index.html

This is the frame of the site. It holds the top bar, the menu area, the search box, an empty main area and the footer. It loads the style sheet and then the five JavaScript files in a fixed order: `ui.js`, `insight.js`, `pages.js`, `studio.js` and `app.js`. The order matters, because the later files use functions from the earlier ones.

### style.css

This file controls the look of the whole site: colours, text sizes, spacing, tables, forms and buttons. The main colours are listed once at the top, so changing them there changes every page.

### ui.js

This file holds the shared building blocks. It has functions that make forms, tables, bar lists, buttons and pop-up windows, and functions that write money and dates the Indian way. The other JavaScript files use these instead of building their own.

Its most important function is `api()`. Every request to the backend goes through it. It sends the request to an address that starts with `/api/`, reads the answer, and turns an error into a clear message. When the backend says that one field is wrong, the form shows the message under that field.

`ui.js` also adds database values to the page as plain text, never as HTML. This stops harmful code in a name or a job description from running in the browser.

### pages.js

This is the largest frontend file, and it holds most of the screens. Each screen is one function. The candidate has functions for the profile, resume, applications and alerts. The company has functions for posting a job, viewing applicants and finding candidates. Gig work, the wallet, notifications, login, registration and the admin pages are here too.

### insight.js

This file draws the screens that are mainly about numbers. It compares a person with the average of similar people, and it draws the platform page for admins. It also contains the job search box and the three other smart tools: Recruiter Check, Salary Guide and Scam Shield.

### app.js

This file ties the frontend together. It decides which menu items each role sees, reads the address to choose the screen, runs the search box in the top bar, and switches the language. When the site opens, it asks the backend for the fixed lists and for who is logged in, and then it shows the first page.

Hiding a menu item only keeps the screen tidy. The real permission check happens in the backend.

### logo.svg and fonts

`logo.svg` is the logo in the top bar and on the browser tab. The `fonts` folder holds the Inter Tight font and its licence, so the site looks the same without an internet connection.

## Backend

The backend is `server.py` and the Python files in the `talentra_web` folder. It receives requests from the frontend, applies the rules, and reads or changes the database. One file handles the traffic, three files hold shared work, and the rest each cover one area of the platform.

### server.py

Every request arrives here. A request for a page file, such as `style.css`, is answered from the `static` folder. A request that starts with `/api/` goes through a series of checks:

1. The server looks up the login cookie to find out who is asking.
2. It finds the function that belongs to the address.
3. It checks whether the person's role has the needed permission. The permissions are read from the tables `role_permission` and `permission`. A refusal is written to the audit trail.
4. It runs the function and sends the result back as JSON, a simple text format for data.

The server only accepts requests from its own pages on the same computer.

### Shared files

**`db.py`** is the only file that connects to MySQL. It keeps a small set of connections ready. Pages read through read-only connections, and every change runs inside a transaction, so either all the steps of an action are saved or none are. It also writes the audit entries.

**`core.py`** holds the common rules. It connects each address to its function and its permission. It also checks form values such as dates, amounts, email addresses and phone numbers. Sending a notification and taking money from a wallet are here too, because several areas need them.

**`words.py`** is the list of labels in English, Hindi and Telugu. `setup.py` copies the list into the database, and the site reads it from there. A label without a translation is shown in English.

**`__init__.py`** marks the folder as a Python package, so that the other files can be imported.

### Accounts and administration

**`auth.py`** covers registration, login, logout, devices and passwords. It stores passwords as scrypt hashes, which cannot be turned back into the password. After five wrong passwords the account is locked for 15 minutes. It also enforces the device limit of the company's plan, and lets an account admin add or remove recruiters.

**`admin.py`** is for admins. They verify or suspend companies, suspend users, answer support tickets, read the audit trail and switch entries in the fixed lists on or off.

**`common.py`** covers what most users share: notifications, support tickets, frequently asked questions and the wallet. Adding money to the wallet is a test payment, with no real gateway behind it.

### Candidates and jobs

**`candidate.py`** works on the candidate's own data: profile, education, experience, skills, resume versions, self-assessment and the block list. It also works out how complete the profile is.

**`jobs.py`** covers jobs from the candidate's side: the eight job categories, search, job details, applying, following or withdrawing an application, answering an offer, and job alerts. It also provides the public company page.

### Companies, consultants and colleges

**`company.py`** is the employer's side. Companies create, publish, pause and close jobs here. They move applicants through the steps from applied to joined, and answer requests from consultants. Each function first checks that the job belongs to the person's own company.

**`people.py`** lets recruiters, employers and consultants search for candidates, download a profile and send a message. Employers and recruiters can also add someone to a shortlist. The privacy rules are kept here in one place. Private profiles stay out of search, and a candidate who has blocked a person or company cannot be seen by them.

**`consultant.py`** lets consultants ask a company for permission to find people for a job, and then propose candidates. This only works for jobs that the company has opened to consultants.

**`campus.py`** shows placement officers the students of their own college, and no one else.

### Gig work

**`gigs.py`** covers both sides of gig work. Workers keep a gig profile with services, rates and available times, and apply for gigs. Companies post gigs, choose a worker, finish the work and give a rating. Before a worker is accepted, the file checks that they are not already booked for the same time.

### Numbers and smart tools

**`insight.py`** receives the requests for the numbers pages and smart tools, and makes sure that people open only their own numbers. It passes the work to the next three files.

**`profiles.py`** collects the figures for one candidate, recruiter, company, consultant, gig worker or college.

**`studio.py`** is the backend of the Data studio for admins: the KPIs, the read-only SQL workspace, the table explorer, the 3D schema, the hiring simulator and the performance page. Its pages are in `static/studio.js`.

**`averages.py`** works out the averages that those figures are compared with. This reads millions of rows, so it runs in the background and saves the result in a `.cache` folder. It starts again only when the amount of data has clearly changed.

**`match.py`** works out how well a candidate and a job fit, from 0 to 100, with the reasons. `jobs.py` uses it for candidates and `company.py` for companies.

**`tools.py`** holds the logic of the smart tools: understanding a job search typed in everyday words, checking a recruiter's phone number, showing usual salaries, and scoring a message for signs of a scam. These tools use fixed rules and SQL, not AI.

## How the frontend and backend work together

Every action follows the same path: a screen in the frontend, `api()` in `ui.js`, `server.py`, one backend file, and then MySQL. The table shows which files and tables are behind the main screens.

| Screen | Used by | Frontend | Backend | Main tables |
| --- | --- | --- | --- | --- |
| Register and log in | Everyone | `pages.js` | `auth.py` | `user_account`, `credential`, `user_session` |
| Job search | Everyone | `insight.js` | `jobs.py`, `tools.py` | `job_requirement`, `job_skill` |
| Job details and apply | Candidate | `pages.js` | `jobs.py` | `job_application`, `application_status_history` |
| My profile and resume | Candidate | `pages.js` | `candidate.py` | `candidate_profile`, `resume_version` |
| Our jobs and applicants | Employer, recruiter | `pages.js` | `company.py` | `job_requirement`, `interview`, `job_offer` |
| Find candidates | Employer, recruiter, consultant | `pages.js` | `people.py` | `candidate_profile`, `profile_download_history` |
| My requests | Consultant | `pages.js` | `consultant.py` | `sourcing_request`, `sourcing_shortlist` |
| Students | Placement officer | `pages.js` | `campus.py` | `candidate_education` |
| Gigs | Gig worker, employer | `pages.js` | `gigs.py` | `gig_request`, `gig_assignment` |
| Wallet | Employer, recruiter, consultant | `pages.js` | `common.py` | `wallet`, `wallet_ledger`, `invoice` |
| Companies, users, audit trail | Admin | `pages.js` | `admin.py` | `organisation`, `audit_event` |
| Numbers and platform | Logged-in users; platform for admins | `insight.js` | `insight.py`, `profiles.py`, `averages.py` | Many tables, read only |
| Data studio | Admins | `studio.js` | `studio.py`, `averages.py`, `db.py` | All tables, read only |
| Smart tools | Everyone except admins | `insight.js` | `insight.py`, `tools.py` | `recruiter_mapping`, `job_requirement` |

### Example 1: logging in

The person types an email address and password on the login screen in `pages.js`. `ui.js` sends them to `/api/login`, and `server.py` passes them to `auth.py`.

`auth.py` compares the password with the stored hash and counts how many devices are already logged in. If the plan allows one more, it adds a row to `user_session` and the server sends a login cookie to the browser. If the limit is reached, the screen offers to end the oldest login. Successful and failed attempts are both saved in `login_attempt`.

`app.js` then asks the backend who is logged in and draws the menu for that role.

### Example 2: a company posts a job

The employer fills in the job form in `pages.js`, including skills and screening questions. The form goes to `/api/job-post`, and `server.py` checks that the person has the right to post jobs.

`company.py` checks each value and saves the job as a draft in `job_requirement`. If the employer chose to publish it, the file also checks that the company is verified. It then takes ₹100 from the wallet, a price set in `core.py`, and opens the job. Finally, candidates with a matching job alert get a notification, up to 200 people for each job.

If any step fails, such as too little money in the wallet, nothing is saved and the form shows the reason.

### Example 3: a candidate applies

The candidate opens the job, answers the screening questions and clicks **Apply now**. `ui.js` sends the answers to `/api/apply`, and `server.py` checks the login and the permission.

`jobs.py` then checks that the job is still open, that the candidate has not applied before, that they have a resume, and that the required questions are answered. If all is well, `db.py` saves everything in one transaction:

- the application in `job_application`, with the current resume attached
- the first step in `application_status_history`
- the answers in `candidate_job_activity`
- an entry in `audit_event`
- a notification for the person who posted the job

The candidate can now follow the application under **My applications**. When the company moves it to the next step, `company.py` updates the same records and notifies the candidate.

## Current status and limits

The database structure, the data generator and the website are built. The generator completed a full run of 66 million rows on a Linux test computer in 48 minutes, and all its data checks passed. The website was tested on Linux with MySQL 8.0.39, on smaller amounts of data. The new setup file, `setup_website.bat`, has not yet been confirmed on Windows.

Some parts are left out on purpose or still open:

- The website runs on one computer only. It has no HTTPS, so it should not be put on the internet as it is.
- Payments are test payments, and email addresses and phone numbers are not confirmed with a code.
- Daily and weekly job alerts arrive at once, like instant ones.
- Community posts and referrals have tables but no pages.
- The Hindi and Telugu labels cover the main buttons and forms. A native speaker should check them.
- Before `UPGRADE_DATABASE.bat` has run, the device limit and the gig booking check are enforced by the website only. Afterwards MySQL enforces them as well.
- The design documents, the query set, the speed tests and the backup test that the hackathon docket asks for are in the `docket` folder. `docket/docs/08_backlog_status.md` lists what is still open.
