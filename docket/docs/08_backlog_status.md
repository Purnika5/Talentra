# Backlog status: B1 to B82

| Backlogs | What | State | Where |
|---|---|---|---|
| B1 to B3 | Provider, module list, common modules | Done | [01](01_design_decisions.md) |
| B4 to B23 | Profile, Jobs and Applications: entities, relationships, columns, keys | Done; the team's signature is open | [02](02_data_dictionary.md) |
| B24 to B35 | Administration, Organisation, Gig marketplace | Done, with triggers for the audit trail, company and gig windows | [02](02_data_dictionary.md) |
| B36 to B47 | Licences, Sourcing, Subscriptions | Done, with triggers for the device limit, consultants, periods and ledger | [02](02_data_dictionary.md) |
| B48 to B59 | Notifications, Analytics, shared items | Done. The KPIs are our own, because section 8 is missing. | [02](02_data_dictionary.md), [09](09_assumptions_sections_8_10_12.md) |
| B60 to B64 | Seed data at laptop scale | **Partly.** The generator can do it. The data checked here is a small sample. | `talentra_seed_all_tables.py` |
| B65 | Query set with plans | Done on small data | [results](../results/performance_talentra.md) |
| B66 | Seed validation | Done on small data, 0 failures | [results](../results/validation_talentra.md) |
| B67 to B69 | Queries and results for each module | Done on small data, as part of the index and validation reports | [results](../results) |
| B70 | Baseline p50, p95, p99 | **Partly:** measured on the laptop with small data, not yet at 1 million | [07](07_performance_and_scale.md) |
| B71 to B73 | One index for each module, partitioning | Done on small data | [07](07_performance_and_scale.md), [01](01_design_decisions.md) |
| B74 | Projection to full scale | **Partly:** a first estimate. It needs the laptop measurement. | [07](07_performance_and_scale.md) |
| B75 to B78 | Personal data, threat model | Done. Contact details are encrypted with AES-256-GCM. | [06](06_security_design_note.md) |
| B79 | Access and audit tests | Done: 63 of 63, on the laptop | [results](../results/access_and_rule_test_talentra_smoke.md) |
| B80 | Backup and restore | **Partly:** works on the laptop with small data. The allowed time is our assumption (4 hours). | [results](../results/backup_and_restore_talentra_smoke.md) |
| B81 | Security design note | Done | [06](06_security_design_note.md) |
| B82 | Gate 2 sign-off | **Open:** the sheet is ready, the team signs | [10](10_gate2_sign_off.md) |

## Before you submit

1. Ask the organisers for sections 8, 10 and 12, and compare them with [our assumptions](09_assumptions_sections_8_10_12.md).
2. If you can, load the full data once on the laptop, for example overnight, then run `upgrade`, `validate` and `measure` on `talentra`. This closes B60 to B64, B70 and B74.
3. Read the documents and change what you see differently. You have to defend every decision in front of the panel.
4. Fill in and sign the [Gate 2 sheet](10_gate2_sign_off.md).
