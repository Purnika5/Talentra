# Data dictionary

Written by `tools/make_dictionary.py` from the database itself: **116 tables, 1,187 columns, 162 foreign keys, 70 unique constraints, 51 check constraints, 163 triggers**. Do not edit it by hand.

It delivers the entity lists, relationship models, column lists, keys and constraints of backlogs B4 to B59.

**How to read it**

- Every surrogate key is a 64-bit unsigned integer. Every foreign key uses `ON UPDATE RESTRICT` and `ON DELETE RESTRICT` (MySQL shows the same rule as `NO ACTION`).
- *Class* is the sensitive data class of rule group 6: Public, Internal, Personal or Sensitive.
- *NULL means* is the written justification that rule group 5 asks for. An empty cell means NOT NULL.
- Four columns are the same in every business table and are not repeated: `created_at` and `updated_at` (timestamp, UTC, NOT NULL), `created_by` and `updated_by` (user id, NULL when the system or the generator did it). Class: Internal.

## Modules

| Module | Owner | Tables |
|---|---|---|
| [Master data](#master-data) | Team | 13 |
| [Profile](#profile) | Team | 19 |
| [Jobs and Applications](#jobs-and-applications) | Team | 13 |
| [Administration](#administration) | Member A | 12 |
| [Organisation and account](#organisation-and-account) | Member B | 6 |
| [Gig marketplace](#gig-marketplace) | Member C | 9 |
| [Licences, seats, devices and sessions](#licences-seats-devices-and-sessions) | Member A | 5 |
| [Sourcing and consultant requests](#sourcing-and-consultant-requests) | Member B | 4 |
| [Subscriptions, wallet, payments and download history](#subscriptions-wallet-payments-and-download-history) | Member C | 10 |
| [Notifications, preferences and community](#notifications-preferences-and-community) | Team | 13 |
| [Analytics layer and reporting marts](#analytics-layer-and-reporting-marts) | Team | 10 |
| [Tier 3 (optional)](#tier-3-optional) | Team | 2 |

## Master data

Owner: Team

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `country` | Countries with phone code | switched off, never deleted |
| `state` | States of a country | switched off, never deleted |
| `city` | Cities with coordinates | switched off, never deleted |
| `language` | Interface and content languages | switched off, never deleted |
| `skill` | Skills | switched off, never deleted |
| `qualification` | Education levels | switched off, never deleted |
| `industry` | Industries | switched off, never deleted |
| `job_role` | Job roles | switched off, never deleted |
| `employment_type` | Full time, contract, apprentice... | switched off, never deleted |
| `work_type` | On-site, hybrid, remote | switched off, never deleted |
| `ui_translation` | One row per interface text and language | switched off, never deleted |
| `reference_code` | One row per allowed value of every enumeration | switched off, never deleted |
| `reference_code_translation` | Display name of a code per language | hard delete |

### Relationships

```mermaid
erDiagram
  state ||--o{ city : state_id
  language ||--o{ reference_code_translation : language_id
  reference_code ||--o{ reference_code_translation : reference_code_id
  country ||--o{ state : country_id
  language ||--o{ ui_translation : language_id
```

### Columns

#### country

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `country_code` | char(2) | Code | Public |  |  |  |
| `name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `phone_code` | varchar(8) | Code | Public |  | Unknown. |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### state

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `country_id` | bigint unsigned | Identifier | Public |  |  | `country.id` |
| `state_code` | varchar(20) | Code | Public |  | The state has no official code. |  |
| `name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### city

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `state_id` | bigint unsigned | Identifier | Public |  |  | `state.id` |
| `name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `latitude` | decimal(10,7) | Coordinates, 7 decimals (about 1 cm), WGS 84 | Public |  | No coordinates for this city. Mapping is optional. |  |
| `longitude` | decimal(10,7) | Coordinates, 7 decimals (about 1 cm), WGS 84 | Public |  | No coordinates for this city. Mapping is optional. |  |
| `place_reference` | varchar(255) | Free text, at most 255 characters | Public |  | No reference from the mapping service. |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |
| `coordinate_source` | varchar(80) | Free text, at most 80 characters | Public |  | The city has no coordinates. A check links the three columns. |  |

#### language

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `language_code` | varchar(10) | Code | Public |  |  |  |
| `language_name` | varchar(100) | Free text, at most 100 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |
| `sort_order` | int | Number | Public | 0 |  |  |

#### skill

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `skill_name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### qualification

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `qualification_name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `level_code` | varchar(40) | Code | Public |  | The qualification has no level. |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### industry

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `industry_name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### job_role

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `role_name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### employment_type

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `code` | varchar(40) | Free text, at most 40 characters | Public |  |  |  |
| `display_name` | varchar(100) | Free text, at most 100 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |
| `sort_order` | int | Number | Public | 0 |  |  |

#### work_type

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `code` | varchar(40) | Free text, at most 40 characters | Public |  |  |  |
| `display_name` | varchar(100) | Free text, at most 100 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |
| `sort_order` | int | Number | Public | 0 |  |  |

#### ui_translation

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `translation_key` | varchar(180) | UI label key | Public |  |  |  |
| `language_id` | bigint unsigned | Identifier | Public |  |  | `language.id` |
| `translated_text` | varchar(1000) | Free text, at most 1000 characters | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### reference_code

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `domain_code` | varchar(60) | Code | Public |  |  |  |
| `code` | varchar(60) | Free text, at most 60 characters | Public |  |  |  |
| `sort_order` | int | Number | Public | 0 |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### reference_code_translation

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `reference_code_id` | bigint unsigned | Identifier | Public |  |  | `reference_code.id` |
| `language_id` | bigint unsigned | Identifier | Public |  |  | `language.id` |
| `display_name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `country` | `uq_country_country_code` (country_code) | – | – |
| `state` | `uq_state_country_id_state_code` (country_id, state_code) | – | – |
| `city` | `idx_city_state_id_name` (state_id, name) | `chk_city_coordinates`: (((latitude is null) = (longitude is null)) and ((latitude is null) or ((latitude between -(90) and 90) and (longitude between -(180) and 180) and (coordinate_source is not null)))) | – |
| `language` | `uq_language_language_code` (language_code) | – | – |
| `skill` | `uq_skill_skill_name` (skill_name) | – | – |
| `qualification` | `uq_qualification_qualification_name` (qualification_name) | – | – |
| `industry` | `uq_industry_industry_name` (industry_name) | – | – |
| `job_role` | `uq_job_role_role_name` (role_name) | – | – |
| `employment_type` | `uq_employment_type_code` (code) | – | – |
| `work_type` | `uq_work_type_code` (code) | – | – |
| `ui_translation` | `uq_ui_translation_translation_key_language_id` (translation_key, language_id)<br>`idx_ui_translation_language_id` (language_id) | – | – |
| `reference_code` | `uq_reference_code_domain_code_code` (domain_code, code) | – | – |
| `reference_code_translation` | `uq_reference_code_translation_reference_code_id_language_id` (reference_code_id, language_id)<br>`idx_reference_code_translation_language_id` (language_id) | – | – |

## Profile

Owner: Team

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `candidate_profile` | One profile per candidate | soft delete (deleted_at) |
| `candidate_contact` | Contact values, encrypted or as a token | hard delete |
| `candidate_education` | Education | hard delete |
| `candidate_experience` | Work experience | hard delete |
| `candidate_skill` | Skills with level | hard delete |
| `candidate_language` | Languages with level | hard delete |
| `candidate_project` | Candidate and gig projects with role, time and outcome | hard delete |
| `candidate_accomplishment` | Publications, patents, awards, volunteering, test scores | hard delete |
| `candidate_experience_skill` | In which position a skill was used | hard delete |
| `candidate_certification` | Licences and certificates | hard delete |
| `candidate_career_preference` | Notice period, salary, relocation | hard delete |
| `candidate_preferred_city` | Cities where the person wants to work | hard delete |
| `resume_template` | Resume layouts | switched off, never deleted |
| `resume_version` | Every saved resume | anonymised |
| `assessment` | Tests that can be taken | switched off, never deleted |
| `candidate_assessment` | Scores | added only (no right to change or delete) |
| `course_enrolment` | Courses | hard delete |
| `profile_view_history` | Who viewed a profile, and when | append-only |
| `candidate_activity_log` | Logins, changes, downloads | append-only |

### Relationships

```mermaid
erDiagram
  candidate_profile ||--o{ candidate_accomplishment : candidate_profile_id
  user_account |o--o{ candidate_activity_log : actor_user_id
  candidate_profile ||--o{ candidate_activity_log : candidate_profile_id
  assessment ||--o{ candidate_assessment : assessment_id
  candidate_profile ||--o{ candidate_assessment : candidate_profile_id
  candidate_profile ||--o| candidate_career_preference : candidate_profile_id
  candidate_profile ||--o{ candidate_certification : candidate_profile_id
  candidate_profile ||--o{ candidate_contact : candidate_profile_id
  candidate_profile ||--o{ candidate_education : candidate_profile_id
  qualification |o--o{ candidate_education : qualification_id
  candidate_profile ||--o{ candidate_experience : candidate_profile_id
  employment_type |o--o{ candidate_experience : employment_type_id
  candidate_experience ||--o{ candidate_experience_skill : candidate_experience_id
  candidate_skill ||--o{ candidate_experience_skill : candidate_skill_id
  candidate_profile ||--o{ candidate_language : candidate_profile_id
  language ||--o{ candidate_language : language_id
  candidate_profile ||--o{ candidate_preferred_city : candidate_profile_id
  city ||--o{ candidate_preferred_city : city_id
  city |o--o{ candidate_profile : current_city_id
  user_account ||--o| candidate_profile : user_account_id
  candidate_profile ||--o{ candidate_project : candidate_profile_id
  candidate_profile ||--o{ candidate_skill : candidate_profile_id
  skill ||--o{ candidate_skill : skill_id
  candidate_profile ||--o{ course_enrolment : candidate_profile_id
  candidate_profile ||--o{ profile_view_history : candidate_profile_id
  user_account ||--o{ profile_view_history : viewer_user_id
  candidate_profile ||--o{ resume_version : candidate_profile_id
  language |o--o{ resume_version : content_language_id
  resume_template |o--o{ resume_version : resume_template_id
```

Links to other modules: Administration, Master data.

### Columns

#### candidate_profile

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `first_name` | varchar(150) | Person name | Personal |  |  |  |
| `last_name` | varchar(150) | Person name | Personal |  | People with a single name. No assumption about names (rule group 3). |  |
| `date_of_birth` | date | Date | Personal |  | Optional personal data; not asked at registration. |  |
| `headline` | varchar(250) | Free text, at most 250 characters | Personal |  | Not written yet. |  |
| `summary` | text | Free text, unbounded: content written by people | Personal |  | Not written yet. |  |
| `current_city_id` | bigint unsigned | Identifier | Personal |  | Not stated. | `city.id` |
| `total_experience_months` | int | Number | Personal | 0 |  |  |
| `profile_visibility` | varchar(30) | Enumeration: visibility | Personal | private |  |  |
| `completion_score` | decimal(5,2) | Percentage, 0 to 100 | Personal | 0.00 |  |  |
| `resume_visibility` | tinyint(1) | Boolean flag | Personal | 0 |  |  |
| `deleted_at` | datetime | Timestamp, UTC | Internal |  | Not deleted. |  |

#### candidate_contact

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `contact_type` | varchar(30) | Enumeration: contact_type | Internal |  |  |  |
| `contact_value_encrypted` | varbinary(512) | Encrypted or binary value | Sensitive |  |  |  |
| `is_primary` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `verified_at` | datetime | Timestamp, UTC | Internal |  | Not verified (yet). |  |

#### candidate_education

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `qualification_id` | bigint unsigned | Identifier | Personal |  | Not in the list of qualifications. | `qualification.id` |
| `institution_name` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `field_of_study` | varchar(150) | Free text, at most 150 characters | Personal |  | Not applicable, for example at school. |  |
| `start_date` | date | Date | Personal |  | The person does not remember, or did not state it. |  |
| `end_date` | date | Date | Personal |  | Still going on. |  |
| `grade_value` | varchar(40) | Free text, at most 40 characters | Personal |  | No grade was given. |  |
| `grade_scale` | varchar(40) | Code | Personal |  | No grade was given. |  |

#### candidate_experience

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `employer_name` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `job_title` | varchar(150) | Free text, at most 150 characters | Personal |  |  |  |
| `employment_type_id` | bigint unsigned | Identifier | Personal |  | Unknown in old or imported rows. | `employment_type.id` |
| `start_date` | date | Date | Personal |  |  |  |
| `end_date` | date | Date | Personal |  | Still going on. |  |
| `is_current` | tinyint(1) | Boolean flag | Personal | 0 |  |  |
| `description` | text | Free text, unbounded: content written by people | Personal |  | Optional text. |  |

#### candidate_skill

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `skill_id` | bigint unsigned | Identifier | Personal |  |  | `skill.id` |
| `proficiency_level` | varchar(30) | Enumeration: skill_level | Personal |  | Not stated. |  |
| `years_experience` | decimal(4,1) | Number, fixed precision | Personal |  | Not stated. |  |

#### candidate_language

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `language_id` | bigint unsigned | Identifier | Personal |  |  | `language.id` |
| `proficiency_level` | varchar(30) | Enumeration: language_level | Personal |  | Not stated. |  |

#### candidate_project

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `project_name` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `role_name` | varchar(150) | Free text, at most 150 characters | Personal |  | Not stated. |  |
| `start_date` | date | Date | Personal |  | The person does not remember, or did not state it. |  |
| `end_date` | date | Date | Personal |  | Still going on. |  |
| `description` | text | Free text, unbounded: content written by people | Personal |  | Optional text. |  |
| `outcome` | varchar(500) | Free text, at most 500 characters | Personal |  | Not stated. |  |
| `project_type` | varchar(30) | Enumeration: project_type | Personal | candidate |  |  |

#### candidate_accomplishment

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `accomplishment_type_code` | varchar(60) | Enumeration: accomplishment_type | Personal |  |  |  |
| `title` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `issuer_name` | varchar(150) | Free text, at most 150 characters | Personal |  | Not stated, for example volunteering. |  |
| `achieved_on` | date | Date | Personal |  | Not stated. |  |
| `description` | varchar(1000) | Free text, at most 1000 characters | Personal |  | Optional text. |  |

#### candidate_experience_skill

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_experience_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_experience.id` |
| `candidate_skill_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_skill.id` |

#### candidate_certification

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `certification_name` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `issuer_name` | varchar(150) | Free text, at most 150 characters | Personal |  |  |  |
| `issued_on` | date | Date | Personal |  | Not stated. |  |
| `expires_on` | date | Date | Personal |  | The certificate does not expire. |  |
| `credential_reference` | varchar(255) | Free text, at most 255 characters | Personal |  | The issuer gave no number. |  |

#### candidate_career_preference

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `notice_period_days` | smallint unsigned | Number | Personal |  | Not stated. 0 means: can start at once. |  |
| `current_salary` | decimal(14,2) | Money | Sensitive |  | Not disclosed. Never stored as 0. |  |
| `expected_salary` | decimal(14,2) | Money | Sensitive |  | Not disclosed. Never stored as 0. |  |
| `currency_code` | char(3) | Enumeration: currency | Personal |  | There is no amount. A check demands a currency as soon as there is one. |  |
| `is_willing_to_relocate` | tinyint(1) | Boolean flag | Personal | 0 |  |  |
| `is_open_to_work` | tinyint(1) | Boolean flag | Personal | 1 |  |  |
| `work_authorisation_code` | varchar(60) | Enumeration: work_authorisation | Personal | not_stated |  |  |
| `available_from` | date | Date | Personal |  | Not stated; follows from the notice period. |  |

#### candidate_preferred_city

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `city_id` | bigint unsigned | Identifier | Personal |  |  | `city.id` |
| `sort_order` | int | Number | Personal | 1 |  |  |

#### resume_template

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `template_name` | varchar(150) | Free text, at most 150 characters | Public |  |  |  |
| `template_code` | varchar(60) | Code | Public |  |  |  |
| `template_body` | json | Structured detail (JSON) | Public |  | The layout is built into the application. |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### resume_version

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `resume_template_id` | bigint unsigned | Identifier | Internal |  | Uploaded or imported text without a layout. | `resume_template.id` |
| `version_number` | int | Number | Internal |  |  |  |
| `resume_title` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `resume_body` | longtext | Free text, unbounded: content written by people | Personal |  |  |  |
| `content_language_id` | bigint unsigned | Identifier | Internal |  | The language is not known (rule group 7). | `language.id` |
| `is_current` | tinyint(1) | Boolean flag | Internal | 0 |  |  |

#### assessment

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `assessment_name` | varchar(180) | Free text, at most 180 characters | Public |  |  |  |
| `provider_name` | varchar(120) | Free text, at most 120 characters | Public |  | Own test, or the provider is unknown. |  |
| `description` | varchar(500) | Free text, at most 500 characters | Public |  | Optional text. |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### candidate_assessment

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `assessment_id` | bigint unsigned | Identifier | Personal |  |  | `assessment.id` |
| `score` | decimal(8,2) | Number, fixed precision | Personal |  | Not finished yet. |  |
| `maximum_score` | decimal(8,2) | Number, fixed precision | Personal |  | Not scored yet. |  |
| `completed_at` | datetime | Timestamp, UTC | Personal |  | Not finished yet. |  |
| `result_reference` | varchar(255) | Free text, at most 255 characters | Personal |  | The provider gave no reference. |  |

#### course_enrolment

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `course_name` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `provider_name` | varchar(150) | Free text, at most 150 characters | Personal |  | Own test, or the provider is unknown. |  |
| `enrolment_status` | varchar(30) | Enumeration: enrolment_status | Personal | enrolled |  |  |
| `started_on` | date | Date | Personal |  | Not started. |  |
| `completed_on` | date | Date | Personal |  | Not finished, or dropped. |  |
| `credential_reference` | varchar(255) | Free text, at most 255 characters | Personal |  | The issuer gave no number. |  |

#### profile_view_history

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `viewer_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `viewed_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `source_code` | varchar(40) | Enumeration: profile_view_source | Internal |  | The way is unknown. |  |

#### candidate_activity_log

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `activity_code` | varchar(60) | Enumeration: candidate_activity | Internal |  |  |  |
| `actor_user_id` | bigint unsigned | Identifier | Personal |  | The system did it, or the person was not logged in. | `user_account.id` |
| `occurred_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `candidate_profile` | `uq_candidate_profile_user_account_id` (user_account_id)<br>`idx_candidate_profile_current_city_id_total_experience_months` (current_city_id, total_experience_months)<br>`idx_candidate_profile_total_experience_months` (total_experience_months) | `chk_candidate_completion`: (completion_score between 0 and 100)<br>`chk_candidate_experience`: (total_experience_months >= 0) | `trg_candidate_profile_activity_au`<br>`trg_candidate_profile_code_bi`<br>`trg_candidate_profile_code_bu`<br>`trg_candidate_profile_register_bi` |
| `candidate_contact` | `idx_candidate_contact_candidate_profile_id_contact_type` (candidate_profile_id, contact_type) | – | `trg_candidate_contact_code_bi`<br>`trg_candidate_contact_code_bu` |
| `candidate_education` | `idx_candidate_education_candidate_profile_id` (candidate_profile_id)<br>`idx_candidate_education_qualification_id` (qualification_id) | `chk_education_dates`: ((end_date is null) or (start_date is null) or (end_date >= start_date)) | – |
| `candidate_experience` | `idx_candidate_experience_candidate_profile_id` (candidate_profile_id)<br>`idx_candidate_experience_employment_type_id` (employment_type_id) | `chk_experience_dates`: ((end_date is null) or (end_date >= start_date)) | – |
| `candidate_skill` | `uq_candidate_skill_candidate_profile_id_skill_id` (candidate_profile_id, skill_id)<br>`idx_candidate_skill_skill_id` (skill_id) | `chk_candidate_skill_years`: ((years_experience is null) or (years_experience >= 0)) | `trg_candidate_skill_code_bi`<br>`trg_candidate_skill_code_bu` |
| `candidate_language` | `uq_candidate_language_candidate_profile_id_language_id` (candidate_profile_id, language_id)<br>`idx_candidate_language_language_id` (language_id) | – | `trg_candidate_language_code_bi`<br>`trg_candidate_language_code_bu` |
| `candidate_project` | `idx_candidate_project_candidate_profile_id` (candidate_profile_id) | `chk_project_dates`: ((end_date is null) or (start_date is null) or (end_date >= start_date)) | `trg_candidate_project_code_bi`<br>`trg_candidate_project_code_bu` |
| `candidate_accomplishment` | `idx_candidate_accomplishment_candidate_profile_id_achieved_on` (candidate_profile_id, achieved_on) | – | `trg_candidate_accomplishment_code_insert`<br>`trg_candidate_accomplishment_code_update` |
| `candidate_experience_skill` | `uq_candidate_experience_skill_candidate_experience_id` (candidate_experience_id, candidate_skill_id)<br>`idx_candidate_experience_skill_candidate_skill_id` (candidate_skill_id) | – | `trg_candidate_experience_skill_owner_insert`<br>`trg_candidate_experience_skill_owner_update` |
| `candidate_certification` | `idx_candidate_certification_candidate_profile_id` (candidate_profile_id) | `chk_candidate_certification_dates`: ((expires_on is null) or (issued_on is null) or (expires_on >= issued_on)) | – |
| `candidate_career_preference` | `uq_candidate_career_preference_candidate_profile_id` (candidate_profile_id)<br>`idx_candidate_career_preference_notice_period_days` (notice_period_days, expected_salary) | `chk_candidate_career_preference_currency`: (((current_salary is null) and (expected_salary is null)) or (currency_code is not null))<br>`chk_candidate_career_preference_notice`: ((notice_period_days is null) or (notice_period_days <= 365))<br>`chk_candidate_career_preference_salary`: (((current_salary is null) or (current_salary > 0)) and ((expected_salary is null) or (expected_salary > 0))) | `trg_candidate_career_preference_code_bi`<br>`trg_candidate_career_preference_code_bu` |
| `candidate_preferred_city` | `uq_candidate_preferred_city_candidate_profile_id_city_id` (candidate_profile_id, city_id)<br>`idx_candidate_preferred_city_city_id` (city_id) | – | – |
| `resume_template` | `uq_resume_template_template_code` (template_code) | – | – |
| `resume_version` | `uq_resume_version_candidate_profile_id_version_number` (candidate_profile_id, version_number)<br>`idx_resume_version_content_language_id` (content_language_id)<br>`idx_resume_version_resume_template_id` (resume_template_id) | – | `trg_resume_version_activity_ai` |
| `assessment` | – | – | – |
| `candidate_assessment` | `idx_candidate_assessment_assessment_id` (assessment_id)<br>`idx_candidate_assessment_candidate_profile_id` (candidate_profile_id) | `chk_candidate_assessment_score`: ((score is null) or ((maximum_score is not null) and (score between 0 and maximum_score))) | – |
| `course_enrolment` | `idx_course_enrolment_candidate_profile_id` (candidate_profile_id) | `chk_course_enrolment_dates`: ((completed_on is null) or (started_on is null) or (completed_on >= started_on)) | `trg_course_enrolment_code_bi`<br>`trg_course_enrolment_code_bu` |
| `profile_view_history` | `idx_profile_view_history_candidate_profile_id_viewed_at` (candidate_profile_id, viewed_at)<br>`idx_profile_view_history_viewer_user_id` (viewer_user_id) | – | `trg_profile_view_history_append_only_bd`<br>`trg_profile_view_history_append_only_bu`<br>`trg_profile_view_history_blocked_bi`<br>`trg_profile_view_history_code_bi`<br>`trg_profile_view_history_code_bu` |
| `candidate_activity_log` | `idx_candidate_activity_log_actor_user_id` (actor_user_id)<br>`idx_candidate_activity_log_candidate_profile_id_occurred_at` (candidate_profile_id, occurred_at) | – | `trg_candidate_activity_log_append_only_bd`<br>`trg_candidate_activity_log_append_only_bu`<br>`trg_candidate_activity_log_code_bi`<br>`trg_candidate_activity_log_code_bu` |

## Jobs and Applications

Owner: Team

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `job_requirement` | A job with its status and publish state | soft delete (deleted_at) |
| `job_skill` | Skills that a job needs | hard delete |
| `job_position` | Openings of a job per place | kept; closed by status |
| `questionnaire` | Screening questionnaire of a job | kept; closed by status |
| `questionnaire_question` | Its questions | kept; closed by status |
| `application_answer` | Answers of an applicant | kept; closed by status |
| `job_application` | One candidate applies for one job | kept; closed by status |
| `application_status_history` | Every step of an application | append-only |
| `interview` | Interviews | kept; closed by status |
| `job_offer` | Offer, answer and joining date | kept; closed by status |
| `employer_shortlist` | Shortlist and bookmarks of a company | kept; closed by status |
| `employer_shortlist_history` | Every change of a shortlist entry | append-only |
| `candidate_job_activity` | Searches, views, saved jobs | added only (no right to change or delete) |

### Relationships

```mermaid
erDiagram
  job_application ||--o{ application_answer : job_application_id
  questionnaire_question ||--o{ application_answer : questionnaire_question_id
  user_account |o--o{ application_status_history : changed_by_user_id
  job_application ||--o{ application_status_history : job_application_id
  candidate_profile ||--o{ candidate_job_activity : candidate_profile_id
  job_requirement |o--o{ candidate_job_activity : job_requirement_id
  user_account ||--o{ employer_shortlist : added_by_user_id
  candidate_profile ||--o{ employer_shortlist : candidate_profile_id
  job_requirement ||--o{ employer_shortlist : job_requirement_id
  user_account |o--o{ employer_shortlist_history : changed_by_user_id
  employer_shortlist ||--o{ employer_shortlist_history : employer_shortlist_id
  job_application ||--o{ interview : job_application_id
  candidate_profile ||--o{ job_application : candidate_profile_id
  job_requirement ||--o{ job_application : job_requirement_id
  resume_version |o--o{ job_application : resume_version_id
  job_application ||--o| job_offer : job_application_id
  job_requirement ||--o{ job_position : job_requirement_id
  city |o--o{ job_position : location_city_id
  city |o--o{ job_requirement : city_id
  language |o--o{ job_requirement : content_language_id
  user_account ||--o{ job_requirement : created_by_user_id
  employment_type |o--o{ job_requirement : employment_type_id
  industry |o--o{ job_requirement : industry_id
  job_role |o--o{ job_requirement : job_role_id
  organisation ||--o{ job_requirement : organisation_id
  work_type |o--o{ job_requirement : work_type_id
  job_requirement ||--o{ job_skill : job_requirement_id
  skill ||--o{ job_skill : skill_id
  job_requirement ||--o{ questionnaire : job_requirement_id
  questionnaire ||--o{ questionnaire_question : questionnaire_id
```

Links to other modules: Administration, Master data, Organisation and account, Profile.

### Columns

#### job_requirement

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `created_by_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `job_title` | varchar(200) | Free text, at most 200 characters | Public |  |  |  |
| `job_description` | longtext | Free text, unbounded: content written by people | Public |  |  |  |
| `job_role_id` | bigint unsigned | Identifier | Public |  | Not stated, or an alert for all roles. | `job_role.id` |
| `industry_id` | bigint unsigned | Identifier | Public |  | Not stated. | `industry.id` |
| `employment_type_id` | bigint unsigned | Identifier | Public |  | Unknown in old or imported rows. | `employment_type.id` |
| `work_type_id` | bigint unsigned | Identifier | Public |  | Not stated. | `work_type.id` |
| `city_id` | bigint unsigned | Identifier | Public |  | Not stated, for example a remote job or an alert for all cities. | `city.id` |
| `job_status` | varchar(30) | Enumeration: job_status | Internal | draft |  |  |
| `publish_state` | varchar(30) | Enumeration: publish_state | Internal | unpublished |  |  |
| `consultant_open` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `positions_count` | int | Number | Public | 1 |  |  |
| `min_experience_months` | int | Number | Public | 0 |  |  |
| `max_experience_months` | int | Number | Public |  | No upper limit. |  |
| `min_salary` | decimal(14,2) | Money | Public |  | Not disclosed. Never stored as 0. |  |
| `max_salary` | decimal(14,2) | Money | Public |  | Not disclosed, or no upper limit. Never stored as 0. |  |
| `currency_code` | char(3) | Enumeration: currency | Public |  | There is no amount. A check demands a currency as soon as there is one. |  |
| `content_language_id` | bigint unsigned | Identifier | Public |  | The language is not known (rule group 7). | `language.id` |
| `published_at` | datetime | Timestamp, UTC | Public |  | Never published. |  |
| `closing_date` | date | Date | Public |  | Drafts, and jobs that stay open until filled. |  |
| `deleted_at` | datetime | Timestamp, UTC | Internal |  | Not deleted. |  |

#### job_skill

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `job_requirement_id` | bigint unsigned | Identifier | Public |  |  | `job_requirement.id` |
| `skill_id` | bigint unsigned | Identifier | Public |  |  | `skill.id` |
| `is_mandatory` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### job_position

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `job_requirement_id` | bigint unsigned | Identifier | Public |  |  | `job_requirement.id` |
| `position_title` | varchar(180) | Free text, at most 180 characters | Public |  |  |  |
| `headcount` | int | Number | Public | 1 |  |  |
| `location_city_id` | bigint unsigned | Identifier | Public |  | Anywhere, or the city of the job. | `city.id` |

#### questionnaire

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `job_requirement_id` | bigint unsigned | Identifier | Public |  |  | `job_requirement.id` |
| `title` | varchar(180) | Free text, at most 180 characters | Public |  |  |  |
| `is_required` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### questionnaire_question

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `questionnaire_id` | bigint unsigned | Identifier | Public |  |  | `questionnaire.id` |
| `question_text` | varchar(1000) | Free text, at most 1000 characters | Public |  |  |  |
| `question_type` | varchar(30) | Enumeration: question_type | Public |  |  |  |
| `is_required` | tinyint(1) | Boolean flag | Public | 1 |  |  |
| `sort_order` | int | Number | Public | 0 |  |  |
| `options_json` | json | Structured detail (JSON) | Public |  | Not applicable: only choice questions have options. |  |

#### application_answer

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_application_id` | bigint unsigned | Identifier | Internal |  |  | `job_application.id` |
| `questionnaire_question_id` | bigint unsigned | Identifier | Internal |  |  | `questionnaire_question.id` |
| `answer_text` | varchar(1000) | Free text, at most 1000 characters | Personal |  |  |  |

#### job_application

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_requirement_id` | bigint unsigned | Identifier | Internal |  |  | `job_requirement.id` |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `resume_version_id` | bigint unsigned | Identifier | Internal |  | Imported application without a resume. | `resume_version.id` |
| `application_status` | varchar(30) | Enumeration: application_status | Internal | applied |  |  |
| `applied_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `source_code` | varchar(40) | Enumeration: application_source | Internal | direct |  |  |
| `withdrawn_at` | datetime | Timestamp, UTC | Internal |  | Not withdrawn. |  |

#### application_status_history

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_application_id` | bigint unsigned | Identifier | Internal |  |  | `job_application.id` |
| `old_status` | varchar(30) | Enumeration: application_status | Internal |  | The first entry has no status before it. |  |
| `new_status` | varchar(30) | Enumeration: application_status | Internal |  |  |  |
| `changed_by_user_id` | bigint unsigned | Identifier | Personal |  | The system changed it. | `user_account.id` |
| `changed_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `remarks` | varchar(1000) | Free text, at most 1000 characters | Personal |  | Optional text. |  |

#### interview

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_application_id` | bigint unsigned | Identifier | Internal |  |  | `job_application.id` |
| `scheduled_at` | datetime | Timestamp, UTC | Internal |  |  |  |
| `interview_mode` | varchar(30) | Enumeration: interview_mode | Internal |  |  |  |
| `location_or_link` | varchar(500) | Free text, at most 500 characters | Personal |  | Not applicable for a phone interview. |  |
| `interview_status` | varchar(30) | Enumeration: interview_status | Internal | scheduled |  |  |
| `feedback` | text | Free text, unbounded: content written by people | Personal |  | Not written yet. |  |

#### job_offer

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_application_id` | bigint unsigned | Identifier | Internal |  |  | `job_application.id` |
| `offer_status` | varchar(30) | Enumeration: offer_status | Internal | issued |  |  |
| `offered_salary` | decimal(14,2) | Money | Sensitive |  | The offer is a draft. |  |
| `currency_code` | char(3) | Enumeration: currency | Internal |  | There is no amount. A check demands a currency as soon as there is one. |  |
| `issued_at` | datetime | Timestamp, UTC | Internal |  | The offer is a draft. |  |
| `expires_at` | datetime | Timestamp, UTC | Internal |  | The offer has no last day. |  |
| `accepted_at` | datetime | Timestamp, UTC | Internal |  | The offer is not accepted (yet). |  |
| `joined_at` | datetime | Timestamp, UTC | Internal |  | The person has not joined (yet). |  |

#### employer_shortlist

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_requirement_id` | bigint unsigned | Identifier | Internal |  |  | `job_requirement.id` |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `added_by_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `shortlist_status` | varchar(30) | Enumeration: employer_shortlist_status | Internal | shortlisted |  |  |

#### employer_shortlist_history

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `employer_shortlist_id` | bigint unsigned | Identifier | Internal |  |  | `employer_shortlist.id` |
| `old_status` | varchar(30) | Code | Internal |  | The first entry has no status before it. |  |
| `new_status` | varchar(30) | Code | Internal |  |  |  |
| `changed_by_user_id` | bigint unsigned | Identifier | Personal |  | The system changed it. | `user_account.id` |
| `changed_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |

#### candidate_job_activity

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `job_requirement_id` | bigint unsigned | Identifier | Internal |  | Not applicable: a search is about no single job. | `job_requirement.id` |
| `activity_type` | varchar(40) | Enumeration: candidate_job_activity_type | Internal |  |  |  |
| `occurred_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `metadata` | json | Structured detail (JSON) | Personal |  | The activity needs no more facts. |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `job_requirement` | `idx_job_requirement_city_id` (city_id)<br>`idx_job_requirement_content_language_id` (content_language_id)<br>`idx_job_requirement_created_by_user_id` (created_by_user_id)<br>`idx_job_requirement_employment_type_id` (employment_type_id)<br>`idx_job_requirement_industry_id` (industry_id)<br>`idx_job_requirement_job_role_id_city_id` (job_role_id, city_id)<br>`idx_job_requirement_job_status_publish_state_published_at` (job_status, publish_state, published_at)<br>`idx_job_requirement_organisation_id_job_status` (organisation_id, job_status)<br>`idx_job_requirement_work_type_id` (work_type_id) | `chk_job_closing`: ((closing_date is null) or (closing_date >= cast(created_at as date)))<br>`chk_job_experience`: ((max_experience_months is null) or (max_experience_months >= min_experience_months))<br>`chk_job_positions`: (positions_count > 0)<br>`chk_job_requirement_currency`: (((min_salary is null) and (max_salary is null)) or (currency_code is not null))<br>`chk_job_requirement_salary_known`: (((min_salary is null) or (min_salary > 0)) and ((max_salary is null) or (max_salary > 0)))<br>`chk_job_salary`: ((max_salary is null) or (min_salary is null) or (max_salary >= min_salary)) | `trg_job_requirement_code_bi`<br>`trg_job_requirement_code_bu`<br>`trg_job_requirement_company_bi`<br>`trg_job_requirement_company_bu` |
| `job_skill` | `uq_job_skill_job_requirement_id_skill_id` (job_requirement_id, skill_id)<br>`idx_job_skill_skill_id` (skill_id) | – | – |
| `job_position` | `idx_job_position_job_requirement_id` (job_requirement_id)<br>`idx_job_position_location_city_id` (location_city_id) | `chk_position_headcount`: (headcount > 0) | – |
| `questionnaire` | `idx_questionnaire_job_requirement_id` (job_requirement_id) | – | – |
| `questionnaire_question` | `idx_questionnaire_question_questionnaire_id` (questionnaire_id) | – | `trg_questionnaire_question_code_bi`<br>`trg_questionnaire_question_code_bu` |
| `application_answer` | `uq_application_answer_job_application_id` (job_application_id, questionnaire_question_id)<br>`idx_application_answer_questionnaire_question_id` (questionnaire_question_id) | – | – |
| `job_application` | `uq_job_application_job_requirement_id_candidate_profile_id` (job_requirement_id, candidate_profile_id)<br>`idx_job_application_candidate_profile_id_applied_at` (candidate_profile_id, applied_at)<br>`idx_job_application_job_requirement_id_application_status` (job_requirement_id, application_status)<br>`idx_job_application_resume_version_id` (resume_version_id) | – | `trg_job_application_code_bi`<br>`trg_job_application_code_bu` |
| `application_status_history` | `idx_application_status_history_changed_by_user_id` (changed_by_user_id)<br>`idx_application_status_history_job_application_id_changed_at` (job_application_id, changed_at) | – | `trg_application_status_history_append_only_bd`<br>`trg_application_status_history_append_only_bu`<br>`trg_application_status_history_code_bi`<br>`trg_application_status_history_code_bu` |
| `interview` | `idx_interview_job_application_id` (job_application_id) | – | `trg_interview_code_bi`<br>`trg_interview_code_bu` |
| `job_offer` | `uq_job_offer_job_application_id` (job_application_id) | `chk_job_offer_currency`: ((offered_salary is null) or ((offered_salary > 0) and (currency_code is not null)))<br>`chk_offer_dates`: ((expires_at is null) or (issued_at is null) or (expires_at >= issued_at)) | `trg_job_offer_code_bi`<br>`trg_job_offer_code_bu` |
| `employer_shortlist` | `uq_employer_shortlist_job_requirement_id_candidate_profile_id` (job_requirement_id, candidate_profile_id)<br>`idx_employer_shortlist_added_by_user_id` (added_by_user_id)<br>`idx_employer_shortlist_candidate_profile_id` (candidate_profile_id) | – | `trg_employer_shortlist_blocked_bi`<br>`trg_employer_shortlist_code_bi`<br>`trg_employer_shortlist_code_bu`<br>`trg_employer_shortlist_history_ai`<br>`trg_employer_shortlist_history_au` |
| `employer_shortlist_history` | `idx_employer_shortlist_history_changed_by_user_id` (changed_by_user_id)<br>`idx_employer_shortlist_history_employer_shortlist_id_changed_at` (employer_shortlist_id, changed_at) | – | `trg_employer_shortlist_history_append_only_bd`<br>`trg_employer_shortlist_history_append_only_bu` |
| `candidate_job_activity` | `idx_candidate_job_activity_candidate_profile_id_occurred_at` (candidate_profile_id, occurred_at)<br>`idx_candidate_job_activity_job_requirement_id` (job_requirement_id) | – | `trg_candidate_job_activity_answer_ai`<br>`trg_candidate_job_activity_code_bi`<br>`trg_candidate_job_activity_code_bu` |

## Administration

Owner: Member A

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `user_account` | One login per person | soft delete (deleted_at) |
| `credential` | Password hash | anonymised |
| `access_role` | The nine actors, and the gig worker rights | kept; closed by status |
| `permission` | Single rights | kept; closed by status |
| `user_role` | Roles of a person | hard delete |
| `role_permission` | Rights of a role | hard delete |
| `consent_record` | Consents with version and time | kept; closed by status |
| `audit_event` | Sensitive actions | append-only |
| `system_error_log` | Technical errors | hard delete |
| `block_list` | Who blocks which person or company | hard delete |
| `identity_verification` | Outcome and token of an identity check | kept; closed by status |
| `retention_rule` | Delete and retention rule of each entity | kept; closed by status |

### Relationships

```mermaid
erDiagram
  user_account |o--o{ audit_event : actor_user_id
  organisation |o--o{ block_list : blocked_organisation_id
  user_account |o--o{ block_list : blocked_user_id
  user_account ||--o{ block_list : blocker_user_id
  user_account ||--o{ consent_record : user_account_id
  user_account ||--o| credential : user_account_id
  user_account ||--o{ identity_verification : user_account_id
  access_role ||--o{ role_permission : access_role_id
  permission ||--o{ role_permission : permission_id
  language |o--o{ user_account : preferred_language_id
  access_role ||--o{ user_role : access_role_id
  user_account ||--o{ user_role : user_account_id
```

Links to other modules: Master data, Organisation and account.

### Columns

#### user_account

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `email` | varchar(254) | Email address | Personal |  |  |  |
| `phone_e164` | varchar(20) | Phone number (E.164) | Personal |  | The person logs in by email and gave no number. |  |
| `phone_country_code` | varchar(8) | Code | Personal |  | There is no phone number. A check links the two. |  |
| `display_name` | varchar(150) | Person name | Personal |  |  |  |
| `account_status` | varchar(30) | Enumeration: account_status | Internal | pending |  |  |
| `preferred_language_id` | bigint unsigned | Identifier | Internal |  | Not chosen: the default language (English) is used. | `language.id` |
| `email_verified` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `phone_verified` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `last_login_at` | datetime | Timestamp, UTC | Internal |  | Never logged in. |  |
| `deleted_at` | datetime | Timestamp, UTC | Internal |  | Not deleted. |  |

#### credential

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `password_hash` | varchar(255) | Free text, at most 255 characters | Sensitive |  |  |  |
| `password_changed_at` | datetime | Timestamp, UTC | Internal |  | Never changed. |  |
| `mfa_enabled` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `is_active` | tinyint(1) | Boolean flag | Internal | 1 |  |  |

#### access_role

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `role_code` | varchar(50) | Code | Internal |  |  |  |
| `role_name` | varchar(100) | Free text, at most 100 characters | Internal |  |  |  |

#### permission

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `permission_code` | varchar(100) | Code | Internal |  |  |  |
| `description` | varchar(255) | Free text, at most 255 characters | Internal |  | Optional text. |  |

#### user_role

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `access_role_id` | bigint unsigned | Identifier | Internal |  |  | `access_role.id` |

#### role_permission

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `access_role_id` | bigint unsigned | Identifier | Internal |  |  | `access_role.id` |
| `permission_id` | bigint unsigned | Identifier | Internal |  |  | `permission.id` |

#### consent_record

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `consent_type` | varchar(80) | Enumeration: consent_type | Internal |  |  |  |
| `consent_version` | varchar(40) | Free text, at most 40 characters | Internal |  |  |  |
| `granted` | tinyint(1) | Boolean flag | Internal |  |  |  |
| `recorded_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `source_ip` | varbinary(16) | Encrypted or binary value | Personal |  | The consent was imported. |  |
| `withdrawn_at` | datetime | Timestamp, UTC | Internal |  | Not withdrawn. |  |

#### audit_event

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `actor_user_id` | bigint unsigned | Identifier | Personal |  | The system did it, or the person was not logged in. | `user_account.id` |
| `action_code` | varchar(100) | Code | Internal |  |  |  |
| `entity_name` | varchar(100) | Free text, at most 100 characters | Internal |  |  |  |
| `entity_id` | bigint unsigned | Number | Internal |  | The action is about no single row, for example a refused page. |  |
| `event_time` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `ip_address` | varbinary(16) | Encrypted or binary value | Personal |  | The system did it. |  |
| `outcome` | varchar(30) | Enumeration: audit_outcome | Internal | success |  |  |
| `details` | json | Structured detail (JSON) | Internal |  | The action needs no more facts. |  |

#### system_error_log

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `error_code` | varchar(80) | Code | Internal |  | The error has no code. |  |
| `message` | varchar(1000) | Free text, at most 1000 characters | Personal |  |  |  |
| `component` | varchar(100) | Free text, at most 100 characters | Internal |  | The error did not name a component. |  |
| `occurred_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `correlation_id` | varchar(100) | Free text, at most 100 characters | Internal |  | The error belongs to no request. |  |

#### block_list

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `blocker_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `blocked_user_id` | bigint unsigned | Identifier | Personal |  | Not applicable: a company is blocked. A check demands exactly one of the two. | `user_account.id` |
| `blocked_organisation_id` | bigint unsigned | Identifier | Internal |  | Not applicable: a person is blocked. A check demands exactly one of the two. | `organisation.id` |
| `reason` | varchar(500) | Free text, at most 500 characters | Personal |  | The person need not give one. |  |

#### identity_verification

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `provider_code` | varchar(80) | Code | Internal |  |  |  |
| `verification_token` | varchar(255) | Free text, at most 255 characters | Sensitive |  |  |  |
| `verification_status` | varchar(30) | Enumeration: verification_status | Internal |  |  |  |
| `verified_at` | datetime | Timestamp, UTC | Internal |  | Not verified (yet). |  |
| `response_reference` | varchar(255) | Free text, at most 255 characters | Sensitive |  | The provider has not answered yet. |  |

#### retention_rule

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `entity_name` | varchar(100) | Free text, at most 100 characters | Internal |  |  |  |
| `delete_type` | varchar(20) | Code | Internal |  |  |  |
| `keep_months` | smallint unsigned | Number | Internal |  | Kept as long as other rows refer to it. |  |
| `rule_text` | varchar(500) | Free text, at most 500 characters | Internal |  |  |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `user_account` | `uq_user_account_email` (email)<br>`idx_user_account_account_status` (account_status)<br>`idx_user_account_display_name` (display_name)<br>`idx_user_account_preferred_language_id` (preferred_language_id) | `chk_user_account_email`: (email = (cast(lower(email) as char charset utf8mb4) collate utf8mb4_bin))<br>`chk_user_account_phone`: ((phone_e164 is null) or ((phone_country_code is not null) and regexp_like(phone_e164,'^[+][1-9][0-9]{6,14}$'))) | `trg_user_account_audit_au`<br>`trg_user_account_code_bi`<br>`trg_user_account_code_bu` |
| `credential` | `uq_credential_user_account_id` (user_account_id) | – | `trg_credential_audit_au` |
| `access_role` | `uq_access_role_role_code` (role_code) | – | – |
| `permission` | `uq_permission_permission_code` (permission_code) | – | – |
| `user_role` | `uq_user_role_user_account_id_access_role_id` (user_account_id, access_role_id)<br>`idx_user_role_access_role_id` (access_role_id) | – | `trg_user_role_audit_ad`<br>`trg_user_role_audit_ai` |
| `role_permission` | `uq_role_permission_access_role_id_permission_id` (access_role_id, permission_id)<br>`idx_role_permission_permission_id` (permission_id) | – | `trg_role_permission_recruiter_bi` |
| `consent_record` | `idx_consent_record_user_account_id_consent_type` (user_account_id, consent_type) | – | `trg_consent_record_code_bi`<br>`trg_consent_record_code_bu` |
| `audit_event` | `idx_audit_event_action_code_event_time` (action_code, event_time)<br>`idx_audit_event_actor_user_id_event_time` (actor_user_id, event_time)<br>`idx_audit_event_entity_name_entity_id` (entity_name, entity_id) | – | `trg_audit_event_append_only_bd`<br>`trg_audit_event_append_only_bu`<br>`trg_audit_event_code_bi`<br>`trg_audit_event_code_bu` |
| `system_error_log` | – | – | – |
| `block_list` | `idx_block_list_blocked_organisation_id` (blocked_organisation_id)<br>`idx_block_list_blocked_user_id` (blocked_user_id)<br>`idx_block_list_blocker_user_id` (blocker_user_id) | `chk_block_target`: (((blocked_user_id is not null) and (blocked_organisation_id is null)) or ((blocked_user_id is null) and (blocked_organisation_id is not null))) | – |
| `identity_verification` | `idx_identity_verification_user_account_id_verification_status` (user_account_id, verification_status) | – | `trg_identity_verification_code_bi`<br>`trg_identity_verification_code_bu` |
| `retention_rule` | `uq_retention_rule_entity_name` (entity_name) | `chk_retention_rule_delete_type`: (delete_type in ('soft','hard','append_only','anonymise')) | – |

## Organisation and account

Owner: Member B

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `organisation` | Employers, clients, consultancies, colleges, with a parent | soft delete (deleted_at) |
| `organisation_detail` | Size, year, description | kept; closed by status |
| `organisation_identifier` | Tax and registration numbers as tokens | kept; closed by status |
| `organisation_location` | Offices | hard delete |
| `organisation_user` | Members and account admins, with dates | kept; closed by status |
| `recruiter_mapping` | Which recruiter works for which company, with dates | kept; closed by status |

### Relationships

```mermaid
erDiagram
  industry |o--o{ organisation : industry_id
  organisation |o--o{ organisation : parent_organisation_id
  language |o--o{ organisation_detail : content_language_id
  organisation ||--o| organisation_detail : organisation_id
  country ||--o{ organisation_identifier : country_id
  organisation ||--o{ organisation_identifier : organisation_id
  city |o--o{ organisation_location : city_id
  organisation ||--o{ organisation_location : organisation_id
  organisation ||--o{ organisation_user : organisation_id
  user_account ||--o{ organisation_user : user_account_id
  organisation ||--o{ recruiter_mapping : organisation_id
  user_account ||--o{ recruiter_mapping : recruiter_user_id
```

Links to other modules: Administration, Master data.

### Columns

#### organisation

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `parent_organisation_id` | bigint unsigned | Identifier | Internal |  | The company has no parent. | `organisation.id` |
| `organisation_name` | varchar(200) | Free text, at most 200 characters | Public |  |  |  |
| `organisation_type` | varchar(40) | Enumeration: organisation_type | Public |  |  |  |
| `website` | varchar(255) | Free text, at most 255 characters | Public |  | The company has none, or did not state it. |  |
| `industry_id` | bigint unsigned | Identifier | Public |  | Not stated. | `industry.id` |
| `verification_status` | varchar(30) | Enumeration: verification_status | Public | pending |  |  |
| `account_status` | varchar(30) | Enumeration: organisation_account_status | Internal | active |  |  |
| `deleted_at` | datetime | Timestamp, UTC | Internal |  | Not deleted. |  |

#### organisation_detail

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Public |  |  | `organisation.id` |
| `about_text` | varchar(4000) | Free text, at most 4000 characters | Public |  | Not written yet. |  |
| `company_size_code` | varchar(60) | Enumeration: company_size | Public |  | Not stated. |  |
| `founded_year` | smallint unsigned | Number | Public |  | Not stated. |  |
| `content_language_id` | bigint unsigned | Identifier | Public |  | The language is not known (rule group 7). | `language.id` |

#### organisation_identifier

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `country_id` | bigint unsigned | Identifier | Internal |  |  | `country.id` |
| `identifier_type` | varchar(50) | Enumeration: organisation_identifier_type | Internal |  |  |  |
| `identifier_token` | varchar(255) | Tax or registration identifier, as a token | Sensitive |  |  |  |
| `verification_status` | varchar(30) | Enumeration: verification_status | Internal | pending |  |  |
| `verified_at` | datetime | Timestamp, UTC | Internal |  | Not verified (yet). |  |

#### organisation_location

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `city_id` | bigint unsigned | Identifier | Internal |  | Not stated, for example a remote job or an alert for all cities. | `city.id` |
| `address_line` | varchar(500) | Free text, at most 500 characters | Internal |  | Unknown; the city is enough for a location. |  |
| `postal_code` | varchar(20) | Code | Internal |  | Unknown. |  |
| `is_head_office` | tinyint(1) | Boolean flag | Internal | 0 |  |  |

#### organisation_user

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `membership_role` | varchar(50) | Enumeration: membership_role | Internal |  |  |  |
| `is_account_admin` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `valid_from` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `valid_to` | datetime | Timestamp, UTC | Internal |  | Still valid. |  |

#### recruiter_mapping

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `recruiter_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `valid_from` | datetime | Timestamp, UTC | Internal |  |  |  |
| `valid_to` | datetime | Timestamp, UTC | Internal |  | Still valid. |  |
| `is_active` | tinyint(1) | Boolean flag | Internal | 1 |  |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `organisation` | `idx_organisation_industry_id` (industry_id)<br>`idx_organisation_organisation_name` (organisation_name)<br>`idx_organisation_parent_organisation_id` (parent_organisation_id) | – | `trg_organisation_audit_au`<br>`trg_organisation_code_bi`<br>`trg_organisation_code_bu` |
| `organisation_detail` | `uq_organisation_detail_organisation_id` (organisation_id)<br>`idx_organisation_detail_content_language_id` (content_language_id) | `chk_organisation_detail_founded_year`: ((founded_year is null) or (founded_year between 1600 and 2100)) | `trg_organisation_detail_code_bi`<br>`trg_organisation_detail_code_bu` |
| `organisation_identifier` | `uq_organisation_identifier_country_id_identifier_type` (country_id, identifier_type, identifier_token)<br>`idx_organisation_identifier_organisation_id` (organisation_id) | – | `trg_organisation_identifier_code_bi`<br>`trg_organisation_identifier_code_bu` |
| `organisation_location` | `idx_organisation_location_city_id` (city_id)<br>`idx_organisation_location_organisation_id` (organisation_id) | – | – |
| `organisation_user` | `uq_organisation_user_organisation_id_user_account_id_valid_from` (organisation_id, user_account_id, valid_from)<br>`idx_organisation_user_user_account_id` (user_account_id) | `chk_org_user_dates`: ((valid_to is null) or (valid_to >= valid_from)) | `trg_organisation_user_code_bi`<br>`trg_organisation_user_code_bu` |
| `recruiter_mapping` | `idx_recruiter_mapping_organisation_id` (organisation_id)<br>`idx_recruiter_mapping_recruiter_user_id_organisation_id` (recruiter_user_id, organisation_id) | `chk_recruiter_dates`: ((valid_to is null) or (valid_to >= valid_from)) | – |

## Gig marketplace

Owner: Member C

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `gig_worker_profile` | Separate profile of a gig worker | kept; closed by status |
| `gig_service` | Services with a rate | hard delete |
| `gig_availability` | Free times | hard delete |
| `gig_request` | A gig with time window and price | kept; closed by status |
| `gig_application` | A worker applies | kept; closed by status |
| `gig_assignment` | Accepted work and its handoff reference | kept; closed by status |
| `gig_earning_reconciliation` | Earnings reported by the fulfilment system | kept; closed by status |
| `gig_worker_list` | Favourites and blacklist | hard delete |
| `gig_rating` | Rating of finished work | kept; closed by status |

### Relationships

```mermaid
erDiagram
  gig_request ||--o{ gig_application : gig_request_id
  gig_worker_profile ||--o{ gig_application : gig_worker_profile_id
  gig_application ||--o| gig_assignment : gig_application_id
  gig_worker_profile ||--o{ gig_availability : gig_worker_profile_id
  gig_assignment ||--o{ gig_earning_reconciliation : gig_assignment_id
  gig_assignment ||--o| gig_rating : gig_assignment_id
  user_account ||--o{ gig_rating : requester_user_id
  user_account ||--o{ gig_request : created_by_user_id
  organisation ||--o{ gig_request : requester_organisation_id
  gig_worker_profile ||--o{ gig_service : gig_worker_profile_id
  gig_worker_profile ||--o{ gig_worker_list : gig_worker_profile_id
  user_account ||--o{ gig_worker_list : requester_user_id
  user_account ||--o| gig_worker_profile : user_account_id
```

Links to other modules: Administration, Organisation and account.

### Columns

#### gig_worker_profile

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `profile_summary` | text | Free text, unbounded: content written by people | Personal |  | Not written yet. |  |
| `default_rate` | decimal(14,2) | Money | Internal |  | Rates are on the single services. |  |
| `currency_code` | char(3) | Code | Internal |  | There is no amount. A check demands a currency as soon as there is one. |  |
| `is_active` | tinyint(1) | Boolean flag | Internal | 1 |  |  |

#### gig_service

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `gig_worker_profile_id` | bigint unsigned | Identifier | Internal |  |  | `gig_worker_profile.id` |
| `service_name` | varchar(180) | Free text, at most 180 characters | Internal |  |  |  |
| `description` | varchar(1000) | Free text, at most 1000 characters | Internal |  | Optional text. |  |
| `charge_rate` | decimal(14,2) | Money | Internal |  |  |  |
| `currency_code` | char(3) | Enumeration: currency | Internal |  |  |  |
| `rate_unit` | varchar(30) | Enumeration: gig_rate_unit | Internal | fixed |  |  |

#### gig_availability

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `gig_worker_profile_id` | bigint unsigned | Identifier | Internal |  |  | `gig_worker_profile.id` |
| `available_from` | datetime | Timestamp, UTC | Internal |  |  |  |
| `available_to` | datetime | Timestamp, UTC | Internal |  |  |  |
| `availability_status` | varchar(30) | Enumeration: gig_availability_status | Internal | available |  |  |

#### gig_request

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `requester_organisation_id` | bigint unsigned | Identifier | Public |  |  | `organisation.id` |
| `created_by_user_id` | bigint unsigned | Identifier | Public |  |  | `user_account.id` |
| `title` | varchar(200) | Free text, at most 200 characters | Public |  |  |  |
| `description` | longtext | Free text, unbounded: content written by people | Public |  |  |  |
| `starts_at` | datetime | Timestamp, UTC | Public |  |  |  |
| `ends_at` | datetime | Timestamp, UTC | Public |  |  |  |
| `pricing_type` | varchar(20) | Enumeration: gig_rate_unit | Public |  |  |  |
| `price_amount` | decimal(14,2) | Money | Public |  |  |  |
| `currency_code` | char(3) | Enumeration: currency | Public |  |  |  |
| `gig_status` | varchar(30) | Enumeration: gig_status | Public | open |  |  |

#### gig_application

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `gig_request_id` | bigint unsigned | Identifier | Internal |  |  | `gig_request.id` |
| `gig_worker_profile_id` | bigint unsigned | Identifier | Internal |  |  | `gig_worker_profile.id` |
| `application_status` | varchar(30) | Enumeration: gig_application_status | Internal | applied |  |  |
| `applied_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `proposed_amount` | decimal(14,2) | Money | Internal |  | The worker accepts the price of the request. |  |
| `currency_code` | char(3) | Code | Internal |  | There is no amount. A check demands a currency as soon as there is one. |  |
| `message` | varchar(1000) | Free text, at most 1000 characters | Personal |  | The worker wrote nothing. |  |

#### gig_assignment

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `gig_application_id` | bigint unsigned | Identifier | Internal |  |  | `gig_application.id` |
| `assignment_status` | varchar(30) | Enumeration: gig_assignment_status | Internal | accepted |  |  |
| `external_handoff_reference` | varchar(255) | Free text, at most 255 characters | Internal |  | Not handed over yet. |  |
| `external_status` | varchar(80) | Enumeration: gig_external_status | Internal |  | Not handed over yet. |  |
| `started_at` | datetime | Timestamp, UTC | Internal |  | The work has not started. |  |
| `completed_at` | datetime | Timestamp, UTC | Internal |  | Not finished yet. |  |

#### gig_earning_reconciliation

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `gig_assignment_id` | bigint unsigned | Identifier | Internal |  |  | `gig_assignment.id` |
| `external_event_reference` | varchar(255) | Free text, at most 255 characters | Internal |  |  |  |
| `estimated_amount` | decimal(14,2) | Money | Internal |  | Not reported by the fulfilment system. |  |
| `total_amount` | decimal(14,2) | Money | Internal |  | Not reported by the fulfilment system yet. |  |
| `projected_amount` | decimal(14,2) | Money | Internal |  | Not reported by the fulfilment system. |  |
| `currency_code` | char(3) | Code | Internal |  |  |  |
| `reconciled_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `source_system` | varchar(80) | Free text, at most 80 characters | Internal |  |  |  |

#### gig_worker_list

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `requester_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `gig_worker_profile_id` | bigint unsigned | Identifier | Internal |  |  | `gig_worker_profile.id` |
| `list_type` | varchar(20) | Enumeration: gig_list_type | Internal |  |  |  |
| `note` | varchar(500) | Free text, at most 500 characters | Personal |  | Optional text. |  |

#### gig_rating

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `gig_assignment_id` | bigint unsigned | Identifier | Internal |  |  | `gig_assignment.id` |
| `requester_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `rating` | tinyint unsigned | Number | Internal |  |  |  |
| `review` | varchar(1000) | Free text, at most 1000 characters | Personal |  | Only stars were given. |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `gig_worker_profile` | `uq_gig_worker_profile_user_account_id` (user_account_id) | `chk_gig_rate`: ((default_rate is null) or (default_rate >= 0))<br>`chk_gig_worker_profile_currency`: ((default_rate is null) or (currency_code is not null)) | – |
| `gig_service` | `idx_gig_service_gig_worker_profile_id` (gig_worker_profile_id) | `chk_gig_service_rate`: (charge_rate >= 0) | `trg_gig_service_code_bi`<br>`trg_gig_service_code_bu` |
| `gig_availability` | `idx_gig_availability_gig_worker_profile_id_available_from` (gig_worker_profile_id, available_from, available_to) | `chk_gig_availability_dates`: (available_to > available_from) | `trg_gig_availability_code_bi`<br>`trg_gig_availability_code_bu` |
| `gig_request` | `idx_gig_request_created_by_user_id` (created_by_user_id)<br>`idx_gig_request_gig_status_starts_at` (gig_status, starts_at)<br>`idx_gig_request_requester_organisation_id` (requester_organisation_id)<br>`idx_gig_request_title` (title) | `chk_gig_pricing_type`: (pricing_type in ('fixed','hourly','daily','project'))<br>`chk_gig_request_dates`: (ends_at > starts_at)<br>`chk_gig_request_price`: (price_amount >= 0) | `trg_gig_request_code_bi`<br>`trg_gig_request_code_bu`<br>`trg_gig_request_window_bu` |
| `gig_application` | `uq_gig_application_gig_request_id_gig_worker_profile_id` (gig_request_id, gig_worker_profile_id)<br>`idx_gig_application_gig_worker_profile_id` (gig_worker_profile_id) | `chk_gig_application_currency`: ((proposed_amount is null) or (currency_code is not null)) | `trg_gig_application_code_bi`<br>`trg_gig_application_code_bu` |
| `gig_assignment` | `uq_gig_assignment_external_handoff_reference` (external_handoff_reference)<br>`uq_gig_assignment_gig_application_id` (gig_application_id) | – | `trg_gig_assignment_code_bi`<br>`trg_gig_assignment_code_bu`<br>`trg_gig_assignment_overlap_bi` |
| `gig_earning_reconciliation` | `uq_gig_earning_reconciliation_external_event_reference` (external_event_reference)<br>`idx_gig_earning_reconciliation_gig_assignment_id` (gig_assignment_id) | – | – |
| `gig_worker_list` | `uq_gig_worker_list_requester_user_id_gig_worker_profile_id` (requester_user_id, gig_worker_profile_id, list_type)<br>`idx_gig_worker_list_gig_worker_profile_id` (gig_worker_profile_id) | `chk_gig_list_type`: (list_type in ('favourite','blacklist')) | `trg_gig_worker_list_code_bi`<br>`trg_gig_worker_list_code_bu` |
| `gig_rating` | `uq_gig_rating_gig_assignment_id` (gig_assignment_id)<br>`idx_gig_rating_requester_user_id` (requester_user_id) | `chk_gig_rating`: (rating between 1 and 5) | – |

## Licences, seats, devices and sessions

Owner: Member A

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `subscription_licence` | Licence with its limits | kept; closed by status |
| `licence_seat` | Who has a seat | kept; closed by status |
| `registered_device` | Devices of a person | kept; closed by status |
| `user_session` | Open and closed sessions | hard delete after 12 months |
| `login_attempt` | Every login attempt | append-only |

### Relationships

```mermaid
erDiagram
  subscription_licence ||--o{ licence_seat : subscription_licence_id
  user_account ||--o{ licence_seat : user_account_id
  user_account |o--o{ login_attempt : user_account_id
  user_account ||--o{ registered_device : user_account_id
  organisation ||--o{ subscription_licence : organisation_id
  subscription_plan ||--o{ subscription_licence : subscription_plan_id
  registered_device ||--o{ user_session : registered_device_id
  user_account ||--o{ user_session : user_account_id
```

Links to other modules: Administration, Organisation and account, Subscriptions, wallet, payments and download history.

### Columns

#### subscription_licence

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `subscription_plan_id` | bigint unsigned | Identifier | Internal |  |  | `subscription_plan.id` |
| `max_users` | int | Number | Internal |  |  |  |
| `max_devices_per_user` | int | Number | Internal |  |  |  |
| `licence_status` | varchar(30) | Enumeration: licence_status | Internal | active |  |  |

#### licence_seat

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `subscription_licence_id` | bigint unsigned | Identifier | Internal |  |  | `subscription_licence.id` |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `assigned_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `released_at` | datetime | Timestamp, UTC | Internal |  | The seat is in use. |  |

#### registered_device

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `device_fingerprint_hash` | varchar(255) | Free text, at most 255 characters | Sensitive |  |  |  |
| `device_name` | varchar(150) | Free text, at most 150 characters | Personal |  | The browser did not say what it is. |  |
| `registered_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `revoked_at` | datetime | Timestamp, UTC | Internal |  | Not revoked. |  |

#### user_session

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `registered_device_id` | bigint unsigned | Identifier | Internal |  |  | `registered_device.id` |
| `started_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `last_activity_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `ended_at` | datetime | Timestamp, UTC | Internal |  | Still open, or revoked instead. |  |
| `revoked_at` | datetime | Timestamp, UTC | Internal |  | Not revoked. |  |
| `session_token_hash` | varchar(255) | Free text, at most 255 characters | Sensitive |  |  |  |

#### login_attempt

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  | The email address belongs to no account. | `user_account.id` |
| `attempted_email` | varchar(254) | Email address | Personal |  | Known account: the person is in user_account_id. |  |
| `attempted_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `success` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `ip_address` | varbinary(16) | Encrypted or binary value | Personal |  | The system did it. |  |
| `failure_reason` | varchar(120) | Free text, at most 120 characters | Internal |  | The login worked. |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `subscription_licence` | `idx_subscription_licence_organisation_id` (organisation_id)<br>`idx_subscription_licence_subscription_plan_id` (subscription_plan_id) | `chk_licence_devices`: (max_devices_per_user > 0)<br>`chk_licence_users`: (max_users > 0) | `trg_subscription_licence_code_bi`<br>`trg_subscription_licence_code_bu` |
| `licence_seat` | `idx_licence_seat_subscription_licence_id_released_at` (subscription_licence_id, released_at)<br>`idx_licence_seat_user_account_id` (user_account_id) | – | `trg_licence_seat_limit_bi` |
| `registered_device` | `uq_registered_device_user_account_id_device_fingerprint_hash` (user_account_id, device_fingerprint_hash) | – | `trg_registered_device_audit_au` |
| `user_session` | `uq_user_session_session_token_hash` (session_token_hash)<br>`idx_user_session_registered_device_id` (registered_device_id)<br>`idx_user_session_user_account_id_ended_at_revoked_at` (user_account_id, ended_at, revoked_at) | `chk_user_session_dates`: ((last_activity_at >= started_at) and ((ended_at is null) or (ended_at >= started_at))) | `trg_user_session_activity_ai`<br>`trg_user_session_audit_au`<br>`trg_user_session_closed_bu`<br>`trg_user_session_limit_bi` |
| `login_attempt` | `idx_login_attempt_user_account_id` (user_account_id) | – | `trg_login_attempt_append_only_bd`<br>`trg_login_attempt_append_only_bu` |

## Sourcing and consultant requests

Owner: Member B

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `sourcing_request` | A consultant asks to source for a job | kept; closed by status |
| `sourcing_shortlist` | People a consultant proposes | kept; closed by status |
| `outreach_batch` | One bulk message | kept; closed by status |
| `outreach_recipient` | Its recipients | kept; closed by status |

### Relationships

```mermaid
erDiagram
  user_account ||--o{ outreach_batch : created_by_user_id
  organisation ||--o{ outreach_batch : organisation_id
  candidate_profile ||--o{ outreach_recipient : candidate_profile_id
  outreach_batch ||--o{ outreach_recipient : outreach_batch_id
  user_account |o--o{ sourcing_request : consultant_user_id
  job_requirement ||--o{ sourcing_request : job_requirement_id
  user_account ||--o{ sourcing_request : requesting_user_id
  user_account ||--o{ sourcing_shortlist : added_by_user_id
  candidate_profile ||--o{ sourcing_shortlist : candidate_profile_id
  employer_shortlist |o--o{ sourcing_shortlist : employer_shortlist_id
  sourcing_request ||--o{ sourcing_shortlist : sourcing_request_id
```

Links to other modules: Administration, Jobs and Applications, Organisation and account, Profile.

### Columns

#### sourcing_request

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_requirement_id` | bigint unsigned | Identifier | Internal |  |  | `job_requirement.id` |
| `requesting_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `consultant_user_id` | bigint unsigned | Identifier | Personal |  | The company asks all consultants; nobody has taken it. | `user_account.id` |
| `request_status` | varchar(30) | Enumeration: sourcing_request_status | Internal | open |  |  |
| `request_message` | varchar(1000) | Free text, at most 1000 characters | Personal |  | Optional text. |  |
| `responded_at` | datetime | Timestamp, UTC | Internal |  | Not answered yet. |  |

#### sourcing_shortlist

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `sourcing_request_id` | bigint unsigned | Identifier | Internal |  |  | `sourcing_request.id` |
| `employer_shortlist_id` | bigint unsigned | Identifier | Internal |  | The company has not put the person on its own shortlist yet. | `employer_shortlist.id` |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `added_by_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `shortlist_status` | varchar(30) | Enumeration: sourcing_shortlist_status | Internal | proposed |  |  |

#### outreach_batch

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `created_by_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `batch_status` | varchar(30) | Enumeration: outreach_batch_status | Internal | queued |  |  |
| `channel_code` | varchar(30) | Enumeration: message_channel | Internal |  |  |  |
| `scheduled_at` | datetime | Timestamp, UTC | Internal |  | Sent at once. |  |
| `completed_at` | datetime | Timestamp, UTC | Internal |  | Not finished yet. |  |

#### outreach_recipient

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `outreach_batch_id` | bigint unsigned | Identifier | Internal |  |  | `outreach_batch.id` |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `delivery_status` | varchar(30) | Enumeration: outreach_delivery_status | Internal | pending |  |  |
| `delivered_at` | datetime | Timestamp, UTC | Internal |  | Not delivered (yet). |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `sourcing_request` | `idx_sourcing_request_consultant_user_id_request_status` (consultant_user_id, request_status)<br>`idx_sourcing_request_job_requirement_id` (job_requirement_id)<br>`idx_sourcing_request_requesting_user_id` (requesting_user_id) | – | `trg_sourcing_request_code_bi`<br>`trg_sourcing_request_code_bu`<br>`trg_sourcing_request_open_bi` |
| `sourcing_shortlist` | `idx_sourcing_shortlist_added_by_user_id` (added_by_user_id)<br>`idx_sourcing_shortlist_candidate_profile_id` (candidate_profile_id)<br>`idx_sourcing_shortlist_employer_shortlist_id` (employer_shortlist_id)<br>`idx_sourcing_shortlist_sourcing_request_id` (sourcing_request_id) | – | `trg_sourcing_shortlist_blocked_bi`<br>`trg_sourcing_shortlist_code_bi`<br>`trg_sourcing_shortlist_code_bu`<br>`trg_sourcing_shortlist_open_bi` |
| `outreach_batch` | `idx_outreach_batch_created_by_user_id` (created_by_user_id)<br>`idx_outreach_batch_organisation_id` (organisation_id) | – | `trg_outreach_batch_code_bi`<br>`trg_outreach_batch_code_bu` |
| `outreach_recipient` | `uq_outreach_recipient_outreach_batch_id_candidate_profile_id` (outreach_batch_id, candidate_profile_id)<br>`idx_outreach_recipient_candidate_profile_id` (candidate_profile_id) | – | `trg_outreach_recipient_blocked_bi`<br>`trg_outreach_recipient_code_bi`<br>`trg_outreach_recipient_code_bu` |

## Subscriptions, wallet, payments and download history

Owner: Member C

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `subscription_plan` | Plans | switched off, never deleted |
| `plan_entitlement` | What a plan includes | kept; closed by status |
| `subscription_period` | Paid periods and renewals | kept; closed by status |
| `payment_order` | Payments | never deleted |
| `invoice` | Invoices | never deleted |
| `payment_refund` | Refunds | never deleted |
| `wallet` | One wallet per person | kept; closed by status |
| `wallet_ledger` | Every movement of money | append-only |
| `credit_consumption` | What credits were used for | append-only |
| `profile_download_history` | Who downloaded which profile, and the ledger entry | append-only |

### Relationships

```mermaid
erDiagram
  user_account ||--o{ credit_consumption : actor_user_id
  wallet ||--o{ credit_consumption : wallet_id
  payment_order ||--o| invoice : payment_order_id
  subscription_period |o--o{ payment_order : subscription_period_id
  user_account ||--o{ payment_order : user_account_id
  payment_order ||--o{ payment_refund : payment_order_id
  subscription_plan ||--o{ plan_entitlement : subscription_plan_id
  user_account ||--o{ profile_download_history : actor_user_id
  candidate_profile ||--o{ profile_download_history : candidate_profile_id
  organisation |o--o{ profile_download_history : organisation_id
  wallet_ledger |o--o{ profile_download_history : wallet_ledger_id
  subscription_period |o--o{ subscription_period : renewed_from_id
  subscription_licence ||--o{ subscription_period : subscription_licence_id
  user_account ||--o| wallet : user_account_id
  wallet_ledger |o--o{ wallet_ledger : original_entry_id
  wallet ||--o{ wallet_ledger : wallet_id
```

Links to other modules: Administration, Licences, seats, devices and sessions, Organisation and account, Profile.

### Columns

#### subscription_plan

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `plan_code` | varchar(50) | Code | Public |  |  |  |
| `plan_name` | varchar(120) | Free text, at most 120 characters | Public |  |  |  |
| `billing_period` | varchar(30) | Free text, at most 30 characters | Public |  |  |  |
| `price_amount` | decimal(14,2) | Money | Public | 0.00 |  |  |
| `currency_code` | char(3) | Code | Public |  |  |  |
| `is_active` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### plan_entitlement

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `subscription_plan_id` | bigint unsigned | Identifier | Public |  |  | `subscription_plan.id` |
| `entitlement_code` | varchar(80) | Code | Public |  |  |  |
| `entitlement_value` | varchar(255) | Free text, at most 255 characters | Public |  |  |  |

#### subscription_period

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `subscription_licence_id` | bigint unsigned | Identifier | Internal |  |  | `subscription_licence.id` |
| `starts_at` | datetime | Timestamp, UTC | Internal |  |  |  |
| `ends_at` | datetime | Timestamp, UTC | Internal |  |  |  |
| `subscription_status` | varchar(30) | Enumeration: subscription_status | Internal | active |  |  |
| `renewed_from_id` | bigint unsigned | Identifier | Internal |  | The first period of a licence. | `subscription_period.id` |
| `cancelled_at` | datetime | Timestamp, UTC | Internal |  | Not cancelled. |  |

#### payment_order

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `subscription_period_id` | bigint unsigned | Identifier | Internal |  | Not applicable: a wallet recharge. | `subscription_period.id` |
| `gateway_code` | varchar(60) | Code | Internal |  |  |  |
| `gateway_reference` | varchar(255) | Free text, at most 255 characters | Sensitive |  |  |  |
| `amount` | decimal(14,2) | Money | Internal |  |  |  |
| `currency_code` | char(3) | Enumeration: currency | Internal |  |  |  |
| `payment_status` | varchar(30) | Enumeration: payment_status | Internal | initiated |  |  |
| `idempotency_key` | varchar(120) | Free text, at most 120 characters | Sensitive |  |  |  |
| `paid_at` | datetime | Timestamp, UTC | Internal |  | Not paid. |  |

#### invoice

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `payment_order_id` | bigint unsigned | Identifier | Internal |  |  | `payment_order.id` |
| `invoice_number` | varchar(80) | Free text, at most 80 characters | Internal |  |  |  |
| `issued_at` | datetime | Timestamp, UTC | Internal |  |  |  |
| `total_amount` | decimal(14,2) | Money | Internal |  |  |  |
| `currency_code` | char(3) | Code | Internal |  |  |  |
| `invoice_status` | varchar(30) | Enumeration: invoice_status | Internal | issued |  |  |

#### payment_refund

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `payment_order_id` | bigint unsigned | Identifier | Internal |  |  | `payment_order.id` |
| `gateway_refund_reference` | varchar(255) | Free text, at most 255 characters | Sensitive |  | The gateway has not answered yet. |  |
| `refund_amount` | decimal(14,2) | Money | Internal |  |  |  |
| `currency_code` | char(3) | Enumeration: currency | Internal |  |  |  |
| `refund_status` | varchar(30) | Enumeration: refund_status | Internal | requested |  |  |
| `requested_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `processed_at` | datetime | Timestamp, UTC | Internal |  | Not processed yet. |  |

#### wallet

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `currency_code` | char(3) | Enumeration: currency | Internal |  |  |  |
| `wallet_status` | varchar(30) | Enumeration: wallet_status | Internal | active |  |  |

#### wallet_ledger

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `wallet_id` | bigint unsigned | Identifier | Internal |  |  | `wallet.id` |
| `entry_type` | varchar(30) | Enumeration: wallet_entry_type | Internal |  |  |  |
| `amount` | decimal(14,2) | Money | Internal |  |  |  |
| `currency_code` | char(3) | Enumeration: currency | Internal |  |  |  |
| `reference_type` | varchar(60) | Code | Internal |  | A manual entry refers to no row. |  |
| `reference_id` | bigint unsigned | Number | Internal |  | A manual entry refers to no row. |  |
| `idempotency_key` | varchar(120) | Free text, at most 120 characters | Sensitive |  |  |  |
| `original_entry_id` | bigint unsigned | Identifier | Internal |  | Not applicable: only a reversal refers to another entry. A check demands it there. | `wallet_ledger.id` |
| `entry_time` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |

#### credit_consumption

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `wallet_id` | bigint unsigned | Identifier | Internal |  |  | `wallet.id` |
| `actor_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `usage_type` | varchar(40) | Enumeration: credit_usage_type | Internal |  |  |  |
| `credits_used` | decimal(12,2) | Number, fixed precision | Internal |  |  |  |
| `reference_type` | varchar(60) | Code | Internal |  | A manual entry refers to no row. |  |
| `reference_id` | bigint unsigned | Number | Internal |  | A manual entry refers to no row. |  |
| `consumed_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |

#### profile_download_history

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Identifier | Personal |  |  | `candidate_profile.id` |
| `actor_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `organisation_id` | bigint unsigned | Identifier | Internal |  | The person acts alone, for example a consultant. | `organisation.id` |
| `wallet_ledger_id` | bigint unsigned | Identifier | Internal |  | The download was free, for example an own applicant. | `wallet_ledger.id` |
| `downloaded_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `purpose` | varchar(255) | Free text, at most 255 characters | Internal |  | Not stated. |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `subscription_plan` | `uq_subscription_plan_plan_code` (plan_code) | `chk_plan_price`: (price_amount >= 0) | – |
| `plan_entitlement` | `uq_plan_entitlement_subscription_plan_id_entitlement_code` (subscription_plan_id, entitlement_code) | – | – |
| `subscription_period` | `idx_subscription_period_renewed_from_id` (renewed_from_id)<br>`idx_subscription_period_subscription_licence_id_starts_at` (subscription_licence_id, starts_at, ends_at) | `chk_subscription_dates`: (ends_at > starts_at) | `trg_subscription_period_code_bi`<br>`trg_subscription_period_code_bu`<br>`trg_subscription_period_overlap_bi`<br>`trg_subscription_period_overlap_bu` |
| `payment_order` | `uq_payment_order_gateway_reference` (gateway_reference)<br>`uq_payment_order_idempotency_key` (idempotency_key)<br>`idx_payment_order_subscription_period_id` (subscription_period_id)<br>`idx_payment_order_user_account_id` (user_account_id) | `chk_payment_amount`: (amount >= 0) | `trg_payment_order_code_bi`<br>`trg_payment_order_code_bu`<br>`trg_payment_order_final_bu`<br>`trg_payment_order_keep_bd` |
| `invoice` | `uq_invoice_invoice_number` (invoice_number)<br>`uq_invoice_payment_order_id` (payment_order_id) | – | `trg_invoice_code_bi`<br>`trg_invoice_code_bu`<br>`trg_invoice_keep_bd` |
| `payment_refund` | `uq_payment_refund_gateway_refund_reference` (gateway_refund_reference)<br>`idx_payment_refund_payment_order_id` (payment_order_id) | `chk_refund_amount`: (refund_amount > 0) | `trg_payment_refund_code_bi`<br>`trg_payment_refund_code_bu`<br>`trg_payment_refund_keep_bd` |
| `wallet` | `uq_wallet_user_account_id` (user_account_id) | – | `trg_wallet_code_bi`<br>`trg_wallet_code_bu` |
| `wallet_ledger` | `uq_wallet_ledger_idempotency_key` (idempotency_key)<br>`idx_wallet_ledger_original_entry_id` (original_entry_id)<br>`idx_wallet_ledger_wallet_id_entry_time` (wallet_id, entry_time) | `chk_wallet_entry_amount`: (amount > 0)<br>`chk_wallet_ledger_reversal`: ((entry_type <> 'reversal') or (original_entry_id is not null)) | `trg_wallet_ledger_append_only_bd`<br>`trg_wallet_ledger_append_only_bu`<br>`trg_wallet_ledger_balance_bi`<br>`trg_wallet_ledger_code_bi`<br>`trg_wallet_ledger_code_bu` |
| `credit_consumption` | `idx_credit_consumption_actor_user_id` (actor_user_id)<br>`idx_credit_consumption_wallet_id` (wallet_id) | `chk_credit_used`: (credits_used > 0) | `trg_credit_consumption_append_only_bd`<br>`trg_credit_consumption_append_only_bu`<br>`trg_credit_consumption_code_bi`<br>`trg_credit_consumption_code_bu` |
| `profile_download_history` | `idx_profile_download_history_actor_user_id` (actor_user_id)<br>`idx_profile_download_history_candidate_profile_id_downloaded_at` (candidate_profile_id, downloaded_at)<br>`idx_profile_download_history_organisation_id` (organisation_id)<br>`idx_profile_download_history_wallet_ledger_id` (wallet_ledger_id) | – | `trg_profile_download_history_activity_ai`<br>`trg_profile_download_history_append_only_bd`<br>`trg_profile_download_history_append_only_bu`<br>`trg_profile_download_history_blocked_bi` |

## Notifications, preferences and community

Owner: Team

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `user_preference` | Channels, language, privacy | kept; closed by status |
| `job_alert_preference` | Job alerts | switched off |
| `notification` | A message | hard delete after 12 months |
| `notification_delivery` | Its delivery to each person and channel | hard delete after 12 months |
| `community_post` | Posts | hidden by status |
| `community_reaction` | Reactions | hard delete |
| `support_ticket` | Support tickets | kept; closed by status |
| `faq` | Questions and answers | switched off |
| `referral_event` | Referrals | kept; closed by status |
| `external_event` | Events received from other systems | kept; closed by status |
| `external_reference` | Ids of our rows in other systems | kept; closed by status |
| `company_data_reference` | Company ratings and salary data with source | kept; closed by status |
| `social_share_event` | Shares to social networks | added only |

### Relationships

```mermaid
erDiagram
  language |o--o{ community_post : content_language_id
  user_account ||--o{ community_post : user_account_id
  community_post ||--o{ community_reaction : community_post_id
  user_account ||--o{ community_reaction : user_account_id
  organisation ||--o{ company_data_reference : organisation_id
  language |o--o{ faq : language_id
  city |o--o{ job_alert_preference : city_id
  job_role |o--o{ job_alert_preference : job_role_id
  user_account ||--o{ job_alert_preference : user_account_id
  language |o--o{ notification : language_id
  notification ||--o{ notification_delivery : notification_id
  user_account ||--o{ notification_delivery : user_account_id
  user_account |o--o{ referral_event : referred_user_id
  user_account ||--o{ referral_event : referrer_user_id
  user_account ||--o{ social_share_event : user_account_id
  user_account |o--o{ support_ticket : assigned_to_user_id
  user_account ||--o{ support_ticket : user_account_id
  language |o--o{ user_preference : language_id
  user_account ||--o| user_preference : user_account_id
```

Links to other modules: Administration, Master data, Organisation and account.

### Columns

#### user_preference

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `language_id` | bigint unsigned | Identifier | Internal |  | Not stated: the default language (English) is used. | `language.id` |
| `profile_visibility` | varchar(30) | Enumeration: visibility | Internal | private |  |  |
| `email_enabled` | tinyint(1) | Boolean flag | Internal | 1 |  |  |
| `sms_enabled` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `push_enabled` | tinyint(1) | Boolean flag | Internal | 1 |  |  |
| `privacy_settings` | json | Structured detail (JSON) | Personal |  | Not changed: the strict defaults of the application are used. |  |

#### job_alert_preference

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `keyword` | varchar(180) | Free text, at most 180 characters | Internal |  | The alert uses role and city only. |  |
| `city_id` | bigint unsigned | Identifier | Internal |  | Not stated, for example a remote job or an alert for all cities. | `city.id` |
| `job_role_id` | bigint unsigned | Identifier | Internal |  | Not stated, or an alert for all roles. | `job_role.id` |
| `frequency_code` | varchar(30) | Enumeration: alert_frequency | Internal | daily |  |  |
| `is_active` | tinyint(1) | Boolean flag | Internal | 1 |  |  |

#### notification

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `notification_type` | varchar(60) | Code | Internal |  |  |  |
| `title` | varchar(200) | Free text, at most 200 characters | Internal |  |  |  |
| `payload` | json | Structured detail (JSON) | Personal |  | The title says everything. |  |
| `language_id` | bigint unsigned | Identifier | Internal |  | Not stated: the default language (English) is used. | `language.id` |

#### notification_delivery

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `notification_id` | bigint unsigned | Identifier | Internal |  |  | `notification.id` |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `provider_code` | varchar(60) | Code | Internal |  |  |  |
| `delivery_status` | varchar(30) | Enumeration: delivery_status | Internal | queued |  |  |
| `provider_reference` | varchar(255) | Free text, at most 255 characters | Internal |  | Not sent yet, or an in-app message. |  |
| `attempt_count` | int | Number | Internal | 0 |  |  |
| `queued_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `delivered_at` | datetime | Timestamp, UTC | Internal |  | Not delivered (yet). |  |

#### community_post

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `post_text` | text | Free text, unbounded: content written by people | Personal |  |  |  |
| `content_language_id` | bigint unsigned | Identifier | Internal |  | The language is not known (rule group 7). | `language.id` |
| `post_status` | varchar(30) | Enumeration: post_status | Internal | published |  |  |

#### community_reaction

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `community_post_id` | bigint unsigned | Identifier | Internal |  |  | `community_post.id` |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `reaction_type` | varchar(30) | Enumeration: reaction_type | Internal |  |  |  |

#### support_ticket

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `subject` | varchar(200) | Free text, at most 200 characters | Personal |  |  |  |
| `description` | text | Free text, unbounded: content written by people | Personal |  |  |  |
| `ticket_status` | varchar(30) | Enumeration: ticket_status | Personal | open |  |  |
| `priority_code` | varchar(20) | Enumeration: ticket_priority | Personal | normal |  |  |
| `assigned_to_user_id` | bigint unsigned | Identifier | Personal |  | Nobody has taken the ticket yet. | `user_account.id` |
| `resolved_at` | datetime | Timestamp, UTC | Personal |  | Not answered yet. |  |

#### faq

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Public | auto |  |  |
| `question` | varchar(500) | Free text, at most 500 characters | Public |  |  |  |
| `answer` | text | Free text, unbounded: content written by people | Public |  |  |  |
| `language_id` | bigint unsigned | Identifier | Public |  | Not stated: the default language (English) is used. | `language.id` |
| `category` | varchar(100) | Free text, at most 100 characters | Public |  | A general question. |  |
| `is_published` | tinyint(1) | Boolean flag | Public | 1 |  |  |

#### referral_event

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `referrer_user_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `referred_user_id` | bigint unsigned | Identifier | Personal |  | The invited person has not registered yet. | `user_account.id` |
| `referral_code` | varchar(80) | Code | Internal |  |  |  |
| `referral_status` | varchar(30) | Enumeration: referral_status | Internal | created |  |  |
| `occurred_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |

#### external_event

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `source_system` | varchar(80) | Free text, at most 80 characters | Internal |  |  |  |
| `external_event_id` | varchar(255) | Free text, at most 255 characters | Internal |  |  |  |
| `event_type` | varchar(100) | Code | Internal |  |  |  |
| `processing_status` | varchar(30) | Enumeration: external_event_status | Internal | received |  |  |
| `received_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |
| `processed_at` | datetime | Timestamp, UTC | Internal |  | Not processed yet. |  |
| `payload_reference` | varchar(500) | Free text, at most 500 characters | Internal |  | The payload was not kept. |  |
| `error_message` | varchar(1000) | Free text, at most 1000 characters | Internal |  | There was no error. |  |

#### external_reference

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `entity_name` | varchar(100) | Free text, at most 100 characters | Internal |  |  |  |
| `internal_entity_id` | bigint unsigned | Number | Internal |  |  |  |
| `source_system` | varchar(80) | Free text, at most 80 characters | Internal |  |  |  |
| `external_id` | varchar(255) | Free text, at most 255 characters | Internal |  |  |  |
| `source_updated_at` | datetime | Timestamp, UTC | Internal |  | The other system does not say when it changed. |  |
| `last_synced_at` | datetime | Timestamp, UTC | Internal |  | Not synchronised yet. |  |

#### company_data_reference

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Identifier | Internal |  |  | `organisation.id` |
| `reference_type` | varchar(40) | Enumeration: company_reference_type | Internal |  |  |  |
| `source_name` | varchar(120) | Free text, at most 120 characters | Internal |  |  |  |
| `source_reference` | varchar(255) | Free text, at most 255 characters | Internal |  | The source gave no reference. |  |
| `rating_value` | decimal(5,2) | Number, fixed precision | Internal |  | Not applicable: a salary row. |  |
| `salary_min` | decimal(14,2) | Money | Internal |  | Not applicable: a rating row. |  |
| `salary_max` | decimal(14,2) | Money | Internal |  | Not applicable: a rating row, or no upper limit. |  |
| `currency_code` | char(3) | Code | Internal |  | There is no amount. A check demands a currency as soon as there is one. |  |
| `refreshed_at` | datetime | Timestamp, UTC | Internal |  |  |  |

#### social_share_event

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `user_account_id` | bigint unsigned | Identifier | Personal |  |  | `user_account.id` |
| `entity_type` | varchar(50) | Code | Internal |  |  |  |
| `entity_id` | bigint unsigned | Number | Internal |  |  |  |
| `destination_code` | varchar(50) | Code | Internal |  |  |  |
| `shared_at` | datetime | Timestamp, UTC | Internal | CURRENT_TIMESTAMP |  |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `user_preference` | `uq_user_preference_user_account_id` (user_account_id)<br>`idx_user_preference_language_id` (language_id) | – | `trg_user_preference_code_bi`<br>`trg_user_preference_code_bu` |
| `job_alert_preference` | `idx_job_alert_preference_city_id` (city_id)<br>`idx_job_alert_preference_job_role_id` (job_role_id)<br>`idx_job_alert_preference_user_account_id` (user_account_id) | – | `trg_job_alert_preference_code_bi`<br>`trg_job_alert_preference_code_bu` |
| `notification` | `idx_notification_language_id` (language_id) | – | – |
| `notification_delivery` | `idx_notification_delivery_notification_id` (notification_id)<br>`idx_notification_delivery_user_account_id_delivery_status` (user_account_id, delivery_status, queued_at) | – | `trg_notification_delivery_code_bi`<br>`trg_notification_delivery_code_bu` |
| `community_post` | `idx_community_post_content_language_id` (content_language_id)<br>`idx_community_post_user_account_id` (user_account_id) | – | `trg_community_post_code_bi`<br>`trg_community_post_code_bu` |
| `community_reaction` | `uq_community_reaction_community_post_id_user_account_id` (community_post_id, user_account_id, reaction_type)<br>`idx_community_reaction_user_account_id` (user_account_id) | – | `trg_community_reaction_code_bi`<br>`trg_community_reaction_code_bu` |
| `support_ticket` | `idx_support_ticket_assigned_to_user_id` (assigned_to_user_id)<br>`idx_support_ticket_user_account_id` (user_account_id) | – | `trg_support_ticket_code_bi`<br>`trg_support_ticket_code_bu` |
| `faq` | `idx_faq_language_id` (language_id) | – | – |
| `referral_event` | `idx_referral_event_referred_user_id` (referred_user_id)<br>`idx_referral_event_referrer_user_id` (referrer_user_id) | – | `trg_referral_event_code_bi`<br>`trg_referral_event_code_bu` |
| `external_event` | `uq_external_event_source_system_external_event_id` (source_system, external_event_id) | – | `trg_external_event_code_bi`<br>`trg_external_event_code_bu` |
| `external_reference` | `uq_external_reference_source_system_entity_name_external_id` (source_system, entity_name, external_id)<br>`idx_external_reference_entity_name_internal_entity_id` (entity_name, internal_entity_id) | – | – |
| `company_data_reference` | `idx_company_data_reference_organisation_id` (organisation_id) | `chk_company_data_reference_salary`: (((salary_min is null) and (salary_max is null)) or ((currency_code is not null) and ((salary_max is null) or (salary_min is null) or (salary_max >= salary_min)))) | `trg_company_data_reference_code_bi`<br>`trg_company_data_reference_code_bu` |
| `social_share_event` | `idx_social_share_event_user_account_id` (user_account_id) | – | – |

## Analytics layer and reporting marts

Owner: Team

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `dim_date` | Calendar | rebuilt |
| `dim_job` | Jobs, SCD type 2 | versioned |
| `dim_organisation` | Companies, SCD type 2 | versioned |
| `dim_candidate` | Candidates without a name, SCD type 2 | versioned |
| `fact_application` | One row per application | rebuilt |
| `fact_gig` | One row per gig assignment | rebuilt |
| `agg_application_month` | Applications by month and status | rebuilt |
| `agg_organisation_month` | Applications by company and month | rebuilt |
| `agg_gig_month` | Gigs by month | rebuilt |
| `agg_kpi_day` | KPI values by day | rebuilt |

### Relationships

```mermaid
erDiagram
  dim_organisation ||--o{ agg_organisation_month : organisation_key
  dim_date ||--o{ fact_application : applied_date_key
  dim_candidate ||--o{ fact_application : candidate_key
  dim_job ||--o{ fact_application : job_key
  dim_organisation ||--o{ fact_application : organisation_key
  dim_date |o--o{ fact_gig : completed_date_key
  dim_organisation ||--o{ fact_gig : organisation_key
```

### Columns

#### dim_date

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `date_key` | int | Identifier | Public |  |  |  |
| `full_date` | date | Date | Public |  |  |  |
| `calendar_year` | smallint | Number | Public |  |  |  |
| `calendar_quarter` | tinyint | Number | Public |  |  |  |
| `calendar_month` | tinyint | Number | Public |  |  |  |
| `month_name` | varchar(20) | Free text, at most 20 characters | Public |  |  |  |
| `day_of_month` | tinyint | Number | Public |  |  |  |
| `day_of_week` | tinyint | Number | Public |  |  |  |

#### dim_job

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `job_key` | bigint unsigned | Identifier | Internal | auto |  |  |
| `job_requirement_id` | bigint unsigned | Number | Internal |  |  |  |
| `job_title` | varchar(200) | Free text, at most 200 characters | Internal |  |  |  |
| `job_role_name` | varchar(150) | Free text, at most 150 characters | Internal |  | Unknown in the source row. |  |
| `industry_name` | varchar(150) | Free text, at most 150 characters | Internal |  | Unknown in the source row. |  |
| `employment_type_name` | varchar(100) | Free text, at most 100 characters | Internal |  | Unknown in the source row. |  |
| `effective_from` | datetime | Timestamp, UTC | Internal |  |  |  |
| `effective_to` | datetime | Timestamp, UTC | Internal |  | This is the current version. |  |
| `is_current` | tinyint(1) | Boolean flag | Internal | 1 |  |  |

#### dim_organisation

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `organisation_key` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_id` | bigint unsigned | Number | Internal |  |  |  |
| `organisation_name` | varchar(200) | Free text, at most 200 characters | Internal |  |  |  |
| `industry_name` | varchar(150) | Free text, at most 150 characters | Internal |  | Unknown in the source row. |  |
| `effective_from` | datetime | Timestamp, UTC | Internal |  |  |  |
| `effective_to` | datetime | Timestamp, UTC | Internal |  | This is the current version. |  |
| `is_current` | tinyint(1) | Boolean flag | Internal | 1 |  |  |

#### dim_candidate

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `candidate_key` | bigint unsigned | Identifier | Internal | auto |  |  |
| `candidate_profile_id` | bigint unsigned | Number | Personal |  |  |  |
| `experience_band` | varchar(40) | Free text, at most 40 characters | Internal |  | Unknown in the source row. |  |
| `city_name` | varchar(150) | Free text, at most 150 characters | Internal |  | The candidate stated no city. |  |
| `effective_from` | datetime | Timestamp, UTC | Internal |  |  |  |
| `effective_to` | datetime | Timestamp, UTC | Internal |  | This is the current version. |  |
| `is_current` | tinyint(1) | Boolean flag | Internal | 1 |  |  |

#### fact_application

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `application_id` | bigint unsigned | Number | Internal |  |  |  |
| `applied_date_key` | int | Identifier | Internal |  |  | `dim_date.date_key` |
| `job_key` | bigint unsigned | Identifier | Internal |  |  | `dim_job.job_key` |
| `organisation_key` | bigint unsigned | Identifier | Internal |  |  | `dim_organisation.organisation_key` |
| `candidate_key` | bigint unsigned | Identifier | Internal |  |  | `dim_candidate.candidate_key` |
| `application_count` | int | Number | Internal | 1 |  |  |
| `status_code` | varchar(30) | Code | Internal |  |  |  |

#### fact_gig

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `gig_assignment_id` | bigint unsigned | Number | Internal |  |  |  |
| `completed_date_key` | int | Identifier | Internal |  | The gig is not finished yet. | `dim_date.date_key` |
| `organisation_key` | bigint unsigned | Identifier | Internal |  |  | `dim_organisation.organisation_key` |
| `estimated_amount` | decimal(14,2) | Money | Internal |  | Not reported by the fulfilment system. |  |
| `actual_amount` | decimal(14,2) | Money | Internal |  | Not reported by the fulfilment system yet. |  |
| `currency_code` | char(3) | Code | Internal |  | There is no amount. A check demands a currency as soon as there is one. |  |
| `gig_count` | int | Number | Internal | 1 |  |  |

#### agg_application_month

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `month_key` | int | Number | Internal |  |  |  |
| `status_code` | varchar(30) | Code | Internal |  |  |  |
| `application_count` | bigint unsigned | Number | Internal |  |  |  |
| `refreshed_at` | datetime | Timestamp, UTC | Internal |  |  |  |

#### agg_organisation_month

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `organisation_key` | bigint unsigned | Identifier | Internal |  |  | `dim_organisation.organisation_key` |
| `month_key` | int | Number | Internal |  |  |  |
| `application_count` | bigint unsigned | Number | Internal |  |  |  |
| `shortlisted_count` | bigint unsigned | Number | Internal |  |  |  |
| `joined_count` | bigint unsigned | Number | Internal |  |  |  |
| `refreshed_at` | datetime | Timestamp, UTC | Internal |  |  |  |

#### agg_gig_month

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `month_key` | int | Number | Internal |  |  |  |
| `currency_code` | char(3) | Code | Internal |  |  |  |
| `gig_count` | bigint unsigned | Number | Internal |  |  |  |
| `estimated_amount` | decimal(18,2) | Money | Internal |  |  |  |
| `actual_amount` | decimal(18,2) | Money | Internal |  |  |  |
| `refreshed_at` | datetime | Timestamp, UTC | Internal |  |  |  |

#### agg_kpi_day

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `snapshot_date` | date | Date | Internal |  |  |  |
| `kpi_code` | varchar(80) | Code | Internal |  |  |  |
| `kpi_value` | decimal(18,4) | Number, fixed precision | Internal |  | There is no data for this KPI: unknown is not zero. |  |
| `unit_code` | varchar(20) | Code | Internal |  |  |  |
| `refreshed_at` | datetime | Timestamp, UTC | Internal |  |  |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `dim_date` | `uq_dim_date_full_date` (full_date) | – | – |
| `dim_job` | `uq_dim_job_job_requirement_id_effective_from` (job_requirement_id, effective_from) | – | – |
| `dim_organisation` | `uq_dim_organisation_organisation_id_effective_from` (organisation_id, effective_from) | – | – |
| `dim_candidate` | `uq_dim_candidate_candidate_profile_id_effective_from` (candidate_profile_id, effective_from) | – | – |
| `fact_application` | `uq_fact_application_application_id` (application_id)<br>`idx_fact_application_applied_date_key_status_code` (applied_date_key, status_code)<br>`idx_fact_application_candidate_key` (candidate_key)<br>`idx_fact_application_job_key` (job_key)<br>`idx_fact_application_organisation_key` (organisation_key) | – | – |
| `fact_gig` | `uq_fact_gig_gig_assignment_id` (gig_assignment_id)<br>`idx_fact_gig_completed_date_key` (completed_date_key)<br>`idx_fact_gig_organisation_key` (organisation_key) | – | – |
| `agg_application_month` | `uq_agg_application_month_month_key_status_code` (month_key, status_code) | – | – |
| `agg_organisation_month` | `uq_agg_organisation_month_organisation_key_month_key` (organisation_key, month_key) | – | – |
| `agg_gig_month` | `uq_agg_gig_month_month_key_currency_code` (month_key, currency_code) | – | – |
| `agg_kpi_day` | `uq_agg_kpi_day_snapshot_date_kpi_code` (snapshot_date, kpi_code) | – | – |

## Tier 3 (optional)

Owner: Team

### Entities

| Entity | Purpose | How rows are removed |
|---|---|---|
| `agg_job_trend_month` | Trending jobs: top 10 roles of a month | rebuilt |
| `feature_flag` | Switches for new functions | kept; closed by status |

### Relationships

These tables have no foreign keys.

### Columns

#### agg_job_trend_month

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `month_key` | int | Number | Internal |  |  |  |
| `job_role_name` | varchar(150) | Free text, at most 150 characters | Internal |  |  |  |
| `application_count` | bigint unsigned | Number | Internal |  |  |  |
| `trend_rank` | int | Number | Internal |  |  |  |
| `refreshed_at` | datetime | Timestamp, UTC | Internal |  |  |  |

#### feature_flag

| Column | Type | Domain | Class | Default | NULL means | Refers to |
|---|---|---|---|---|---|---|
| `id` | bigint unsigned | Identifier | Internal | auto |  |  |
| `flag_code` | varchar(80) | Code | Internal |  |  |  |
| `description` | varchar(255) | Free text, at most 255 characters | Internal |  |  |  |
| `is_enabled` | tinyint(1) | Boolean flag | Internal | 0 |  |  |
| `rollout_percent` | decimal(5,2) | Percentage, 0 to 100 | Internal | 100.00 |  |  |

### Keys and constraints

| Table | Unique constraints and indexes | Check constraints | Rules in triggers |
|---|---|---|---|
| `agg_job_trend_month` | `uq_agg_job_trend_month_month_key_job_role_name` (month_key, job_role_name) | – | – |
| `feature_flag` | `uq_feature_flag_flag_code` (flag_code) | `chk_feature_flag_rollout`: (rollout_percent between 0 and 100) | – |

