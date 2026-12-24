# Backup and restore log: talentra_smoke

24 December 2026, 12:55. Test server (cloud): 2 CPU cores, Intel Xeon 2.1 GHz, 8 GB RAM.

| Step | Result |
|---|---|
| Backup (mysqldump, one consistent snapshot, no locks) | 0.0 minutes, 11 MB |
| Restore into an empty database | 0.1 minutes |
| Tables compared | 114, 80,780 rows |
| Tables with a different number of rows | none |
| Result | Pass |

| Objects | Original | Restored |
|---|---|---|
| Triggers | 159 | 159 |
| Views | 10 | 10 |
| Procedures | 6 | 6 |
| Events | 2 | 2 |
| Foreign keys | 159 | 159 |
| Check constraints | 51 | 51 |
