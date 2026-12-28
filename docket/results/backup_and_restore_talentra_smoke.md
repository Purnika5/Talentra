# Backup and restore log: talentra_smoke

28 December 2026, 11:13. Windows 11, 12 CPU cores, Intel64 Family 6 Model 154 Stepping 4, GenuineIntel, MySQL 8.0.41, buffer pool 1.88 GB.

| Step | Result |
|---|---|
| Backup (mysqldump, one consistent snapshot, no locks) | 0.0 minutes, 11 MB |
| Restore into an empty database | 0.2 minutes |
| Tables compared | 116, 84,787 rows |
| Tables with a different number of rows | none |
| Result | Pass |

| Objects | Original | Restored |
|---|---|---|
| Triggers | 163 | 163 |
| Views | 10 | 10 |
| Procedures | 6 | 6 |
| Events | 2 | 2 |
| Foreign keys | 162 | 162 |
| Check constraints | 51 | 51 |
