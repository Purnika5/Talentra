# Docket deliverables

What the Talentra hackathon docket asks for, and where it is.

| Document | Docket |
|---|---|
| [01 Design and justification](docs/01_design_decisions.md) | Provider, modules, gig decision, privileges, retention, partitioning, deviations |
| [02 Data dictionary](docs/02_data_dictionary.md) | Entities, relationships, columns, keys and constraints for every module |
| [03 Rule compliance](docs/03_rule_compliance.md) | The table of section 5, coverage of section 4, gap register |
| [04 Integration boundaries](docs/04_integration_boundaries.md) | The table of section 6, legacy sync rules |
| [05 Competitor benchmark](docs/05_competitor_benchmark.md) | Naukri, Monster, LinkedIn |
| [06 Security design note](docs/06_security_design_note.md) | Personal data, threat model, tests |
| [07 Performance and full scale](docs/07_performance_and_scale.md) | Query set, index justification, extrapolation |
| [08 Backlog status](docs/08_backlog_status.md) | B1 to B82: done, partly done, open |
| [09 Assumptions](docs/09_assumptions_sections_8_10_12.md) | Our stand-in for the missing sections 8, 10 and 12 |
| [10 Gate 2 sign-off](docs/10_gate2_sign_off.md) | Checklist and signatures (B82), not signed |
| [results/](results) | Reports written by the tools |

## Run it yourself

`UPGRADE_DATABASE.bat` in the project folder upgrades the test database. For the rest, open a terminal in `docket\tools`. Every command asks for the MySQL root password.

```
python docket_tool.py upgrade  --database talentra
python docket_tool.py test     --database talentra
python docket_tool.py validate --database talentra
python docket_tool.py measure  --database talentra
python docket_tool.py backup   --database talentra --file D:\talentra_backup.sql
python make_dictionary.py      --database talentra
```

- `upgrade` also encrypts the contact details and makes the key `talentra_website/.contact_key`. Keep a copy of that file.
- `test` undoes everything it tries.
- `backup` needs free disk space for the backup file and a second copy of the database. It removes both afterwards, unless you add `--keep`.
- The order is: schema, generator, `upgrade`, then the website.
