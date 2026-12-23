# Talentra database

MySQL 8 database for the Talentra Database Design Hackathon: a 98-table schema and a generator that fills it with synthetic data. No real people's data is used.

| File | What it is |
|---|---|
| `talentra_mysql8_schema.sql` | Creates the `talentra` database with its 98 tables |
| `talentra_seed_all_tables.py` | Fills all 98 tables, about 66 million rows at `--scale 1.0` |
| `talentra_smoke_schema.sql` | Creates a separate `talentra_smoke` database for a small test run |
| `RUN_STEPS.md` | Detailed steps for Windows, data volumes and known limits |
| `WORKFLOW.md` | How the whole project works: every file, and its use in the frontend and backend |
| `talentra_website/` | A website with login and pages for each role |

## Quick start

You need MySQL 8.0 and Python 3. The full run needs about 35 GB free on the drive that holds MySQL's data.

1. Install the MySQL library:

   ```
   python -m pip install -r requirements.txt
   ```

2. As the MySQL root user, create the seed user with your own password:

   ```sql
   CREATE USER 'talentra_seed'@'localhost' IDENTIFIED BY '<your password>';
   GRANT SELECT, INSERT ON talentra.* TO 'talentra_seed'@'localhost';
   ```

3. As root, run `talentra_smoke_schema.sql`, then do a small test (about 70,000 rows):

   ```
   python talentra_seed_all_tables.py --user talentra_seed --database talentra_smoke --scale 0.001
   ```

4. As root, run `talentra_mysql8_schema.sql`, then do the full run:

   ```
   python talentra_seed_all_tables.py --user talentra_seed --database talentra --scale 1.0
   ```

If a run stops, repeat the same command with `--resume`. Use `--verify` to run the integrity checks without inserting anything.

The script asks for the password at a hidden prompt, or reads it from the `TALENTRA_DB_PASSWORD` environment variable. Do not commit passwords.

## Website

After the data is loaded, run `setup_website.bat` in the `talentra_website` folder once, then `start_website.bat`. The site opens at http://127.0.0.1:8000, with a login and pages for each role. See `talentra_website/README.md` for the steps.
