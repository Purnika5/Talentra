# Talentra website

A website on top of the `talentra` MySQL database. It runs on your own computer and only reads the data.

## Start it (Windows)

1. Make sure MySQL is running (press the Windows key, type `services.msc`, and check that **MySQL80** says *Running*).
2. Double-click **`start_website.bat`** in this folder.
3. Type the password of the MySQL user `talentra_seed` and press Enter. The letters stay invisible while you type; that is normal.
4. Your browser opens **http://127.0.0.1:8000**. Keep the black window open while you use the site. Press Ctrl+C in it to stop.

To use the small test database instead, open Command Prompt and run this, with the path of this folder on your computer:

```
cd /d D:\talencia_internship\talentra_website
start_website.bat talentra_smoke
```

The first start works out the averages in the background. That can take a few minutes on the full database, and the pages fill in by themselves. After that they are saved in `.cache` and reused until the data changes. To force it again, run `server.py` with `--refresh`.

## If something goes wrong

| Message | What to do |
|---|---|
| wrong user name or password (1045) | Type the `talentra_seed` password again, not the root password. |
| database does not exist (1049) | Load the schema file in MySQL Workbench first. |
| MySQL is not running (2003) | Start **MySQL80** in `services.msc`. |
| The database is empty | Run the data generator (`RUN_STEPS.md`). |
| Port 8000 is already in use | Close the other black window. |

## Pages

| Page | What it shows |
|---|---|
| Candidate, Gig worker, Recruiter, Employer, Consultant, College | Six numbers next to the average of similar users, then the details |
| Account | Logins, devices, plan, wallet and consent of one account |
| Platform | How far applications get, applications by month, jobs, gigs, stopped logins |
| Smart tools | Easy Job Search, Recruiter Check, Salary Guide, Scam Shield |

The search box finds people and companies by name. Private candidate profiles are never shown, and neither are email addresses.

## Files

| File | What it does |
|---|---|
| `server.py` | The web server and the list of `/api/...` addresses |
| `talentra_web/db.py` | Read-only MySQL connections |
| `talentra_web/profiles.py` | The SQL for each page and for the search box |
| `talentra_web/averages.py` | The averages and the Platform numbers |
| `talentra_web/tools.py` | The four smart tools |
| `static/` | The pages: `index.html`, `style.css`, `app.js`. The colours are at the top of `style.css`. |

## Limits

- There is no login. Anyone at this computer can open every page, so do not put the site on the internet as it is.
- It does not write to the database: no applying for jobs, posting or editing.
- Easy Job Search and Scam Shield use fixed rules, not AI.
