# Integration boundaries (section 6)

No live system is connected; that is out of scope. The tables below are ready for it, and the sample data contains such events.

Two tables do the general work. `external_event` stores every message that arrives, with a unique key on `source_system` and `external_event_id`. `external_reference` links our rows to the ids of another system.

| Boundary | Source of truth | Stored and only referenced | When the system is down | Duplicates | Audit |
|---|---|---|---|---|---|
| **Payment gateway** | The gateway for the payment, Talentra for the order and the wallet | Stored: order, status, amount, currency, `gateway_reference`. Never stored: card or bank data. | The order stays `pending`; the wallet gets no money and nothing is lost. A job asks the gateway again. After 24 hours the order becomes `failed`. | `idempotency_key` and `gateway_reference` are unique. The ledger entry has its own unique `idempotency_key`. | `external_event`, `payment_order`, `wallet_ledger` (append-only) |
| **Identity verification** | The service | Stored: outcome, time, `verification_token`, `response_reference`. Never stored: the identity number. | Status stays `pending`. The person can use the site, without the "verified" mark. | A repeated answer has the same `external_event_id` and is refused. | `external_event`, `audit_event` |
| **Company registration and tax check** | The government register | Stored: status, country, type, and a token of the number (keyed hash and the last four characters) | The company stays `pending`: it can save drafts, and cannot publish jobs or gigs. An admin can verify by hand. | Unique on country, type and token: one number belongs to one company. | `audit_event` for every change of the status |
| **Gig fulfilment** | The fulfilment system for work and earnings, Talentra for the request and the acceptance | Stored: `external_handoff_reference`, `external_status`, and estimated, total and projected earnings with source and time | The assignment stays `accepted`; the handoff is sent again. Earnings show "not reported yet" (NULL), not 0. | The handoff reference and `external_event_reference` are unique. | `external_event`, `gig_earning_reconciliation` |
| **Legacy job and candidate systems** | See the field list below | Stored: the migrated row and its old id in `external_reference` | The sync stops and continues later from `last_synced_at`. The site is not affected. | Unique on system, entity and old id: a repeated load updates and does not add. | `external_reference`, `external_event`, `system_error_log` |
| **Messages** (email, SMS, messaging app) | The provider for the delivery, Talentra for the preference | Stored: title, channel, status, `provider_reference`, number of attempts. Not stored: long message texts. | The delivery stays `queued` and is tried again with a growing pause, at most 5 times. The in-app message is there at once. | One delivery row for each person and channel; the provider's reference is kept. | `notification_delivery` |
| **Social sharing** | The social network | Stored: who shared what, where and when. Not stored: the post. | The link opens the network's own error page. | Not needed: sharing twice is two events. | `social_share_event` |
| **Maps** (optional) | The map service | Stored: latitude and longitude of a city, `coordinate_source`, `place_reference` | Search uses the city name. | One place for each city | `updated_at` of the city |
| **Company ratings and salaries** | The provider | Stored: value, currency, `source_name`, `source_reference`, `refreshed_at`. Shown with the source. | The last value stays visible with its date. | The newest row for each company and source counts. | `refreshed_at` |

## Legacy systems: direction and conflicts

Migration itself is out of scope and will be a separate requirement. These are the rules for it.

| Data | Direction | Which value wins |
|---|---|---|
| Email address, phone number, name | Old system to Talentra, once | Talentra after the first login of the person. Before it: the newer `source_updated_at`. |
| Password | Not taken over | The person sets a new one. |
| Skills, education, experience | Old system to Talentra, until the person changes the profile | Talentra as soon as the person has saved the profile |
| Privacy settings, consents | Old system to Talentra, once | The stricter of the two |
| Job title, description, openings, closing date | Both directions while both systems run | The newer change. At the same time: the old system, because recruiters still work there. |
| Job status | Both directions | Closed wins over open, so that nobody applies for a job that is gone. |
| Application and its status | Talentra to the old system | Talentra |
| Company number | Old system to Talentra, once | Nobody: a different number is written to `system_error_log` and an admin decides. |

Likely duplicates (same name, birth date and city) are reported and never merged automatically.
