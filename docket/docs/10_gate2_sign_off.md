# Gate 2 sign-off (B82)

**Not signed.** The evidence below is ready. Each member checks it, fills in the last two columns, and signs. Nobody can sign for someone else.

## Checklist

| What Gate 2 asks for | Evidence | State | Checked by | Yes / No |
|---|---|---|---|---|
| Seeded database | [validation, 1,000 candidates](../results/validation_talentra_smoke.md), [10,000 candidates](../results/validation_talentra.md): 0 failures | Complete on small data. Required size not loaded. | | |
| Query set | [report with text and plans](../results/performance_talentra.md), 12 queries | Complete on small data | | |
| Performance evidence | [07](07_performance_and_scale.md) | Partly: measured on the laptop, with small data | | |
| Backup and restore | [log](../results/backup_and_restore_talentra_smoke.md): Pass | Works on the laptop. The real time limit (section 10) is missing. | | |
| Security note | [06](06_security_design_note.md), [63 of 63 tests](../results/access_and_rule_test_talentra_smoke.md) | Complete | | |
| Rule compliance | [03](03_rule_compliance.md) | Complete, with 10 recorded deviations | | |
| Assumptions for sections 8, 10, 12 | [09](09_assumptions_sections_8_10_12.md) | Confirm them, or replace them with the real pages | | |

## Open points the team accepts by signing

1. The data is smaller than section 6 requires.
2. Sections 8, 10 and 12 are our own assumptions.
3. The key for contact details is a file on the computer, not a key service.
4. The retention event is switched off until the periods are agreed.
5. The Hindi and Telugu labels were not checked by a native speaker.

## Decision

- [ ] Passed
- [ ] Passed with the open points above
- [ ] Not passed

## Signatures

| Role | Modules | Name | Signature | Date |
|---|---|---|---|---|
| Member A | Administration; Licences and devices | Purnika Naga Durga Jyothi | | |
| Member B | Organisation; Sourcing | Purnika Naga Durga Jyothi | | |
| Member C | Gig marketplace; Subscriptions and payments | Purnika Naga Durga Jyothi | | |

This team has one member, so the same name stands in every row. The docket plans teams of 3 to 5; the organisers have to be told.
