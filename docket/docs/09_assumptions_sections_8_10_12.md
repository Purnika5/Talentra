# Our assumptions for the missing sections 8, 10 and 12

> **These are not the organisers' pages.** The docket we received ends after section 7, but refers to sections 8 (KPIs), 10 (performance method and recovery time) and 12 (scale). We asked ourselves what they most likely contain, and wrote down what we work with until we receive them. If the real sections say something else, they win and this document changes.

| Section | What the docket says about it | Status |
|---|---|---|
| 8 | "aggregates for the KPIs in Section 8" (section 7, B49) | Assumed below |
| 10 | "hardware, dataset size, query text, number of runs, p50, p95, p99" (B70) and "the RTO in Section 10" (B80) | The method is known from B70. The time limits are assumed. |
| 12 | "loading the full 10 million profiles on a laptop (see Section 12)" is out of scope (section 1) | Assumed below |

## Section 8: KPIs

One set for each kind of stakeholder. Every KPI has one definition and one SQL statement (`talentra_web/studio.py`, page *Stakeholder KPIs*). There are no targets, because only the business can set them. The values come from the small sample data and say nothing about a real market.

| Stakeholder | KPI | Definition | Value in the sample |
|---|---|---|---|
| Candidates | Profile completeness | Average completion score of the profiles that are not deleted. | 67.0% |
| Candidates | Applications that reach the shortlist | Applications that were ever shortlisted, out of all applications. | 30.0% |
| Candidates | Wait for the first answer | Average time from applying until the company first moves the application. | 4.5 days |
| Candidates | Applications withdrawn | Applications that the candidate took back. | 5.0% |
| Employers and recruiters | Applications for each job | All applications divided by the jobs that are not drafts. | 51 |
| Employers and recruiters | Time to hire | Average time from applying to joining. | 20.3 days |
| Employers and recruiters | Offers accepted | Accepted offers, out of the offers that were accepted, declined or expired. Open offers are left out. | 68.0% |
| Employers and recruiters | Interviews missed | Candidates who did not come, out of the interviews that were due. | 3.2% |
| Employers and recruiters | Jobs filled | Jobs with the status filled, out of the jobs that are not drafts. | 12.2% |
| Consultants | Requests accepted | Sourcing requests that were accepted, out of all requests. | 60.0% |
| Consultants | Proposed people taken | Proposed candidates that the company accepted, out of the ones it answered. | 46.3% |
| Consultants | Hires from consultants | Applications that came through a consultant and ended with a new job. | 2.6% |
| Gig marketplace | Gigs that found a worker | Gig requests with an accepted worker, out of all requests. | 57.1% |
| Gig marketplace | Gig work finished | Assignments that are completed, out of all assignments. | 62.5% |
| Gig marketplace | Rating of gig workers | Average of all ratings. | 3.5 of 5 |
| Colleges | Campus applications | Applications that came through a campus drive. | 230 |
| Colleges | Campus applications that end with a job | Campus applications with the status joined. | 5.7% |
| Finance | Money received | All paid orders in rupees, before refunds. | 10,529,940 INR |
| Finance | Payments that succeed | Paid orders, out of paid and failed orders. | 83.2% |
| Finance | Subscriptions running today | Subscription periods that are active and have not ended. | 0 |
| Platform team | Companies verified | Verified companies, out of all companies that are not deleted. | 77.3% |
| Platform team | Logins that fail | Refused logins, out of all attempts. | 15.1% |
| Platform team | Messages that arrive | Delivered or read, out of the messages that are no longer in the queue. | 91.5% |
| Platform team | Time to answer a ticket | Average time from opening a support ticket to its answer. | 5.7 days |

Eight platform values are also stored for each day in `agg_kpi_day` by `sp_refresh_analytics`.

## Section 10: performance and recovery

**Method**, as listed in B70: hardware, size of the data, text of the query, number of runs, p50, p95 and p99. We add the first run, the pages read from disk and the execution plan. `docket_tool.py measure` writes all of it.

| Kind of query | Assumed limit, p95 | Measured p95, 10,000 candidates | Result on small data |
|---|---|---|---|
| Lookup and transaction (Q1, Q6, Q7, Q9) | 50 ms | at most 0.2 ms | Met |
| Page of a person or a job (Q2, Q3, Q4, Q8, Q10) | 200 ms | at most 0.5 ms | Met |
| Search over candidates (Q5) | 500 ms | 1.7 ms | Met |
| Report (Q11, Q12) | 2 seconds | 26 ms and 0.4 ms | Met |

| Recovery | Assumed limit | Reason | Measured |
|---|---|---|---|
| Recovery time (RTO) | 4 hours | Half a working day without job posts is bearable; payments are kept by the gateway | Restore of the small database: about 3 seconds |
| Lost data (RPO) | 15 minutes | Needs a nightly backup and the binary log copied every 15 minutes | Not tested |

Meeting a limit on small data does **not** show that it is met at full scale. See [07](07_performance_and_scale.md).

## Section 12: scale

We work with limited data on purpose:

| Size | Candidates | Applications | All rows | Used for |
|---|---|---|---|---|
| `--scale 0.001` | 1,000 | 5,000 | about 80,000 | Website, rule tests, backup test |
| `--scale 0.01` | 10,000 | 50,000 | about 700,000 | Performance report, validation |
| `--scale 1.0` | 1,000,000 | 5,000,000 | about 66 million | Required by section 6. **Not measured yet** |

**Decision:** small data, because it can be loaded and checked in seconds, and every rule and every query is the same at each size. **What we lose:** B60, B61, B70 and B74 stay partly done. Section 6 says that a projection without a measurement at laptop scale is not accepted, so this can cost points. **How to close it:** the same three commands with `--scale 1.0`; no code has to change.
