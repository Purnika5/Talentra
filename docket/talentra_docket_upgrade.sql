-- TALENTRA | DOCKET UPGRADE for MySQL 8.0.16 or later
-- Adds what the hackathon docket asks for on top of the 98 tables, in an existing database. It keeps all rows.
-- Easiest: double-click UPGRADE_DATABASE.bat in the project folder.
-- In MySQL Workbench: connect as root, double-click the database (talentra_smoke or talentra) so that it is bold, open this file, Execute all.
-- Run it AFTER the data generator has finished. It can be run again at any time.
--
-- Naming: v_ view, trg_ trigger, sp_ procedure, ev_ event, agg_ aggregate, dim_ / fact_ star schema,
--         idx_ index, uq_ unique constraint, fk_ foreign key, chk_ check constraint, p_ partition.
-- Keys:   every surrogate key is a 64-bit unsigned integer (BIGINT UNSIGNED).
-- Foreign keys: ON UPDATE RESTRICT and ON DELETE RESTRICT (written out below, the default in the first 98 tables).

SET NAMES utf8mb4;
SET time_zone='+00:00';

-- ============================================================ 1. NEW TABLES
CREATE TABLE IF NOT EXISTS reference_code (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 domain_code VARCHAR(60) NOT NULL, code VARCHAR(60) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
 sort_order INT NOT NULL DEFAULT 0, is_active BOOLEAN NOT NULL DEFAULT TRUE,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_reference_code_domain_code_code UNIQUE(domain_code,code)
) ENGINE=InnoDB COMMENT='One row per allowed value of every enumeration';

CREATE TABLE IF NOT EXISTS reference_code_translation (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 reference_code_id BIGINT UNSIGNED NOT NULL, language_id BIGINT UNSIGNED NOT NULL, display_name VARCHAR(150) NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_reference_code_translation_reference_code_id_language_id UNIQUE(reference_code_id,language_id),
 CONSTRAINT fk_reference_code_translation_code FOREIGN KEY(reference_code_id) REFERENCES reference_code(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT fk_reference_code_translation_language FOREIGN KEY(language_id) REFERENCES language(id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='Display name of a code in each interface language';

CREATE TABLE IF NOT EXISTS candidate_career_preference (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 candidate_profile_id BIGINT UNSIGNED NOT NULL,
 notice_period_days SMALLINT UNSIGNED NULL, current_salary DECIMAL(14,2) NULL, expected_salary DECIMAL(14,2) NULL, currency_code CHAR(3) NULL,
 is_willing_to_relocate BOOLEAN NOT NULL DEFAULT FALSE, is_open_to_work BOOLEAN NOT NULL DEFAULT TRUE,
 work_authorisation_code VARCHAR(60) NOT NULL DEFAULT 'not_stated', available_from DATE NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_candidate_career_preference_candidate_profile_id UNIQUE(candidate_profile_id),
 KEY idx_candidate_career_preference_notice_period_days(notice_period_days,expected_salary),
 CONSTRAINT fk_candidate_career_preference_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT chk_candidate_career_preference_notice CHECK(notice_period_days IS NULL OR notice_period_days<=365),
 CONSTRAINT chk_candidate_career_preference_salary CHECK((current_salary IS NULL OR current_salary>0) AND (expected_salary IS NULL OR expected_salary>0)),
 CONSTRAINT chk_candidate_career_preference_currency CHECK((current_salary IS NULL AND expected_salary IS NULL) OR currency_code IS NOT NULL)
) ENGINE=InnoDB COMMENT='Notice period, salary and relocation wishes of a candidate';

CREATE TABLE IF NOT EXISTS candidate_preferred_city (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 candidate_profile_id BIGINT UNSIGNED NOT NULL, city_id BIGINT UNSIGNED NOT NULL, sort_order INT NOT NULL DEFAULT 1,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_candidate_preferred_city_candidate_profile_id_city_id UNIQUE(candidate_profile_id,city_id),
 CONSTRAINT fk_candidate_preferred_city_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT fk_candidate_preferred_city_city FOREIGN KEY(city_id) REFERENCES city(id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='Cities where a candidate wants to work';

CREATE TABLE IF NOT EXISTS candidate_certification (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 candidate_profile_id BIGINT UNSIGNED NOT NULL, certification_name VARCHAR(200) NOT NULL, issuer_name VARCHAR(150) NOT NULL,
 issued_on DATE NULL, expires_on DATE NULL, credential_reference VARCHAR(255) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 KEY idx_candidate_certification_candidate_profile_id(candidate_profile_id),
 CONSTRAINT fk_candidate_certification_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT chk_candidate_certification_dates CHECK(expires_on IS NULL OR issued_on IS NULL OR expires_on>=issued_on)
) ENGINE=InnoDB COMMENT='Licences and certificates';

CREATE TABLE IF NOT EXISTS candidate_accomplishment (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 candidate_profile_id BIGINT UNSIGNED NOT NULL, accomplishment_type_code VARCHAR(60) NOT NULL, title VARCHAR(200) NOT NULL,
 issuer_name VARCHAR(150) NULL, achieved_on DATE NULL, description VARCHAR(1000) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 KEY idx_candidate_accomplishment_candidate_profile_id_achieved_on(candidate_profile_id,achieved_on),
 CONSTRAINT fk_candidate_accomplishment_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='Publications, patents, awards, volunteering and test scores';

CREATE TABLE IF NOT EXISTS candidate_experience_skill (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 candidate_experience_id BIGINT UNSIGNED NOT NULL, candidate_skill_id BIGINT UNSIGNED NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_candidate_experience_skill_experience_id_skill_id UNIQUE(candidate_experience_id,candidate_skill_id),
 KEY idx_candidate_experience_skill_candidate_skill_id(candidate_skill_id),
 CONSTRAINT fk_candidate_experience_skill_experience FOREIGN KEY(candidate_experience_id) REFERENCES candidate_experience(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT fk_candidate_experience_skill_skill FOREIGN KEY(candidate_skill_id) REFERENCES candidate_skill(id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='In which position a candidate used a skill';

CREATE TABLE IF NOT EXISTS organisation_detail (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organisation_id BIGINT UNSIGNED NOT NULL, about_text VARCHAR(4000) NULL, company_size_code VARCHAR(60) NULL, founded_year SMALLINT UNSIGNED NULL,
 content_language_id BIGINT UNSIGNED NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_organisation_detail_organisation_id UNIQUE(organisation_id),
 CONSTRAINT fk_organisation_detail_organisation FOREIGN KEY(organisation_id) REFERENCES organisation(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT fk_organisation_detail_language FOREIGN KEY(content_language_id) REFERENCES language(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT chk_organisation_detail_founded_year CHECK(founded_year IS NULL OR founded_year BETWEEN 1600 AND 2100)
) ENGINE=InnoDB COMMENT='Public company page: size, year, description';

CREATE TABLE IF NOT EXISTS application_answer (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 job_application_id BIGINT UNSIGNED NOT NULL, questionnaire_question_id BIGINT UNSIGNED NOT NULL, answer_text VARCHAR(1000) NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_application_answer_job_application_id UNIQUE(job_application_id,questionnaire_question_id),
 CONSTRAINT fk_application_answer_application FOREIGN KEY(job_application_id) REFERENCES job_application(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT fk_application_answer_question FOREIGN KEY(questionnaire_question_id) REFERENCES questionnaire_question(id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='Answers to the screening questions of a job';

CREATE TABLE IF NOT EXISTS candidate_activity_log (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 candidate_profile_id BIGINT UNSIGNED NOT NULL, activity_code VARCHAR(60) NOT NULL, actor_user_id BIGINT UNSIGNED NULL,
 occurred_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 KEY idx_candidate_activity_log_candidate_profile_id_occurred_at(candidate_profile_id,occurred_at),
 CONSTRAINT fk_candidate_activity_log_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT fk_candidate_activity_log_actor FOREIGN KEY(actor_user_id) REFERENCES user_account(id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='Logins, profile changes and downloads. Append-only';

CREATE TABLE IF NOT EXISTS employer_shortlist_history (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 employer_shortlist_id BIGINT UNSIGNED NOT NULL, old_status VARCHAR(30) NULL, new_status VARCHAR(30) NOT NULL,
 changed_by_user_id BIGINT UNSIGNED NULL, changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 KEY idx_employer_shortlist_history_employer_shortlist_id(employer_shortlist_id,changed_at),
 CONSTRAINT fk_employer_shortlist_history_shortlist FOREIGN KEY(employer_shortlist_id) REFERENCES employer_shortlist(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
 CONSTRAINT fk_employer_shortlist_history_actor FOREIGN KEY(changed_by_user_id) REFERENCES user_account(id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='Every change of a shortlist entry. Append-only';

CREATE TABLE IF NOT EXISTS retention_rule (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 entity_name VARCHAR(100) NOT NULL, delete_type VARCHAR(20) NOT NULL, keep_months SMALLINT UNSIGNED NULL, rule_text VARCHAR(500) NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_retention_rule_entity_name UNIQUE(entity_name),
 CONSTRAINT chk_retention_rule_delete_type CHECK(delete_type IN ('soft','hard','append_only','anonymise'))
) ENGINE=InnoDB COMMENT='How each entity is deleted and how long it is kept';

CREATE TABLE IF NOT EXISTS feature_flag (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 flag_code VARCHAR(80) NOT NULL, description VARCHAR(255) NOT NULL, is_enabled BOOLEAN NOT NULL DEFAULT FALSE, rollout_percent DECIMAL(5,2) NOT NULL DEFAULT 100,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
 CONSTRAINT uq_feature_flag_flag_code UNIQUE(flag_code), CONSTRAINT chk_feature_flag_rollout CHECK(rollout_percent BETWEEN 0 AND 100)
) ENGINE=InnoDB COMMENT='Tier 3: switches for new functions';

-- Aggregates of the star schema. They are filled only by sp_refresh_analytics.
CREATE TABLE IF NOT EXISTS agg_application_month (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, month_key INT NOT NULL, status_code VARCHAR(30) NOT NULL, application_count BIGINT UNSIGNED NOT NULL,
 refreshed_at DATETIME NOT NULL, CONSTRAINT uq_agg_application_month_month_key_status_code UNIQUE(month_key,status_code)
) ENGINE=InnoDB COMMENT='fact_application by month and status';
CREATE TABLE IF NOT EXISTS agg_organisation_month (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, organisation_key BIGINT UNSIGNED NOT NULL, month_key INT NOT NULL,
 application_count BIGINT UNSIGNED NOT NULL, shortlisted_count BIGINT UNSIGNED NOT NULL, joined_count BIGINT UNSIGNED NOT NULL, refreshed_at DATETIME NOT NULL,
 CONSTRAINT uq_agg_organisation_month_organisation_key_month_key UNIQUE(organisation_key,month_key),
 CONSTRAINT fk_agg_organisation_month_organisation FOREIGN KEY(organisation_key) REFERENCES dim_organisation(organisation_key) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='fact_application by company and month';
CREATE TABLE IF NOT EXISTS agg_gig_month (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, month_key INT NOT NULL, currency_code CHAR(3) NOT NULL, gig_count BIGINT UNSIGNED NOT NULL,
 estimated_amount DECIMAL(18,2) NOT NULL, actual_amount DECIMAL(18,2) NOT NULL, refreshed_at DATETIME NOT NULL,
 CONSTRAINT uq_agg_gig_month_month_key_currency_code UNIQUE(month_key,currency_code)
) ENGINE=InnoDB COMMENT='fact_gig by month of completion';
CREATE TABLE IF NOT EXISTS agg_job_trend_month (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, month_key INT NOT NULL, job_role_name VARCHAR(150) NOT NULL, application_count BIGINT UNSIGNED NOT NULL, trend_rank INT NOT NULL,
 refreshed_at DATETIME NOT NULL, CONSTRAINT uq_agg_job_trend_month_month_key_job_role_name UNIQUE(month_key,job_role_name)
) ENGINE=InnoDB COMMENT='Tier 3: trending jobs, the top 10 roles of each month';
CREATE TABLE IF NOT EXISTS agg_kpi_day (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, snapshot_date DATE NOT NULL, kpi_code VARCHAR(80) NOT NULL, kpi_value DECIMAL(18,4) NULL, unit_code VARCHAR(20) NOT NULL,
 refreshed_at DATETIME NOT NULL, CONSTRAINT uq_agg_kpi_day_snapshot_date_kpi_code UNIQUE(snapshot_date,kpi_code)
) ENGINE=InnoDB COMMENT='One value for each KPI and day';

-- ============================================================ 2. CODE LISTS (rule group 3)
INSERT INTO reference_code(domain_code,code,sort_order) VALUES
('account_status','pending',10),
('account_status','active',20),
('account_status','inactive',30),
('account_status','suspended',40),
('account_status','blocked',50),
('account_status','deleted',60),
('organisation_account_status','active',10),
('organisation_account_status','inactive',20),
('organisation_account_status','suspended',30),
('organisation_account_status','blocked',40),
('verification_status','pending',10),
('verification_status','verified',20),
('verification_status','failed',30),
('verification_status','rejected',40),
('verification_status','expired',50),
('organisation_type','employer',10),
('organisation_type','client',20),
('organisation_type','consultancy',30),
('organisation_type','institution',40),
('membership_role','employer_admin',10),
('membership_role','recruiter',20),
('membership_role','placement_officer',30),
('consent_type','terms_of_service',10),
('consent_type','privacy_policy',20),
('consent_type','marketing_communication',30),
('audit_outcome','success',10),
('audit_outcome','rejected',20),
('audit_outcome','failed',30),
('organisation_identifier_type','GSTIN',10),
('organisation_identifier_type','PAN',20),
('organisation_identifier_type','CIN',30),
('organisation_identifier_type','TAN',40),
('organisation_identifier_type','EIN',50),
('organisation_identifier_type','COMPANY_NUMBER',60),
('organisation_identifier_type','VAT',70),
('contact_type','email',10),
('contact_type','phone',20),
('visibility','public',10),
('visibility','limited',20),
('visibility','private',30),
('skill_level','beginner',10),
('skill_level','intermediate',20),
('skill_level','advanced',30),
('skill_level','expert',40),
('language_level','basic',10),
('language_level','conversational',20),
('language_level','fluent',30),
('language_level','native',40),
('project_type','candidate',10),
('project_type','gig',20),
('enrolment_status','enrolled',10),
('enrolment_status','completed',20),
('enrolment_status','dropped',30),
('job_status','draft',10),
('job_status','open',20),
('job_status','on_hold',30),
('job_status','filled',40),
('job_status','closed',50),
('publish_state','unpublished',10),
('publish_state','published',20),
('publish_state','archived',30),
('application_status','applied',10),
('application_status','screening',20),
('application_status','shortlisted',30),
('application_status','interview',40),
('application_status','offered',50),
('application_status','joined',60),
('application_status','rejected',70),
('application_status','withdrawn',80),
('application_source','direct',10),
('application_source','search',20),
('application_source','job_alert',30),
('application_source','referral',40),
('application_source','consultant',50),
('application_source','campus',60),
('question_type','text',10),
('question_type','number',20),
('question_type','yes_no',30),
('question_type','single_choice',40),
('interview_mode','video',10),
('interview_mode','in_person',20),
('interview_mode','phone',30),
('interview_status','scheduled',10),
('interview_status','completed',20),
('interview_status','cancelled',30),
('interview_status','no_show',40),
('offer_status','draft',10),
('offer_status','issued',20),
('offer_status','accepted',30),
('offer_status','declined',40),
('offer_status','expired',50),
('offer_status','withdrawn',60),
('employer_shortlist_status','shortlisted',10),
('employer_shortlist_status','progressed',20),
('employer_shortlist_status','removed',30),
('candidate_job_activity_type','search',10),
('candidate_job_activity_type','view_job',20),
('candidate_job_activity_type','save_job',30),
('candidate_job_activity_type','unsave_job',40),
('candidate_job_activity_type','apply_job',50),
('sourcing_request_status','open',10),
('sourcing_request_status','requested',20),
('sourcing_request_status','accepted',30),
('sourcing_request_status','declined',40),
('sourcing_request_status','expired',50),
('sourcing_request_status','withdrawn',60),
('sourcing_shortlist_status','proposed',10),
('sourcing_shortlist_status','accepted_by_employer',20),
('sourcing_shortlist_status','rejected_by_employer',30),
('sourcing_shortlist_status','withdrawn',40),
('outreach_batch_status','queued',10),
('outreach_batch_status','sending',20),
('outreach_batch_status','completed',30),
('outreach_batch_status','failed',40),
('outreach_batch_status','cancelled',50),
('message_channel','email',10),
('message_channel','sms',20),
('message_channel','whatsapp',30),
('message_channel','in_app',40),
('outreach_delivery_status','pending',10),
('outreach_delivery_status','delivered',20),
('outreach_delivery_status','opened',30),
('outreach_delivery_status','failed',40),
('gig_rate_unit','fixed',10),
('gig_rate_unit','hourly',20),
('gig_rate_unit','daily',30),
('gig_rate_unit','project',40),
('gig_status','open',10),
('gig_status','in_progress',20),
('gig_status','completed',30),
('gig_status','cancelled',40),
('gig_status','closed',50),
('gig_application_status','applied',10),
('gig_application_status','accepted',20),
('gig_application_status','rejected',30),
('gig_application_status','withdrawn',40),
('gig_assignment_status','accepted',10),
('gig_assignment_status','in_progress',20),
('gig_assignment_status','completed',30),
('gig_assignment_status','cancelled',40),
('gig_external_status','handed_over',10),
('gig_external_status','active',20),
('gig_external_status','closed',30),
('gig_external_status','failed',40),
('gig_availability_status','available',10),
('gig_availability_status','tentative',20),
('gig_availability_status','unavailable',30),
('gig_list_type','favourite',10),
('gig_list_type','blacklist',20),
('licence_status','active',10),
('licence_status','suspended',20),
('licence_status','cancelled',30),
('licence_status','expired',40),
('subscription_status','active',10),
('subscription_status','cancelled',20),
('subscription_status','expired',30),
('payment_status','pending',10),
('payment_status','paid',20),
('payment_status','failed',30),
('payment_status','cancelled',40),
('payment_status','refunded',50),
('refund_status','requested',10),
('refund_status','processed',20),
('refund_status','failed',30),
('invoice_status','draft',10),
('invoice_status','issued',20),
('invoice_status','cancelled',30),
('wallet_status','active',10),
('wallet_status','suspended',20),
('wallet_status','closed',30),
('wallet_entry_type','credit',10),
('wallet_entry_type','debit',20),
('wallet_entry_type','reversal',30),
('credit_usage_type','job_posting',10),
('credit_usage_type','profile_download',20),
('credit_usage_type','bulk_outreach',30),
('alert_frequency','instant',10),
('alert_frequency','daily',20),
('alert_frequency','weekly',30),
('delivery_status','queued',10),
('delivery_status','delivered',20),
('delivery_status','read',30),
('delivery_status','failed',40),
('delivery_status','bounced',50),
('post_status','published',10),
('post_status','hidden',20),
('post_status','removed',30),
('reaction_type','like',10),
('reaction_type','celebrate',20),
('reaction_type','support',30),
('reaction_type','insightful',40),
('ticket_status','open',10),
('ticket_status','in_progress',20),
('ticket_status','resolved',30),
('ticket_status','closed',40),
('ticket_priority','low',10),
('ticket_priority','normal',20),
('ticket_priority','high',30),
('ticket_priority','urgent',40),
('referral_status','created',10),
('referral_status','registered',20),
('referral_status','hired',30),
('referral_status','expired',40),
('external_event_status','received',10),
('external_event_status','processed',20),
('external_event_status','failed',30),
('external_event_status','ignored',40),
('company_reference_type','rating',10),
('company_reference_type','salary',20),
('profile_view_source','search',10),
('profile_view_source','application',20),
('profile_view_source','outreach',30),
('profile_view_source','recommendation',40),
('currency','INR',10),
('currency','USD',20),
('currency','GBP',30),
('company_size','size_1_10',10),
('company_size','size_11_50',20),
('company_size','size_51_200',30),
('company_size','size_201_1000',40),
('company_size','size_1001_5000',50),
('company_size','size_5001_plus',60),
('work_authorisation','citizen',10),
('work_authorisation','permanent_resident',20),
('work_authorisation','work_permit',30),
('work_authorisation','needs_sponsorship',40),
('work_authorisation','not_stated',50),
('accomplishment_type','publication',10),
('accomplishment_type','patent',20),
('accomplishment_type','award',30),
('accomplishment_type','volunteering',40),
('accomplishment_type','test_score',50),
('candidate_activity','login',10),
('candidate_activity','profile_update',20),
('candidate_activity','resume_create',30),
('candidate_activity','profile_download',40)
ON DUPLICATE KEY UPDATE sort_order=VALUES(sort_order);

DROP TEMPORARY TABLE IF EXISTS tmp_label;
CREATE TEMPORARY TABLE tmp_label(code VARCHAR(60) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL, language_code VARCHAR(10) NOT NULL, display_name VARCHAR(150) NOT NULL, PRIMARY KEY(code,language_code));
INSERT INTO tmp_label VALUES
('pending','en','Pending'),
('pending','hi','लंबित'),
('pending','te','పెండింగ్'),
('active','en','Active'),
('active','hi','सक्रिय'),
('active','te','సక్రియం'),
('inactive','en','Inactive'),
('inactive','hi','निष्क्रिय'),
('inactive','te','నిష్క్రియం'),
('suspended','en','Suspended'),
('suspended','hi','निलंबित'),
('suspended','te','నిలిపివేయబడింది'),
('blocked','en','Blocked'),
('blocked','hi','अवरुद्ध'),
('blocked','te','నిరోధించబడింది'),
('deleted','en','Deleted'),
('deleted','hi','हटाया गया'),
('deleted','te','తొలగించబడింది'),
('verified','en','Verified'),
('verified','hi','सत्यापित'),
('verified','te','ధృవీకరించబడింది'),
('failed','en','Failed'),
('failed','hi','विफल'),
('failed','te','విఫలమైంది'),
('rejected','en','Rejected'),
('rejected','hi','अस्वीकृत'),
('rejected','te','తిరస్కరించబడింది'),
('expired','en','Expired'),
('expired','hi','समाप्त'),
('expired','te','గడువు ముగిసింది'),
('employer','en','Employer'),
('employer','hi','नियोक्ता'),
('employer','te','యజమాని'),
('client','en','Client'),
('client','hi','ग्राहक'),
('client','te','క్లయింట్'),
('consultancy','en','Consultancy'),
('consultancy','hi','परामर्श संस्था'),
('consultancy','te','కన్సల్టెన్సీ'),
('institution','en','Institution'),
('institution','hi','संस्थान'),
('institution','te','విద్యాసంస్థ'),
('employer_admin','en','Account admin'),
('employer_admin','hi','खाता व्यवस्थापक'),
('employer_admin','te','ఖాతా నిర్వాహకుడు'),
('recruiter','en','Recruiter'),
('recruiter','hi','भर्तीकर्ता'),
('recruiter','te','రిక్రూటర్'),
('placement_officer','en','Placement officer'),
('placement_officer','hi','प्लेसमेंट अधिकारी'),
('placement_officer','te','ప్లేస్‌మెంట్ అధికారి'),
('terms_of_service','en','Terms of service'),
('terms_of_service','hi','सेवा की शर्तें'),
('terms_of_service','te','సేవా నిబంధనలు'),
('privacy_policy','en','Privacy policy'),
('privacy_policy','hi','गोपनीयता नीति'),
('privacy_policy','te','గోప్యతా విధానం'),
('marketing_communication','en','Marketing messages'),
('marketing_communication','hi','विपणन संदेश'),
('marketing_communication','te','మార్కెటింగ్ సందేశాలు'),
('success','en','Success'),
('success','hi','सफल'),
('success','te','విజయవంతం'),
('GSTIN','en','GSTIN'),
('GSTIN','hi','GSTIN'),
('GSTIN','te','GSTIN'),
('PAN','en','PAN'),
('PAN','hi','PAN'),
('PAN','te','PAN'),
('CIN','en','CIN'),
('CIN','hi','CIN'),
('CIN','te','CIN'),
('TAN','en','TAN'),
('TAN','hi','TAN'),
('TAN','te','TAN'),
('EIN','en','EIN'),
('EIN','hi','EIN'),
('EIN','te','EIN'),
('COMPANY_NUMBER','en','Company number'),
('COMPANY_NUMBER','hi','कंपनी संख्या'),
('COMPANY_NUMBER','te','కంపెనీ సంఖ్య'),
('VAT','en','VAT number'),
('VAT','hi','VAT संख्या'),
('VAT','te','VAT సంఖ్య'),
('email','en','Email'),
('email','hi','ईमेल'),
('email','te','ఈమెయిల్'),
('phone','en','Phone'),
('phone','hi','फ़ोन'),
('phone','te','ఫోన్'),
('public','en','Public'),
('public','hi','सार्वजनिक'),
('public','te','బహిరంగం'),
('limited','en','Limited'),
('limited','hi','सीमित'),
('limited','te','పరిమితం'),
('private','en','Private'),
('private','hi','निजी'),
('private','te','ప్రైవేట్'),
('beginner','en','Beginner'),
('beginner','hi','शुरुआती'),
('beginner','te','ప్రారంభ స్థాయి'),
('intermediate','en','Intermediate'),
('intermediate','hi','मध्यम'),
('intermediate','te','మధ్యస్థం'),
('advanced','en','Advanced'),
('advanced','hi','उन्नत'),
('advanced','te','ఉన్నత స్థాయి'),
('expert','en','Expert'),
('expert','hi','विशेषज्ञ'),
('expert','te','నిపుణుడు'),
('basic','en','Basic'),
('basic','hi','बुनियादी'),
('basic','te','ప్రాథమికం'),
('conversational','en','Conversational'),
('conversational','hi','बातचीत योग्य'),
('conversational','te','సంభాషణ స్థాయి'),
('fluent','en','Fluent'),
('fluent','hi','धाराप्रवाह'),
('fluent','te','అనర్గళం'),
('native','en','Native'),
('native','hi','मातृभाषा'),
('native','te','మాతృభాష'),
('candidate','en','Candidate project'),
('candidate','hi','उम्मीदवार परियोजना'),
('candidate','te','అభ్యర్థి ప్రాజెక్ట్'),
('gig','en','Gig project'),
('gig','hi','गिग परियोजना'),
('gig','te','గిగ్ ప్రాజెక్ట్'),
('enrolled','en','Enrolled'),
('enrolled','hi','नामांकित'),
('enrolled','te','నమోదైంది'),
('completed','en','Completed'),
('completed','hi','पूर्ण'),
('completed','te','పూర్తయింది'),
('dropped','en','Dropped'),
('dropped','hi','छोड़ दिया'),
('dropped','te','విడిచిపెట్టారు'),
('draft','en','Draft'),
('draft','hi','मसौदा'),
('draft','te','డ్రాఫ్ట్'),
('open','en','Open'),
('open','hi','खुला'),
('open','te','తెరిచి ఉంది'),
('on_hold','en','On hold'),
('on_hold','hi','रोका गया'),
('on_hold','te','నిలుపుదలలో ఉంది'),
('filled','en','Filled'),
('filled','hi','भरा गया'),
('filled','te','భర్తీ అయింది'),
('closed','en','Closed'),
('closed','hi','बंद'),
('closed','te','మూసివేయబడింది'),
('unpublished','en','Unpublished'),
('unpublished','hi','अप्रकाशित'),
('unpublished','te','ప్రచురించబడలేదు'),
('published','en','Published'),
('published','hi','प्रकाशित'),
('published','te','ప్రచురించబడింది'),
('archived','en','Archived'),
('archived','hi','संग्रहीत'),
('archived','te','ఆర్కైవ్ చేయబడింది'),
('applied','en','Applied'),
('applied','hi','आवेदन किया'),
('applied','te','దరఖాస్తు చేశారు'),
('screening','en','Screening'),
('screening','hi','जाँच जारी'),
('screening','te','పరిశీలనలో ఉంది'),
('shortlisted','en','Shortlisted'),
('shortlisted','hi','चयन सूची में'),
('shortlisted','te','షార్ట్‌లిస్ట్ అయ్యారు'),
('interview','en','Interview'),
('interview','hi','साक्षात्कार'),
('interview','te','ఇంటర్వ్యూ'),
('offered','en','Offered'),
('offered','hi','प्रस्ताव दिया'),
('offered','te','ఆఫర్ ఇచ్చారు'),
('joined','en','Joined'),
('joined','hi','कार्यभार ग्रहण किया'),
('joined','te','చేరారు'),
('withdrawn','en','Withdrawn'),
('withdrawn','hi','वापस लिया'),
('withdrawn','te','ఉపసంహరించుకున్నారు'),
('direct','en','Direct'),
('direct','hi','सीधे'),
('direct','te','నేరుగా'),
('search','en','Search'),
('search','hi','खोज'),
('search','te','శోధన'),
('job_alert','en','Job alert'),
('job_alert','hi','नौकरी अलर्ट'),
('job_alert','te','ఉద్యోగ హెచ్చరిక'),
('referral','en','Referral'),
('referral','hi','रेफ़रल'),
('referral','te','రిఫరల్'),
('consultant','en','Consultant'),
('consultant','hi','सलाहकार'),
('consultant','te','కన్సల్టెంట్'),
('campus','en','Campus'),
('campus','hi','कैंपस'),
('campus','te','క్యాంపస్'),
('text','en','Text'),
('text','hi','पाठ'),
('text','te','వచనం'),
('number','en','Number'),
('number','hi','संख्या'),
('number','te','సంఖ్య'),
('yes_no','en','Yes or no'),
('yes_no','hi','हाँ या नहीं'),
('yes_no','te','అవును లేదా కాదు'),
('single_choice','en','One choice'),
('single_choice','hi','एक विकल्प'),
('single_choice','te','ఒక ఎంపిక'),
('video','en','Video'),
('video','hi','वीडियो'),
('video','te','వీడియో'),
('in_person','en','In person'),
('in_person','hi','आमने-सामने'),
('in_person','te','ప్రత్యక్షంగా'),
('scheduled','en','Scheduled'),
('scheduled','hi','निर्धारित'),
('scheduled','te','షెడ్యూల్ అయింది'),
('cancelled','en','Cancelled'),
('cancelled','hi','रद्द'),
('cancelled','te','రద్దయింది'),
('no_show','en','Missed'),
('no_show','hi','अनुपस्थित'),
('no_show','te','హాజరు కాలేదు'),
('issued','en','Issued'),
('issued','hi','जारी'),
('issued','te','జారీ చేయబడింది'),
('accepted','en','Accepted'),
('accepted','hi','स्वीकृत'),
('accepted','te','అంగీకరించబడింది'),
('declined','en','Declined'),
('declined','hi','अस्वीकार किया'),
('declined','te','నిరాకరించబడింది'),
('progressed','en','Moved on'),
('progressed','hi','आगे बढ़ाया'),
('progressed','te','ముందుకు సాగింది'),
('removed','en','Removed'),
('removed','hi','हटाया गया'),
('removed','te','తీసివేయబడింది'),
('view_job','en','Viewed a job'),
('view_job','hi','नौकरी देखी'),
('view_job','te','ఉద్యోగం చూశారు'),
('publication','en','Publication'),
('publication','hi','प्रकाशन'),
('publication','te','ప్రచురణ'),
('patent','en','Patent'),
('patent','hi','पेटेंट'),
('patent','te','పేటెంట్'),
('award','en','Award'),
('award','hi','पुरस्कार'),
('award','te','పురస్కారం'),
('volunteering','en','Volunteering'),
('volunteering','hi','स्वयंसेवा'),
('volunteering','te','స్వచ్ఛంద సేవ'),
('test_score','en','Test score'),
('test_score','hi','परीक्षा अंक'),
('test_score','te','పరీక్ష స్కోరు'),
('save_job','en','Saved a job'),
('save_job','hi','नौकरी सहेजी'),
('save_job','te','ఉద్యోగం సేవ్ చేశారు'),
('unsave_job','en','Removed a saved job'),
('unsave_job','hi','सहेजी नौकरी हटाई'),
('unsave_job','te','సేవ్ చేసిన ఉద్యోగం తీసేశారు'),
('apply_job','en','Applied for a job'),
('apply_job','hi','नौकरी के लिए आवेदन'),
('apply_job','te','ఉద్యోగానికి దరఖాస్తు'),
('requested','en','Requested'),
('requested','hi','अनुरोध किया'),
('requested','te','అభ్యర్థించబడింది'),
('proposed','en','Proposed'),
('proposed','hi','प्रस्तावित'),
('proposed','te','ప్రతిపాదించబడింది'),
('accepted_by_employer','en','Accepted by the employer'),
('accepted_by_employer','hi','नियोक्ता ने स्वीकार किया'),
('accepted_by_employer','te','యజమాని అంగీకరించారు'),
('rejected_by_employer','en','Not taken by the employer'),
('rejected_by_employer','hi','नियोक्ता ने अस्वीकार किया'),
('rejected_by_employer','te','యజమాని తిరస్కరించారు'),
('queued','en','Queued'),
('queued','hi','कतार में'),
('queued','te','వరుసలో ఉంది'),
('sending','en','Sending'),
('sending','hi','भेजा जा रहा है'),
('sending','te','పంపబడుతోంది'),
('sms','en','SMS'),
('sms','hi','एसएमएस'),
('sms','te','ఎస్ఎంఎస్'),
('whatsapp','en','WhatsApp'),
('whatsapp','hi','व्हाट्सऐप'),
('whatsapp','te','వాట్సాప్'),
('in_app','en','In the app'),
('in_app','hi','ऐप में'),
('in_app','te','యాప్‌లో'),
('delivered','en','Delivered'),
('delivered','hi','पहुँचाया गया'),
('delivered','te','చేరింది'),
('opened','en','Opened'),
('opened','hi','खोला गया'),
('opened','te','తెరవబడింది'),
('fixed','en','Fixed price'),
('fixed','hi','निश्चित मूल्य'),
('fixed','te','స్థిర ధర'),
('hourly','en','Per hour'),
('hourly','hi','प्रति घंटा'),
('hourly','te','గంటకు'),
('daily','en','Daily'),
('daily','hi','प्रतिदिन'),
('daily','te','రోజువారీ'),
('project','en','Per project'),
('project','hi','प्रति परियोजना'),
('project','te','ప్రాజెక్టుకు'),
('in_progress','en','In progress'),
('in_progress','hi','प्रगति पर'),
('in_progress','te','కొనసాగుతోంది'),
('handed_over','en','Handed over'),
('handed_over','hi','सौंपा गया'),
('handed_over','te','అప్పగించబడింది'),
('available','en','Available'),
('available','hi','उपलब्ध'),
('available','te','అందుబాటులో ఉంది'),
('tentative','en','Maybe'),
('tentative','hi','संभावित'),
('tentative','te','బహుశా'),
('unavailable','en','Not available'),
('unavailable','hi','अनुपलब्ध'),
('unavailable','te','అందుబాటులో లేదు'),
('favourite','en','Favourite'),
('favourite','hi','पसंदीदा'),
('favourite','te','ఇష్టమైనది'),
('blacklist','en','Blacklisted'),
('blacklist','hi','काली सूची में'),
('blacklist','te','బ్లాక్‌లిస్ట్'),
('paid','en','Paid'),
('paid','hi','भुगतान हुआ'),
('paid','te','చెల్లించబడింది'),
('refunded','en','Refunded'),
('refunded','hi','धनवापसी हुई'),
('refunded','te','తిరిగి చెల్లించబడింది'),
('processed','en','Processed'),
('processed','hi','संसाधित'),
('processed','te','ప్రాసెస్ అయింది'),
('credit','en','Credit'),
('credit','hi','जमा'),
('credit','te','జమ'),
('debit','en','Debit'),
('debit','hi','नामे'),
('debit','te','ఖర్చు'),
('reversal','en','Reversal'),
('reversal','hi','प्रतिवर्तन'),
('reversal','te','రివర్సల్'),
('job_posting','en','Job posting'),
('job_posting','hi','नौकरी पोस्टिंग'),
('job_posting','te','ఉద్యోగ ప్రకటన'),
('profile_download','en','Profile download'),
('profile_download','hi','प्रोफ़ाइल डाउनलोड'),
('profile_download','te','ప్రొఫైల్ డౌన్‌లోడ్'),
('bulk_outreach','en','Bulk outreach'),
('bulk_outreach','hi','सामूहिक संपर्क'),
('bulk_outreach','te','సామూహిక సంప్రదింపు'),
('instant','en','At once'),
('instant','hi','तुरंत'),
('instant','te','వెంటనే'),
('weekly','en','Weekly'),
('weekly','hi','साप्ताहिक'),
('weekly','te','వారానికోసారి'),
('read','en','Read'),
('read','hi','पढ़ा गया'),
('read','te','చదవబడింది'),
('bounced','en','Bounced'),
('bounced','hi','वापस लौटा'),
('bounced','te','తిరిగి వచ్చింది'),
('hidden','en','Hidden'),
('hidden','hi','छिपा हुआ'),
('hidden','te','దాచబడింది'),
('like','en','Like'),
('like','hi','पसंद'),
('like','te','ఇష్టం'),
('celebrate','en','Celebrate'),
('celebrate','hi','बधाई'),
('celebrate','te','అభినందన'),
('support','en','Support'),
('support','hi','समर्थन'),
('support','te','మద్దతు'),
('insightful','en','Insightful'),
('insightful','hi','ज्ञानवर्धक'),
('insightful','te','ఆలోచనాత్మకం'),
('resolved','en','Resolved'),
('resolved','hi','हल किया गया'),
('resolved','te','పరిష్కరించబడింది'),
('low','en','Low'),
('low','hi','कम'),
('low','te','తక్కువ'),
('normal','en','Normal'),
('normal','hi','सामान्य'),
('normal','te','సాధారణం'),
('high','en','High'),
('high','hi','उच्च'),
('high','te','ఎక్కువ'),
('urgent','en','Urgent'),
('urgent','hi','अत्यावश्यक'),
('urgent','te','అత్యవసరం'),
('created','en','Created'),
('created','hi','बनाया गया'),
('created','te','సృష్టించబడింది'),
('registered','en','Registered'),
('registered','hi','पंजीकृत'),
('registered','te','నమోదు చేసుకున్నారు'),
('hired','en','Hired'),
('hired','hi','नियुक्त'),
('hired','te','నియమించబడ్డారు'),
('received','en','Received'),
('received','hi','प्राप्त'),
('received','te','అందింది'),
('ignored','en','Ignored'),
('ignored','hi','अनदेखा'),
('ignored','te','విస్మరించబడింది'),
('rating','en','Rating'),
('rating','hi','रेटिंग'),
('rating','te','రేటింగ్'),
('salary','en','Salary'),
('salary','hi','वेतन'),
('salary','te','జీతం'),
('application','en','Application'),
('application','hi','आवेदन'),
('application','te','దరఖాస్తు'),
('outreach','en','Outreach'),
('outreach','hi','संपर्क'),
('outreach','te','సంప్రదింపు'),
('recommendation','en','Recommendation'),
('recommendation','hi','सुझाव'),
('recommendation','te','సిఫార్సు'),
('INR','en','Indian rupee'),
('INR','hi','भारतीय रुपया'),
('INR','te','భారత రూపాయి'),
('USD','en','US dollar'),
('USD','hi','अमेरिकी डॉलर'),
('USD','te','అమెరికన్ డాలర్'),
('GBP','en','Pound sterling'),
('GBP','hi','पाउंड स्टर्लिंग'),
('GBP','te','పౌండ్ స్టెర్లింగ్'),
('size_1_10','en','1 to 10 people'),
('size_1_10','hi','1 से 10 लोग'),
('size_1_10','te','1 నుండి 10 మంది'),
('size_11_50','en','11 to 50 people'),
('size_11_50','hi','11 से 50 लोग'),
('size_11_50','te','11 నుండి 50 మంది'),
('size_51_200','en','51 to 200 people'),
('size_51_200','hi','51 से 200 लोग'),
('size_51_200','te','51 నుండి 200 మంది'),
('size_201_1000','en','201 to 1,000 people'),
('size_201_1000','hi','201 से 1,000 लोग'),
('size_201_1000','te','201 నుండి 1,000 మంది'),
('size_1001_5000','en','1,001 to 5,000 people'),
('size_1001_5000','hi','1,001 से 5,000 लोग'),
('size_1001_5000','te','1,001 నుండి 5,000 మంది'),
('size_5001_plus','en','More than 5,000 people'),
('size_5001_plus','hi','5,000 से अधिक लोग'),
('size_5001_plus','te','5,000 కంటే ఎక్కువ మంది'),
('citizen','en','Citizen'),
('citizen','hi','नागरिक'),
('citizen','te','పౌరుడు'),
('permanent_resident','en','Permanent resident'),
('permanent_resident','hi','स्थायी निवासी'),
('permanent_resident','te','శాశ్వత నివాసి'),
('work_permit','en','Work permit'),
('work_permit','hi','कार्य अनुमति'),
('work_permit','te','పని అనుమతి'),
('needs_sponsorship','en','Needs sponsorship'),
('needs_sponsorship','hi','प्रायोजन आवश्यक'),
('needs_sponsorship','te','స్పాన్సర్‌షిప్ అవసరం'),
('not_stated','en','Not stated'),
('not_stated','hi','नहीं बताया गया'),
('not_stated','te','చెప్పలేదు'),
('login','en','Logged in'),
('login','hi','लॉग इन किया'),
('login','te','లాగిన్ అయ్యారు'),
('profile_update','en','Changed the profile'),
('profile_update','hi','प्रोफ़ाइल बदली'),
('profile_update','te','ప్రొఫైల్ మార్చారు'),
('resume_create','en','Made a resume'),
('resume_create','hi','रिज़्यूमे बनाया'),
('resume_create','te','రెజ్యూమే తయారు చేశారు');
INSERT INTO reference_code_translation(reference_code_id,language_id,display_name)
SELECT r.id,l.id,t.display_name FROM reference_code r JOIN tmp_label t ON t.code=r.code JOIN language l ON l.language_code=t.language_code
ON DUPLICATE KEY UPDATE display_name=VALUES(display_name);
DROP TEMPORARY TABLE tmp_label;

INSERT INTO retention_rule(entity_name,delete_type,keep_months,rule_text) VALUES
('user_account','soft',36,'Soft-deleted on request. Name, email address and phone number are anonymised by sp_anonymise_user after 30 days, or after 36 months without a login.'),
('candidate_profile','soft',36,'Soft-deleted together with the account. Free text, date of birth and contacts are removed by sp_anonymise_user.'),
('organisation','soft',NULL,'Soft-deleted by an admin. Kept, because jobs and invoices refer to it.'),
('job_requirement','soft',NULL,'Only drafts can be deleted. Published jobs are closed and kept for reporting.'),
('candidate_contact','hard',0,'Removed when the candidate is anonymised.'),
('candidate_skill','hard',0,'Removed at once when the candidate takes it off the profile. Also: language, education, experience, project, certification, preferred city, block entry, gig service, gig availability.'),
('resume_version','anonymise',36,'The text is replaced when the candidate is anonymised. The row stays, because applications refer to it.'),
('user_session','hard',12,'Ended sessions are removed after 12 months by sp_apply_retention.'),
('notification_delivery','hard',12,'Removed after 12 months by sp_apply_retention.'),
('audit_event','append_only',84,'Never changed. Archived by month after 7 years.'),
('login_attempt','append_only',12,'Never changed. Archived after 12 months.'),
('wallet_ledger','append_only',96,'Never changed. Kept 8 years as a financial record.'),
('payment_order','append_only',96,'Amounts never change; only the status moves. Kept 8 years as a financial record.'),
('application_status_history','append_only',NULL,'Never changed. Holds no name or contact.'),
('profile_view_history','append_only',24,'Never changed. Archived after 24 months.'),
('profile_download_history','append_only',96,'Never changed. Kept with the ledger entry that paid for it.')
ON DUPLICATE KEY UPDATE rule_text=VALUES(rule_text);

INSERT INTO feature_flag(flag_code,description,is_enabled) VALUES ('job_alert_instant','Send job alerts at once',TRUE),('gig_marketplace','Show the gig pages',TRUE),('community','Show community posts',FALSE)
ON DUPLICATE KEY UPDATE description=VALUES(description);

-- ============================================================ 3. COLUMNS, CHECKS AND INDEX NAMES
DELIMITER //
DROP PROCEDURE IF EXISTS sp_tmp_step//
CREATE PROCEDURE sp_tmp_step(IN kind VARCHAR(10), IN tab VARCHAR(64), IN obj VARCHAR(64), IN body TEXT)
BEGIN
  DECLARE have INT;
  IF kind='check' THEN
    SELECT COUNT(*) INTO have FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND table_name=tab AND constraint_name=obj;
    SET @tmp_sql=CONCAT('ALTER TABLE `',tab,'` ADD CONSTRAINT `',obj,'` CHECK(',body,')');
  ELSEIF kind='column' THEN
    SELECT COUNT(*) INTO have FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name=tab AND column_name=obj;
    SET @tmp_sql=CONCAT('ALTER TABLE `',tab,'` ADD COLUMN `',obj,'` ',body);
  ELSEIF kind='drop index' THEN
    SELECT COUNT(*)=0 INTO have FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name=tab AND index_name=obj;
    SET @tmp_sql=CONCAT('ALTER TABLE `',tab,'` DROP INDEX `',obj,'`');
  ELSE
    SELECT COUNT(*) INTO have FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name=tab AND index_name=obj;
    SET @tmp_sql=CONCAT('ALTER TABLE `',tab,'` ADD ',IF(kind='fulltext','FULLTEXT ',''),'INDEX `',obj,'` ',body);
  END IF;
  IF have=0 THEN PREPARE s FROM @tmp_sql; EXECUTE s; DEALLOCATE PREPARE s; END IF;
END//

-- Every index is called idx_<table>_<columns> or uq_<table>_<columns>. If that is longer than 64 characters, the last columns are left out.
DROP PROCEDURE IF EXISTS sp_tmp_rename_index//
CREATE PROCEDURE sp_tmp_rename_index()
BEGIN
  DECLARE done INT DEFAULT 0; DECLARE t,i,n VARCHAR(255); DECLARE c TEXT; DECLARE nu INT;
  DECLARE cur CURSOR FOR SELECT table_name,index_name,GROUP_CONCAT(column_name ORDER BY seq_in_index),MAX(non_unique) FROM information_schema.statistics
    WHERE table_schema=DATABASE() AND index_name<>'PRIMARY' GROUP BY table_name,index_name;
  DECLARE CONTINUE HANDLER FOR NOT FOUND SET done=1;
  OPEN cur;
  l: LOOP
    FETCH cur INTO t,i,c,nu; IF done THEN LEAVE l; END IF;
    SET n=CONCAT(IF(nu=1,'idx_','uq_'),t,'_',REPLACE(c,',','_'));
    WHILE CHAR_LENGTH(n)>64 AND LOCATE(',',c)>0 DO SET c=LEFT(c,CHAR_LENGTH(c)-CHAR_LENGTH(SUBSTRING_INDEX(c,',',-1))-1); SET n=CONCAT(IF(nu=1,'idx_','uq_'),t,'_',REPLACE(c,',','_')); END WHILE;
    IF CHAR_LENGTH(n)<=64 AND n<>i AND NOT EXISTS (SELECT 1 FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name=t AND index_name=n) THEN
      SET @tmp_sql=CONCAT('ALTER TABLE `',t,'` RENAME INDEX `',i,'` TO `',n,'`'); PREPARE s FROM @tmp_sql; EXECUTE s; DEALLOCATE PREPARE s;
    END IF;
  END LOOP;
  CLOSE cur;
END//
DELIMITER ;

CALL sp_tmp_step('column','city','coordinate_source',"VARCHAR(80) NULL COMMENT 'Where latitude and longitude come from. NULL when there are none'");
UPDATE city SET coordinate_source='seed_city_centre_wgs84' WHERE latitude IS NOT NULL AND coordinate_source IS NULL;
CALL sp_tmp_step('check','city','chk_city_coordinates','(latitude IS NULL)=(longitude IS NULL) AND (latitude IS NULL OR (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180 AND coordinate_source IS NOT NULL))');
CALL sp_tmp_step('check','user_account','chk_user_account_email','email = CAST(LOWER(email) AS CHAR CHARACTER SET utf8mb4) COLLATE utf8mb4_bin');
CALL sp_tmp_step('check','user_account','chk_user_account_phone',"phone_e164 IS NULL OR (phone_country_code IS NOT NULL AND REGEXP_LIKE(phone_e164,'^[+][1-9][0-9]{6,14}$'))");
CALL sp_tmp_step('check','job_requirement','chk_job_requirement_currency','(min_salary IS NULL AND max_salary IS NULL) OR currency_code IS NOT NULL');
CALL sp_tmp_step('check','job_requirement','chk_job_requirement_salary_known','(min_salary IS NULL OR min_salary>0) AND (max_salary IS NULL OR max_salary>0)');
CALL sp_tmp_step('check','job_offer','chk_job_offer_currency','offered_salary IS NULL OR (offered_salary>0 AND currency_code IS NOT NULL)');
CALL sp_tmp_step('check','gig_worker_profile','chk_gig_worker_profile_currency','default_rate IS NULL OR currency_code IS NOT NULL');
CALL sp_tmp_step('check','gig_application','chk_gig_application_currency','proposed_amount IS NULL OR currency_code IS NOT NULL');
CALL sp_tmp_step('check','company_data_reference','chk_company_data_reference_salary','(salary_min IS NULL AND salary_max IS NULL) OR (currency_code IS NOT NULL AND (salary_max IS NULL OR salary_min IS NULL OR salary_max>=salary_min))');
CALL sp_tmp_step('check','candidate_assessment','chk_candidate_assessment_score','score IS NULL OR (maximum_score IS NOT NULL AND score BETWEEN 0 AND maximum_score)');
CALL sp_tmp_step('check','candidate_skill','chk_candidate_skill_years','years_experience IS NULL OR years_experience>=0');
CALL sp_tmp_step('check','course_enrolment','chk_course_enrolment_dates','completed_on IS NULL OR started_on IS NULL OR completed_on>=started_on');
CALL sp_tmp_step('check','user_session','chk_user_session_dates','last_activity_at>=started_at AND (ended_at IS NULL OR ended_at>=started_at)');
CALL sp_tmp_step('check','wallet_ledger','chk_wallet_ledger_reversal',"entry_type<>'reversal' OR original_entry_id IS NOT NULL");
CALL sp_tmp_step('index','audit_event','idx_audit_event_action_code_event_time','(action_code,event_time)');
CALL sp_tmp_rename_index();
-- Candidate search reads one city and a range of experience, so both are in one index. The index on the city alone is then superfluous.
CALL sp_tmp_step('index','candidate_profile','idx_candidate_profile_current_city_id_total_experience_months','(current_city_id,total_experience_months)');
CALL sp_tmp_step('drop index','candidate_profile','idx_candidate_profile_current_city_id','');
-- Names and titles are searched by the start of any word. LIKE '% word%' reads the whole table; a full-text index does not.
CALL sp_tmp_step('fulltext','organisation','idx_organisation_organisation_name','(organisation_name)');
CALL sp_tmp_step('fulltext','user_account','idx_user_account_display_name','(display_name)');
CALL sp_tmp_step('fulltext','gig_request','idx_gig_request_title','(title)');
DROP PROCEDURE sp_tmp_step;
DROP PROCEDURE sp_tmp_rename_index;

-- ============================================================ 4. RULES THAT NEED MORE THAN ONE ROW
DELIMITER //
-- Codes: every enumeration column must hold an active code. One shared lookup table cannot be reached by a plain foreign key, so triggers check it.
DROP TRIGGER IF EXISTS trg_user_account_code_bi//
CREATE TRIGGER trg_user_account_code_bi BEFORE INSERT ON user_account FOR EACH ROW
BEGIN
  IF NEW.account_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='account_status' AND code=CONVERT(NEW.account_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='user_account.account_status is not an active code of reference_code.account_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_user_account_code_bu//
CREATE TRIGGER trg_user_account_code_bu BEFORE UPDATE ON user_account FOR EACH ROW
BEGIN
  IF NOT (NEW.account_status <=> OLD.account_status) AND NEW.account_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='account_status' AND code=CONVERT(NEW.account_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='user_account.account_status is not an active code of reference_code.account_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_code_bi//
CREATE TRIGGER trg_organisation_code_bi BEFORE INSERT ON organisation FOR EACH ROW
BEGIN
  IF NEW.account_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='organisation_account_status' AND code=CONVERT(NEW.account_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation.account_status is not an active code of reference_code.organisation_account_status';
  END IF;
  IF NEW.verification_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='verification_status' AND code=CONVERT(NEW.verification_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation.verification_status is not an active code of reference_code.verification_status';
  END IF;
  IF NEW.organisation_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='organisation_type' AND code=CONVERT(NEW.organisation_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation.organisation_type is not an active code of reference_code.organisation_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_code_bu//
CREATE TRIGGER trg_organisation_code_bu BEFORE UPDATE ON organisation FOR EACH ROW
BEGIN
  IF NOT (NEW.account_status <=> OLD.account_status) AND NEW.account_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='organisation_account_status' AND code=CONVERT(NEW.account_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation.account_status is not an active code of reference_code.organisation_account_status';
  END IF;
  IF NOT (NEW.verification_status <=> OLD.verification_status) AND NEW.verification_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='verification_status' AND code=CONVERT(NEW.verification_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation.verification_status is not an active code of reference_code.verification_status';
  END IF;
  IF NOT (NEW.organisation_type <=> OLD.organisation_type) AND NEW.organisation_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='organisation_type' AND code=CONVERT(NEW.organisation_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation.organisation_type is not an active code of reference_code.organisation_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_identifier_code_bi//
CREATE TRIGGER trg_organisation_identifier_code_bi BEFORE INSERT ON organisation_identifier FOR EACH ROW
BEGIN
  IF NEW.verification_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='verification_status' AND code=CONVERT(NEW.verification_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_identifier.verification_status is not an active code of reference_code.verification_status';
  END IF;
  IF NEW.identifier_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='organisation_identifier_type' AND code=CONVERT(NEW.identifier_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_identifier.identifier_type is not an active code of reference_code.organisation_identifier_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_identifier_code_bu//
CREATE TRIGGER trg_organisation_identifier_code_bu BEFORE UPDATE ON organisation_identifier FOR EACH ROW
BEGIN
  IF NOT (NEW.verification_status <=> OLD.verification_status) AND NEW.verification_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='verification_status' AND code=CONVERT(NEW.verification_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_identifier.verification_status is not an active code of reference_code.verification_status';
  END IF;
  IF NOT (NEW.identifier_type <=> OLD.identifier_type) AND NEW.identifier_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='organisation_identifier_type' AND code=CONVERT(NEW.identifier_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_identifier.identifier_type is not an active code of reference_code.organisation_identifier_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_identity_verification_code_bi//
CREATE TRIGGER trg_identity_verification_code_bi BEFORE INSERT ON identity_verification FOR EACH ROW
BEGIN
  IF NEW.verification_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='verification_status' AND code=CONVERT(NEW.verification_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='identity_verification.verification_status is not an active code of reference_code.verification_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_identity_verification_code_bu//
CREATE TRIGGER trg_identity_verification_code_bu BEFORE UPDATE ON identity_verification FOR EACH ROW
BEGIN
  IF NOT (NEW.verification_status <=> OLD.verification_status) AND NEW.verification_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='verification_status' AND code=CONVERT(NEW.verification_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='identity_verification.verification_status is not an active code of reference_code.verification_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_user_code_bi//
CREATE TRIGGER trg_organisation_user_code_bi BEFORE INSERT ON organisation_user FOR EACH ROW
BEGIN
  IF NEW.membership_role IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='membership_role' AND code=CONVERT(NEW.membership_role USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_user.membership_role is not an active code of reference_code.membership_role';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_user_code_bu//
CREATE TRIGGER trg_organisation_user_code_bu BEFORE UPDATE ON organisation_user FOR EACH ROW
BEGIN
  IF NOT (NEW.membership_role <=> OLD.membership_role) AND NEW.membership_role IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='membership_role' AND code=CONVERT(NEW.membership_role USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_user.membership_role is not an active code of reference_code.membership_role';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_consent_record_code_bi//
CREATE TRIGGER trg_consent_record_code_bi BEFORE INSERT ON consent_record FOR EACH ROW
BEGIN
  IF NEW.consent_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='consent_type' AND code=CONVERT(NEW.consent_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='consent_record.consent_type is not an active code of reference_code.consent_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_consent_record_code_bu//
CREATE TRIGGER trg_consent_record_code_bu BEFORE UPDATE ON consent_record FOR EACH ROW
BEGIN
  IF NOT (NEW.consent_type <=> OLD.consent_type) AND NEW.consent_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='consent_type' AND code=CONVERT(NEW.consent_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='consent_record.consent_type is not an active code of reference_code.consent_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_audit_event_code_bi//
CREATE TRIGGER trg_audit_event_code_bi BEFORE INSERT ON audit_event FOR EACH ROW
BEGIN
  IF NEW.outcome IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='audit_outcome' AND code=CONVERT(NEW.outcome USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='audit_event.outcome is not an active code of reference_code.audit_outcome';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_audit_event_code_bu//
CREATE TRIGGER trg_audit_event_code_bu BEFORE UPDATE ON audit_event FOR EACH ROW
BEGIN
  IF NOT (NEW.outcome <=> OLD.outcome) AND NEW.outcome IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='audit_outcome' AND code=CONVERT(NEW.outcome USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='audit_event.outcome is not an active code of reference_code.audit_outcome';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_contact_code_bi//
CREATE TRIGGER trg_candidate_contact_code_bi BEFORE INSERT ON candidate_contact FOR EACH ROW
BEGIN
  IF NEW.contact_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='contact_type' AND code=CONVERT(NEW.contact_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_contact.contact_type is not an active code of reference_code.contact_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_contact_code_bu//
CREATE TRIGGER trg_candidate_contact_code_bu BEFORE UPDATE ON candidate_contact FOR EACH ROW
BEGIN
  IF NOT (NEW.contact_type <=> OLD.contact_type) AND NEW.contact_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='contact_type' AND code=CONVERT(NEW.contact_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_contact.contact_type is not an active code of reference_code.contact_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_profile_code_bi//
CREATE TRIGGER trg_candidate_profile_code_bi BEFORE INSERT ON candidate_profile FOR EACH ROW
BEGIN
  IF NEW.profile_visibility IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='visibility' AND code=CONVERT(NEW.profile_visibility USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_profile.profile_visibility is not an active code of reference_code.visibility';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_profile_code_bu//
CREATE TRIGGER trg_candidate_profile_code_bu BEFORE UPDATE ON candidate_profile FOR EACH ROW
BEGIN
  IF NOT (NEW.profile_visibility <=> OLD.profile_visibility) AND NEW.profile_visibility IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='visibility' AND code=CONVERT(NEW.profile_visibility USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_profile.profile_visibility is not an active code of reference_code.visibility';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_user_preference_code_bi//
CREATE TRIGGER trg_user_preference_code_bi BEFORE INSERT ON user_preference FOR EACH ROW
BEGIN
  IF NEW.profile_visibility IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='visibility' AND code=CONVERT(NEW.profile_visibility USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='user_preference.profile_visibility is not an active code of reference_code.visibility';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_user_preference_code_bu//
CREATE TRIGGER trg_user_preference_code_bu BEFORE UPDATE ON user_preference FOR EACH ROW
BEGIN
  IF NOT (NEW.profile_visibility <=> OLD.profile_visibility) AND NEW.profile_visibility IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='visibility' AND code=CONVERT(NEW.profile_visibility USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='user_preference.profile_visibility is not an active code of reference_code.visibility';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_skill_code_bi//
CREATE TRIGGER trg_candidate_skill_code_bi BEFORE INSERT ON candidate_skill FOR EACH ROW
BEGIN
  IF NEW.proficiency_level IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='skill_level' AND code=CONVERT(NEW.proficiency_level USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_skill.proficiency_level is not an active code of reference_code.skill_level';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_skill_code_bu//
CREATE TRIGGER trg_candidate_skill_code_bu BEFORE UPDATE ON candidate_skill FOR EACH ROW
BEGIN
  IF NOT (NEW.proficiency_level <=> OLD.proficiency_level) AND NEW.proficiency_level IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='skill_level' AND code=CONVERT(NEW.proficiency_level USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_skill.proficiency_level is not an active code of reference_code.skill_level';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_language_code_bi//
CREATE TRIGGER trg_candidate_language_code_bi BEFORE INSERT ON candidate_language FOR EACH ROW
BEGIN
  IF NEW.proficiency_level IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='language_level' AND code=CONVERT(NEW.proficiency_level USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_language.proficiency_level is not an active code of reference_code.language_level';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_language_code_bu//
CREATE TRIGGER trg_candidate_language_code_bu BEFORE UPDATE ON candidate_language FOR EACH ROW
BEGIN
  IF NOT (NEW.proficiency_level <=> OLD.proficiency_level) AND NEW.proficiency_level IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='language_level' AND code=CONVERT(NEW.proficiency_level USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_language.proficiency_level is not an active code of reference_code.language_level';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_project_code_bi//
CREATE TRIGGER trg_candidate_project_code_bi BEFORE INSERT ON candidate_project FOR EACH ROW
BEGIN
  IF NEW.project_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='project_type' AND code=CONVERT(NEW.project_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_project.project_type is not an active code of reference_code.project_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_project_code_bu//
CREATE TRIGGER trg_candidate_project_code_bu BEFORE UPDATE ON candidate_project FOR EACH ROW
BEGIN
  IF NOT (NEW.project_type <=> OLD.project_type) AND NEW.project_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='project_type' AND code=CONVERT(NEW.project_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_project.project_type is not an active code of reference_code.project_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_course_enrolment_code_bi//
CREATE TRIGGER trg_course_enrolment_code_bi BEFORE INSERT ON course_enrolment FOR EACH ROW
BEGIN
  IF NEW.enrolment_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='enrolment_status' AND code=CONVERT(NEW.enrolment_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='course_enrolment.enrolment_status is not an active code of reference_code.enrolment_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_course_enrolment_code_bu//
CREATE TRIGGER trg_course_enrolment_code_bu BEFORE UPDATE ON course_enrolment FOR EACH ROW
BEGIN
  IF NOT (NEW.enrolment_status <=> OLD.enrolment_status) AND NEW.enrolment_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='enrolment_status' AND code=CONVERT(NEW.enrolment_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='course_enrolment.enrolment_status is not an active code of reference_code.enrolment_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_requirement_code_bi//
CREATE TRIGGER trg_job_requirement_code_bi BEFORE INSERT ON job_requirement FOR EACH ROW
BEGIN
  IF NEW.job_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='job_status' AND code=CONVERT(NEW.job_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement.job_status is not an active code of reference_code.job_status';
  END IF;
  IF NEW.publish_state IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='publish_state' AND code=CONVERT(NEW.publish_state USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement.publish_state is not an active code of reference_code.publish_state';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_requirement_code_bu//
CREATE TRIGGER trg_job_requirement_code_bu BEFORE UPDATE ON job_requirement FOR EACH ROW
BEGIN
  IF NOT (NEW.job_status <=> OLD.job_status) AND NEW.job_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='job_status' AND code=CONVERT(NEW.job_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement.job_status is not an active code of reference_code.job_status';
  END IF;
  IF NOT (NEW.publish_state <=> OLD.publish_state) AND NEW.publish_state IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='publish_state' AND code=CONVERT(NEW.publish_state USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement.publish_state is not an active code of reference_code.publish_state';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_application_code_bi//
CREATE TRIGGER trg_job_application_code_bi BEFORE INSERT ON job_application FOR EACH ROW
BEGIN
  IF NEW.application_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_status' AND code=CONVERT(NEW.application_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_application.application_status is not an active code of reference_code.application_status';
  END IF;
  IF NEW.source_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_source' AND code=CONVERT(NEW.source_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_application.source_code is not an active code of reference_code.application_source';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_application_code_bu//
CREATE TRIGGER trg_job_application_code_bu BEFORE UPDATE ON job_application FOR EACH ROW
BEGIN
  IF NOT (NEW.application_status <=> OLD.application_status) AND NEW.application_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_status' AND code=CONVERT(NEW.application_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_application.application_status is not an active code of reference_code.application_status';
  END IF;
  IF NOT (NEW.source_code <=> OLD.source_code) AND NEW.source_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_source' AND code=CONVERT(NEW.source_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_application.source_code is not an active code of reference_code.application_source';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_application_status_history_code_bi//
CREATE TRIGGER trg_application_status_history_code_bi BEFORE INSERT ON application_status_history FOR EACH ROW
BEGIN
  IF NEW.new_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_status' AND code=CONVERT(NEW.new_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='application_status_history.new_status is not an active code of reference_code.application_status';
  END IF;
  IF NEW.old_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_status' AND code=CONVERT(NEW.old_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='application_status_history.old_status is not an active code of reference_code.application_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_application_status_history_code_bu//
CREATE TRIGGER trg_application_status_history_code_bu BEFORE UPDATE ON application_status_history FOR EACH ROW
BEGIN
  IF NOT (NEW.new_status <=> OLD.new_status) AND NEW.new_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_status' AND code=CONVERT(NEW.new_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='application_status_history.new_status is not an active code of reference_code.application_status';
  END IF;
  IF NOT (NEW.old_status <=> OLD.old_status) AND NEW.old_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='application_status' AND code=CONVERT(NEW.old_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='application_status_history.old_status is not an active code of reference_code.application_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_questionnaire_question_code_bi//
CREATE TRIGGER trg_questionnaire_question_code_bi BEFORE INSERT ON questionnaire_question FOR EACH ROW
BEGIN
  IF NEW.question_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='question_type' AND code=CONVERT(NEW.question_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='questionnaire_question.question_type is not an active code of reference_code.question_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_questionnaire_question_code_bu//
CREATE TRIGGER trg_questionnaire_question_code_bu BEFORE UPDATE ON questionnaire_question FOR EACH ROW
BEGIN
  IF NOT (NEW.question_type <=> OLD.question_type) AND NEW.question_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='question_type' AND code=CONVERT(NEW.question_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='questionnaire_question.question_type is not an active code of reference_code.question_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_interview_code_bi//
CREATE TRIGGER trg_interview_code_bi BEFORE INSERT ON interview FOR EACH ROW
BEGIN
  IF NEW.interview_mode IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='interview_mode' AND code=CONVERT(NEW.interview_mode USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='interview.interview_mode is not an active code of reference_code.interview_mode';
  END IF;
  IF NEW.interview_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='interview_status' AND code=CONVERT(NEW.interview_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='interview.interview_status is not an active code of reference_code.interview_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_interview_code_bu//
CREATE TRIGGER trg_interview_code_bu BEFORE UPDATE ON interview FOR EACH ROW
BEGIN
  IF NOT (NEW.interview_mode <=> OLD.interview_mode) AND NEW.interview_mode IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='interview_mode' AND code=CONVERT(NEW.interview_mode USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='interview.interview_mode is not an active code of reference_code.interview_mode';
  END IF;
  IF NOT (NEW.interview_status <=> OLD.interview_status) AND NEW.interview_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='interview_status' AND code=CONVERT(NEW.interview_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='interview.interview_status is not an active code of reference_code.interview_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_offer_code_bi//
CREATE TRIGGER trg_job_offer_code_bi BEFORE INSERT ON job_offer FOR EACH ROW
BEGIN
  IF NEW.offer_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='offer_status' AND code=CONVERT(NEW.offer_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_offer.offer_status is not an active code of reference_code.offer_status';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_offer.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_offer_code_bu//
CREATE TRIGGER trg_job_offer_code_bu BEFORE UPDATE ON job_offer FOR EACH ROW
BEGIN
  IF NOT (NEW.offer_status <=> OLD.offer_status) AND NEW.offer_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='offer_status' AND code=CONVERT(NEW.offer_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_offer.offer_status is not an active code of reference_code.offer_status';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_offer.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_employer_shortlist_code_bi//
CREATE TRIGGER trg_employer_shortlist_code_bi BEFORE INSERT ON employer_shortlist FOR EACH ROW
BEGIN
  IF NEW.shortlist_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='employer_shortlist_status' AND code=CONVERT(NEW.shortlist_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='employer_shortlist.shortlist_status is not an active code of reference_code.employer_shortlist_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_employer_shortlist_code_bu//
CREATE TRIGGER trg_employer_shortlist_code_bu BEFORE UPDATE ON employer_shortlist FOR EACH ROW
BEGIN
  IF NOT (NEW.shortlist_status <=> OLD.shortlist_status) AND NEW.shortlist_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='employer_shortlist_status' AND code=CONVERT(NEW.shortlist_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='employer_shortlist.shortlist_status is not an active code of reference_code.employer_shortlist_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_job_activity_code_bi//
CREATE TRIGGER trg_candidate_job_activity_code_bi BEFORE INSERT ON candidate_job_activity FOR EACH ROW
BEGIN
  IF NEW.activity_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='candidate_job_activity_type' AND code=CONVERT(NEW.activity_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_job_activity.activity_type is not an active code of reference_code.candidate_job_activity_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_job_activity_code_bu//
CREATE TRIGGER trg_candidate_job_activity_code_bu BEFORE UPDATE ON candidate_job_activity FOR EACH ROW
BEGIN
  IF NOT (NEW.activity_type <=> OLD.activity_type) AND NEW.activity_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='candidate_job_activity_type' AND code=CONVERT(NEW.activity_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_job_activity.activity_type is not an active code of reference_code.candidate_job_activity_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_sourcing_request_code_bi//
CREATE TRIGGER trg_sourcing_request_code_bi BEFORE INSERT ON sourcing_request FOR EACH ROW
BEGIN
  IF NEW.request_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='sourcing_request_status' AND code=CONVERT(NEW.request_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='sourcing_request.request_status is not an active code of reference_code.sourcing_request_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_sourcing_request_code_bu//
CREATE TRIGGER trg_sourcing_request_code_bu BEFORE UPDATE ON sourcing_request FOR EACH ROW
BEGIN
  IF NOT (NEW.request_status <=> OLD.request_status) AND NEW.request_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='sourcing_request_status' AND code=CONVERT(NEW.request_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='sourcing_request.request_status is not an active code of reference_code.sourcing_request_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_sourcing_shortlist_code_bi//
CREATE TRIGGER trg_sourcing_shortlist_code_bi BEFORE INSERT ON sourcing_shortlist FOR EACH ROW
BEGIN
  IF NEW.shortlist_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='sourcing_shortlist_status' AND code=CONVERT(NEW.shortlist_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='sourcing_shortlist.shortlist_status is not an active code of reference_code.sourcing_shortlist_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_sourcing_shortlist_code_bu//
CREATE TRIGGER trg_sourcing_shortlist_code_bu BEFORE UPDATE ON sourcing_shortlist FOR EACH ROW
BEGIN
  IF NOT (NEW.shortlist_status <=> OLD.shortlist_status) AND NEW.shortlist_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='sourcing_shortlist_status' AND code=CONVERT(NEW.shortlist_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='sourcing_shortlist.shortlist_status is not an active code of reference_code.sourcing_shortlist_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_outreach_batch_code_bi//
CREATE TRIGGER trg_outreach_batch_code_bi BEFORE INSERT ON outreach_batch FOR EACH ROW
BEGIN
  IF NEW.batch_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='outreach_batch_status' AND code=CONVERT(NEW.batch_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='outreach_batch.batch_status is not an active code of reference_code.outreach_batch_status';
  END IF;
  IF NEW.channel_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='message_channel' AND code=CONVERT(NEW.channel_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='outreach_batch.channel_code is not an active code of reference_code.message_channel';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_outreach_batch_code_bu//
CREATE TRIGGER trg_outreach_batch_code_bu BEFORE UPDATE ON outreach_batch FOR EACH ROW
BEGIN
  IF NOT (NEW.batch_status <=> OLD.batch_status) AND NEW.batch_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='outreach_batch_status' AND code=CONVERT(NEW.batch_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='outreach_batch.batch_status is not an active code of reference_code.outreach_batch_status';
  END IF;
  IF NOT (NEW.channel_code <=> OLD.channel_code) AND NEW.channel_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='message_channel' AND code=CONVERT(NEW.channel_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='outreach_batch.channel_code is not an active code of reference_code.message_channel';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_outreach_recipient_code_bi//
CREATE TRIGGER trg_outreach_recipient_code_bi BEFORE INSERT ON outreach_recipient FOR EACH ROW
BEGIN
  IF NEW.delivery_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='outreach_delivery_status' AND code=CONVERT(NEW.delivery_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='outreach_recipient.delivery_status is not an active code of reference_code.outreach_delivery_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_outreach_recipient_code_bu//
CREATE TRIGGER trg_outreach_recipient_code_bu BEFORE UPDATE ON outreach_recipient FOR EACH ROW
BEGIN
  IF NOT (NEW.delivery_status <=> OLD.delivery_status) AND NEW.delivery_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='outreach_delivery_status' AND code=CONVERT(NEW.delivery_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='outreach_recipient.delivery_status is not an active code of reference_code.outreach_delivery_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_service_code_bi//
CREATE TRIGGER trg_gig_service_code_bi BEFORE INSERT ON gig_service FOR EACH ROW
BEGIN
  IF NEW.rate_unit IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_rate_unit' AND code=CONVERT(NEW.rate_unit USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_service.rate_unit is not an active code of reference_code.gig_rate_unit';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_service.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_service_code_bu//
CREATE TRIGGER trg_gig_service_code_bu BEFORE UPDATE ON gig_service FOR EACH ROW
BEGIN
  IF NOT (NEW.rate_unit <=> OLD.rate_unit) AND NEW.rate_unit IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_rate_unit' AND code=CONVERT(NEW.rate_unit USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_service.rate_unit is not an active code of reference_code.gig_rate_unit';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_service.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_request_code_bi//
CREATE TRIGGER trg_gig_request_code_bi BEFORE INSERT ON gig_request FOR EACH ROW
BEGIN
  IF NEW.pricing_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_rate_unit' AND code=CONVERT(NEW.pricing_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_request.pricing_type is not an active code of reference_code.gig_rate_unit';
  END IF;
  IF NEW.gig_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_status' AND code=CONVERT(NEW.gig_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_request.gig_status is not an active code of reference_code.gig_status';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_request.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_request_code_bu//
CREATE TRIGGER trg_gig_request_code_bu BEFORE UPDATE ON gig_request FOR EACH ROW
BEGIN
  IF NOT (NEW.pricing_type <=> OLD.pricing_type) AND NEW.pricing_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_rate_unit' AND code=CONVERT(NEW.pricing_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_request.pricing_type is not an active code of reference_code.gig_rate_unit';
  END IF;
  IF NOT (NEW.gig_status <=> OLD.gig_status) AND NEW.gig_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_status' AND code=CONVERT(NEW.gig_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_request.gig_status is not an active code of reference_code.gig_status';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_request.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_application_code_bi//
CREATE TRIGGER trg_gig_application_code_bi BEFORE INSERT ON gig_application FOR EACH ROW
BEGIN
  IF NEW.application_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_application_status' AND code=CONVERT(NEW.application_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_application.application_status is not an active code of reference_code.gig_application_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_application_code_bu//
CREATE TRIGGER trg_gig_application_code_bu BEFORE UPDATE ON gig_application FOR EACH ROW
BEGIN
  IF NOT (NEW.application_status <=> OLD.application_status) AND NEW.application_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_application_status' AND code=CONVERT(NEW.application_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_application.application_status is not an active code of reference_code.gig_application_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_assignment_code_bi//
CREATE TRIGGER trg_gig_assignment_code_bi BEFORE INSERT ON gig_assignment FOR EACH ROW
BEGIN
  IF NEW.assignment_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_assignment_status' AND code=CONVERT(NEW.assignment_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_assignment.assignment_status is not an active code of reference_code.gig_assignment_status';
  END IF;
  IF NEW.external_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_external_status' AND code=CONVERT(NEW.external_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_assignment.external_status is not an active code of reference_code.gig_external_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_assignment_code_bu//
CREATE TRIGGER trg_gig_assignment_code_bu BEFORE UPDATE ON gig_assignment FOR EACH ROW
BEGIN
  IF NOT (NEW.assignment_status <=> OLD.assignment_status) AND NEW.assignment_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_assignment_status' AND code=CONVERT(NEW.assignment_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_assignment.assignment_status is not an active code of reference_code.gig_assignment_status';
  END IF;
  IF NOT (NEW.external_status <=> OLD.external_status) AND NEW.external_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_external_status' AND code=CONVERT(NEW.external_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_assignment.external_status is not an active code of reference_code.gig_external_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_availability_code_bi//
CREATE TRIGGER trg_gig_availability_code_bi BEFORE INSERT ON gig_availability FOR EACH ROW
BEGIN
  IF NEW.availability_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_availability_status' AND code=CONVERT(NEW.availability_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_availability.availability_status is not an active code of reference_code.gig_availability_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_availability_code_bu//
CREATE TRIGGER trg_gig_availability_code_bu BEFORE UPDATE ON gig_availability FOR EACH ROW
BEGIN
  IF NOT (NEW.availability_status <=> OLD.availability_status) AND NEW.availability_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_availability_status' AND code=CONVERT(NEW.availability_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_availability.availability_status is not an active code of reference_code.gig_availability_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_worker_list_code_bi//
CREATE TRIGGER trg_gig_worker_list_code_bi BEFORE INSERT ON gig_worker_list FOR EACH ROW
BEGIN
  IF NEW.list_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_list_type' AND code=CONVERT(NEW.list_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_worker_list.list_type is not an active code of reference_code.gig_list_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_worker_list_code_bu//
CREATE TRIGGER trg_gig_worker_list_code_bu BEFORE UPDATE ON gig_worker_list FOR EACH ROW
BEGIN
  IF NOT (NEW.list_type <=> OLD.list_type) AND NEW.list_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='gig_list_type' AND code=CONVERT(NEW.list_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_worker_list.list_type is not an active code of reference_code.gig_list_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_subscription_licence_code_bi//
CREATE TRIGGER trg_subscription_licence_code_bi BEFORE INSERT ON subscription_licence FOR EACH ROW
BEGIN
  IF NEW.licence_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='licence_status' AND code=CONVERT(NEW.licence_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='subscription_licence.licence_status is not an active code of reference_code.licence_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_subscription_licence_code_bu//
CREATE TRIGGER trg_subscription_licence_code_bu BEFORE UPDATE ON subscription_licence FOR EACH ROW
BEGIN
  IF NOT (NEW.licence_status <=> OLD.licence_status) AND NEW.licence_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='licence_status' AND code=CONVERT(NEW.licence_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='subscription_licence.licence_status is not an active code of reference_code.licence_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_subscription_period_code_bi//
CREATE TRIGGER trg_subscription_period_code_bi BEFORE INSERT ON subscription_period FOR EACH ROW
BEGIN
  IF NEW.subscription_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='subscription_status' AND code=CONVERT(NEW.subscription_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='subscription_period.subscription_status is not an active code of reference_code.subscription_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_subscription_period_code_bu//
CREATE TRIGGER trg_subscription_period_code_bu BEFORE UPDATE ON subscription_period FOR EACH ROW
BEGIN
  IF NOT (NEW.subscription_status <=> OLD.subscription_status) AND NEW.subscription_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='subscription_status' AND code=CONVERT(NEW.subscription_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='subscription_period.subscription_status is not an active code of reference_code.subscription_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_payment_order_code_bi//
CREATE TRIGGER trg_payment_order_code_bi BEFORE INSERT ON payment_order FOR EACH ROW
BEGIN
  IF NEW.payment_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='payment_status' AND code=CONVERT(NEW.payment_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_order.payment_status is not an active code of reference_code.payment_status';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_order.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_payment_order_code_bu//
CREATE TRIGGER trg_payment_order_code_bu BEFORE UPDATE ON payment_order FOR EACH ROW
BEGIN
  IF NOT (NEW.payment_status <=> OLD.payment_status) AND NEW.payment_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='payment_status' AND code=CONVERT(NEW.payment_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_order.payment_status is not an active code of reference_code.payment_status';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_order.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_payment_refund_code_bi//
CREATE TRIGGER trg_payment_refund_code_bi BEFORE INSERT ON payment_refund FOR EACH ROW
BEGIN
  IF NEW.refund_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='refund_status' AND code=CONVERT(NEW.refund_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_refund.refund_status is not an active code of reference_code.refund_status';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_refund.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_payment_refund_code_bu//
CREATE TRIGGER trg_payment_refund_code_bu BEFORE UPDATE ON payment_refund FOR EACH ROW
BEGIN
  IF NOT (NEW.refund_status <=> OLD.refund_status) AND NEW.refund_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='refund_status' AND code=CONVERT(NEW.refund_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_refund.refund_status is not an active code of reference_code.refund_status';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_refund.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_invoice_code_bi//
CREATE TRIGGER trg_invoice_code_bi BEFORE INSERT ON invoice FOR EACH ROW
BEGIN
  IF NEW.invoice_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='invoice_status' AND code=CONVERT(NEW.invoice_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='invoice.invoice_status is not an active code of reference_code.invoice_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_invoice_code_bu//
CREATE TRIGGER trg_invoice_code_bu BEFORE UPDATE ON invoice FOR EACH ROW
BEGIN
  IF NOT (NEW.invoice_status <=> OLD.invoice_status) AND NEW.invoice_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='invoice_status' AND code=CONVERT(NEW.invoice_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='invoice.invoice_status is not an active code of reference_code.invoice_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_wallet_code_bi//
CREATE TRIGGER trg_wallet_code_bi BEFORE INSERT ON wallet FOR EACH ROW
BEGIN
  IF NEW.wallet_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='wallet_status' AND code=CONVERT(NEW.wallet_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet.wallet_status is not an active code of reference_code.wallet_status';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_wallet_code_bu//
CREATE TRIGGER trg_wallet_code_bu BEFORE UPDATE ON wallet FOR EACH ROW
BEGIN
  IF NOT (NEW.wallet_status <=> OLD.wallet_status) AND NEW.wallet_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='wallet_status' AND code=CONVERT(NEW.wallet_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet.wallet_status is not an active code of reference_code.wallet_status';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_wallet_ledger_code_bi//
CREATE TRIGGER trg_wallet_ledger_code_bi BEFORE INSERT ON wallet_ledger FOR EACH ROW
BEGIN
  IF NEW.entry_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='wallet_entry_type' AND code=CONVERT(NEW.entry_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger.entry_type is not an active code of reference_code.wallet_entry_type';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_wallet_ledger_code_bu//
CREATE TRIGGER trg_wallet_ledger_code_bu BEFORE UPDATE ON wallet_ledger FOR EACH ROW
BEGIN
  IF NOT (NEW.entry_type <=> OLD.entry_type) AND NEW.entry_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='wallet_entry_type' AND code=CONVERT(NEW.entry_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger.entry_type is not an active code of reference_code.wallet_entry_type';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_credit_consumption_code_bi//
CREATE TRIGGER trg_credit_consumption_code_bi BEFORE INSERT ON credit_consumption FOR EACH ROW
BEGIN
  IF NEW.usage_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='credit_usage_type' AND code=CONVERT(NEW.usage_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='credit_consumption.usage_type is not an active code of reference_code.credit_usage_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_credit_consumption_code_bu//
CREATE TRIGGER trg_credit_consumption_code_bu BEFORE UPDATE ON credit_consumption FOR EACH ROW
BEGIN
  IF NOT (NEW.usage_type <=> OLD.usage_type) AND NEW.usage_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='credit_usage_type' AND code=CONVERT(NEW.usage_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='credit_consumption.usage_type is not an active code of reference_code.credit_usage_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_alert_preference_code_bi//
CREATE TRIGGER trg_job_alert_preference_code_bi BEFORE INSERT ON job_alert_preference FOR EACH ROW
BEGIN
  IF NEW.frequency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='alert_frequency' AND code=CONVERT(NEW.frequency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_alert_preference.frequency_code is not an active code of reference_code.alert_frequency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_alert_preference_code_bu//
CREATE TRIGGER trg_job_alert_preference_code_bu BEFORE UPDATE ON job_alert_preference FOR EACH ROW
BEGIN
  IF NOT (NEW.frequency_code <=> OLD.frequency_code) AND NEW.frequency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='alert_frequency' AND code=CONVERT(NEW.frequency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_alert_preference.frequency_code is not an active code of reference_code.alert_frequency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_notification_delivery_code_bi//
CREATE TRIGGER trg_notification_delivery_code_bi BEFORE INSERT ON notification_delivery FOR EACH ROW
BEGIN
  IF NEW.delivery_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='delivery_status' AND code=CONVERT(NEW.delivery_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='notification_delivery.delivery_status is not an active code of reference_code.delivery_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_notification_delivery_code_bu//
CREATE TRIGGER trg_notification_delivery_code_bu BEFORE UPDATE ON notification_delivery FOR EACH ROW
BEGIN
  IF NOT (NEW.delivery_status <=> OLD.delivery_status) AND NEW.delivery_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='delivery_status' AND code=CONVERT(NEW.delivery_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='notification_delivery.delivery_status is not an active code of reference_code.delivery_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_community_post_code_bi//
CREATE TRIGGER trg_community_post_code_bi BEFORE INSERT ON community_post FOR EACH ROW
BEGIN
  IF NEW.post_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='post_status' AND code=CONVERT(NEW.post_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='community_post.post_status is not an active code of reference_code.post_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_community_post_code_bu//
CREATE TRIGGER trg_community_post_code_bu BEFORE UPDATE ON community_post FOR EACH ROW
BEGIN
  IF NOT (NEW.post_status <=> OLD.post_status) AND NEW.post_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='post_status' AND code=CONVERT(NEW.post_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='community_post.post_status is not an active code of reference_code.post_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_community_reaction_code_bi//
CREATE TRIGGER trg_community_reaction_code_bi BEFORE INSERT ON community_reaction FOR EACH ROW
BEGIN
  IF NEW.reaction_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='reaction_type' AND code=CONVERT(NEW.reaction_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='community_reaction.reaction_type is not an active code of reference_code.reaction_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_community_reaction_code_bu//
CREATE TRIGGER trg_community_reaction_code_bu BEFORE UPDATE ON community_reaction FOR EACH ROW
BEGIN
  IF NOT (NEW.reaction_type <=> OLD.reaction_type) AND NEW.reaction_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='reaction_type' AND code=CONVERT(NEW.reaction_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='community_reaction.reaction_type is not an active code of reference_code.reaction_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_support_ticket_code_bi//
CREATE TRIGGER trg_support_ticket_code_bi BEFORE INSERT ON support_ticket FOR EACH ROW
BEGIN
  IF NEW.ticket_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='ticket_status' AND code=CONVERT(NEW.ticket_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='support_ticket.ticket_status is not an active code of reference_code.ticket_status';
  END IF;
  IF NEW.priority_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='ticket_priority' AND code=CONVERT(NEW.priority_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='support_ticket.priority_code is not an active code of reference_code.ticket_priority';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_support_ticket_code_bu//
CREATE TRIGGER trg_support_ticket_code_bu BEFORE UPDATE ON support_ticket FOR EACH ROW
BEGIN
  IF NOT (NEW.ticket_status <=> OLD.ticket_status) AND NEW.ticket_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='ticket_status' AND code=CONVERT(NEW.ticket_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='support_ticket.ticket_status is not an active code of reference_code.ticket_status';
  END IF;
  IF NOT (NEW.priority_code <=> OLD.priority_code) AND NEW.priority_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='ticket_priority' AND code=CONVERT(NEW.priority_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='support_ticket.priority_code is not an active code of reference_code.ticket_priority';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_referral_event_code_bi//
CREATE TRIGGER trg_referral_event_code_bi BEFORE INSERT ON referral_event FOR EACH ROW
BEGIN
  IF NEW.referral_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='referral_status' AND code=CONVERT(NEW.referral_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='referral_event.referral_status is not an active code of reference_code.referral_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_referral_event_code_bu//
CREATE TRIGGER trg_referral_event_code_bu BEFORE UPDATE ON referral_event FOR EACH ROW
BEGIN
  IF NOT (NEW.referral_status <=> OLD.referral_status) AND NEW.referral_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='referral_status' AND code=CONVERT(NEW.referral_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='referral_event.referral_status is not an active code of reference_code.referral_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_external_event_code_bi//
CREATE TRIGGER trg_external_event_code_bi BEFORE INSERT ON external_event FOR EACH ROW
BEGIN
  IF NEW.processing_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='external_event_status' AND code=CONVERT(NEW.processing_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='external_event.processing_status is not an active code of reference_code.external_event_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_external_event_code_bu//
CREATE TRIGGER trg_external_event_code_bu BEFORE UPDATE ON external_event FOR EACH ROW
BEGIN
  IF NOT (NEW.processing_status <=> OLD.processing_status) AND NEW.processing_status IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='external_event_status' AND code=CONVERT(NEW.processing_status USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='external_event.processing_status is not an active code of reference_code.external_event_status';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_company_data_reference_code_bi//
CREATE TRIGGER trg_company_data_reference_code_bi BEFORE INSERT ON company_data_reference FOR EACH ROW
BEGIN
  IF NEW.reference_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='company_reference_type' AND code=CONVERT(NEW.reference_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='company_data_reference.reference_type is not an active code of reference_code.company_reference_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_company_data_reference_code_bu//
CREATE TRIGGER trg_company_data_reference_code_bu BEFORE UPDATE ON company_data_reference FOR EACH ROW
BEGIN
  IF NOT (NEW.reference_type <=> OLD.reference_type) AND NEW.reference_type IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='company_reference_type' AND code=CONVERT(NEW.reference_type USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='company_data_reference.reference_type is not an active code of reference_code.company_reference_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_profile_view_history_code_bi//
CREATE TRIGGER trg_profile_view_history_code_bi BEFORE INSERT ON profile_view_history FOR EACH ROW
BEGIN
  IF NEW.source_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='profile_view_source' AND code=CONVERT(NEW.source_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_view_history.source_code is not an active code of reference_code.profile_view_source';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_profile_view_history_code_bu//
CREATE TRIGGER trg_profile_view_history_code_bu BEFORE UPDATE ON profile_view_history FOR EACH ROW
BEGIN
  IF NOT (NEW.source_code <=> OLD.source_code) AND NEW.source_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='profile_view_source' AND code=CONVERT(NEW.source_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_view_history.source_code is not an active code of reference_code.profile_view_source';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_career_preference_code_bi//
CREATE TRIGGER trg_candidate_career_preference_code_bi BEFORE INSERT ON candidate_career_preference FOR EACH ROW
BEGIN
  IF NEW.work_authorisation_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='work_authorisation' AND code=CONVERT(NEW.work_authorisation_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_career_preference.work_authorisation_code is not an active code of reference_code.work_authorisation';
  END IF;
  IF NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_career_preference.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_career_preference_code_bu//
CREATE TRIGGER trg_candidate_career_preference_code_bu BEFORE UPDATE ON candidate_career_preference FOR EACH ROW
BEGIN
  IF NOT (NEW.work_authorisation_code <=> OLD.work_authorisation_code) AND NEW.work_authorisation_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='work_authorisation' AND code=CONVERT(NEW.work_authorisation_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_career_preference.work_authorisation_code is not an active code of reference_code.work_authorisation';
  END IF;
  IF NOT (NEW.currency_code <=> OLD.currency_code) AND NEW.currency_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='currency' AND code=CONVERT(NEW.currency_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_career_preference.currency_code is not an active code of reference_code.currency';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_detail_code_bi//
CREATE TRIGGER trg_organisation_detail_code_bi BEFORE INSERT ON organisation_detail FOR EACH ROW
BEGIN
  IF NEW.company_size_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='company_size' AND code=CONVERT(NEW.company_size_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_detail.company_size_code is not an active code of reference_code.company_size';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_organisation_detail_code_bu//
CREATE TRIGGER trg_organisation_detail_code_bu BEFORE UPDATE ON organisation_detail FOR EACH ROW
BEGIN
  IF NOT (NEW.company_size_code <=> OLD.company_size_code) AND NEW.company_size_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='company_size' AND code=CONVERT(NEW.company_size_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='organisation_detail.company_size_code is not an active code of reference_code.company_size';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_activity_log_code_bi//
CREATE TRIGGER trg_candidate_activity_log_code_bi BEFORE INSERT ON candidate_activity_log FOR EACH ROW
BEGIN
  IF NEW.activity_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='candidate_activity' AND code=CONVERT(NEW.activity_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_activity_log.activity_code is not an active code of reference_code.candidate_activity';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_activity_log_code_bu//
CREATE TRIGGER trg_candidate_activity_log_code_bu BEFORE UPDATE ON candidate_activity_log FOR EACH ROW
BEGIN
  IF NOT (NEW.activity_code <=> OLD.activity_code) AND NEW.activity_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='candidate_activity' AND code=CONVERT(NEW.activity_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_activity_log.activity_code is not an active code of reference_code.candidate_activity';
  END IF;
END//

DROP TRIGGER IF EXISTS trg_candidate_accomplishment_code_insert//
CREATE TRIGGER trg_candidate_accomplishment_code_insert BEFORE INSERT ON candidate_accomplishment FOR EACH ROW
BEGIN
  IF NEW.accomplishment_type_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='accomplishment_type' AND code=CONVERT(NEW.accomplishment_type_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_accomplishment.accomplishment_type_code is not an active code of reference_code.accomplishment_type';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_accomplishment_code_update//
CREATE TRIGGER trg_candidate_accomplishment_code_update BEFORE UPDATE ON candidate_accomplishment FOR EACH ROW
BEGIN
  IF NOT (NEW.accomplishment_type_code <=> OLD.accomplishment_type_code) AND NEW.accomplishment_type_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM reference_code WHERE domain_code='accomplishment_type' AND code=CONVERT(NEW.accomplishment_type_code USING utf8mb4) COLLATE utf8mb4_bin AND is_active) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_accomplishment.accomplishment_type_code is not an active code of reference_code.accomplishment_type';
  END IF;
END//
-- A skill can only be linked to a position of the same candidate.
DROP TRIGGER IF EXISTS trg_candidate_experience_skill_owner_insert//
CREATE TRIGGER trg_candidate_experience_skill_owner_insert BEFORE INSERT ON candidate_experience_skill FOR EACH ROW
BEGIN
  IF NOT EXISTS (SELECT 1 FROM candidate_experience e JOIN candidate_skill k ON k.candidate_profile_id=e.candidate_profile_id WHERE e.id=NEW.candidate_experience_id AND k.id=NEW.candidate_skill_id) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='The skill and the position belong to different candidates';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_candidate_experience_skill_owner_update//
CREATE TRIGGER trg_candidate_experience_skill_owner_update BEFORE UPDATE ON candidate_experience_skill FOR EACH ROW
BEGIN
  IF NOT EXISTS (SELECT 1 FROM candidate_experience e JOIN candidate_skill k ON k.candidate_profile_id=e.candidate_profile_id WHERE e.id=NEW.candidate_experience_id AND k.id=NEW.candidate_skill_id) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='The skill and the position belong to different candidates';
  END IF;
END//

-- Append-only: logs, ledgers and histories. Nobody can change or delete a row, not even the owner of the database.
DROP TRIGGER IF EXISTS trg_audit_event_append_only_bu//
CREATE TRIGGER trg_audit_event_append_only_bu BEFORE UPDATE ON audit_event FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='audit_event is append-only'//
DROP TRIGGER IF EXISTS trg_audit_event_append_only_bd//
CREATE TRIGGER trg_audit_event_append_only_bd BEFORE DELETE ON audit_event FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='audit_event is append-only'//
DROP TRIGGER IF EXISTS trg_login_attempt_append_only_bu//
CREATE TRIGGER trg_login_attempt_append_only_bu BEFORE UPDATE ON login_attempt FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='login_attempt is append-only'//
DROP TRIGGER IF EXISTS trg_login_attempt_append_only_bd//
CREATE TRIGGER trg_login_attempt_append_only_bd BEFORE DELETE ON login_attempt FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='login_attempt is append-only'//
DROP TRIGGER IF EXISTS trg_wallet_ledger_append_only_bu//
CREATE TRIGGER trg_wallet_ledger_append_only_bu BEFORE UPDATE ON wallet_ledger FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger is append-only'//
DROP TRIGGER IF EXISTS trg_wallet_ledger_append_only_bd//
CREATE TRIGGER trg_wallet_ledger_append_only_bd BEFORE DELETE ON wallet_ledger FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger is append-only'//
DROP TRIGGER IF EXISTS trg_credit_consumption_append_only_bu//
CREATE TRIGGER trg_credit_consumption_append_only_bu BEFORE UPDATE ON credit_consumption FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='credit_consumption is append-only'//
DROP TRIGGER IF EXISTS trg_credit_consumption_append_only_bd//
CREATE TRIGGER trg_credit_consumption_append_only_bd BEFORE DELETE ON credit_consumption FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='credit_consumption is append-only'//
DROP TRIGGER IF EXISTS trg_application_status_history_append_only_bu//
CREATE TRIGGER trg_application_status_history_append_only_bu BEFORE UPDATE ON application_status_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='application_status_history is append-only'//
DROP TRIGGER IF EXISTS trg_application_status_history_append_only_bd//
CREATE TRIGGER trg_application_status_history_append_only_bd BEFORE DELETE ON application_status_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='application_status_history is append-only'//
DROP TRIGGER IF EXISTS trg_profile_view_history_append_only_bu//
CREATE TRIGGER trg_profile_view_history_append_only_bu BEFORE UPDATE ON profile_view_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_view_history is append-only'//
DROP TRIGGER IF EXISTS trg_profile_view_history_append_only_bd//
CREATE TRIGGER trg_profile_view_history_append_only_bd BEFORE DELETE ON profile_view_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_view_history is append-only'//
DROP TRIGGER IF EXISTS trg_profile_download_history_append_only_bu//
CREATE TRIGGER trg_profile_download_history_append_only_bu BEFORE UPDATE ON profile_download_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_download_history is append-only'//
DROP TRIGGER IF EXISTS trg_profile_download_history_append_only_bd//
CREATE TRIGGER trg_profile_download_history_append_only_bd BEFORE DELETE ON profile_download_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_download_history is append-only'//
DROP TRIGGER IF EXISTS trg_candidate_activity_log_append_only_bu//
CREATE TRIGGER trg_candidate_activity_log_append_only_bu BEFORE UPDATE ON candidate_activity_log FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_activity_log is append-only'//
DROP TRIGGER IF EXISTS trg_candidate_activity_log_append_only_bd//
CREATE TRIGGER trg_candidate_activity_log_append_only_bd BEFORE DELETE ON candidate_activity_log FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_activity_log is append-only'//
DROP TRIGGER IF EXISTS trg_employer_shortlist_history_append_only_bu//
CREATE TRIGGER trg_employer_shortlist_history_append_only_bu BEFORE UPDATE ON employer_shortlist_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='employer_shortlist_history is append-only'//
DROP TRIGGER IF EXISTS trg_employer_shortlist_history_append_only_bd//
CREATE TRIGGER trg_employer_shortlist_history_append_only_bd BEFORE DELETE ON employer_shortlist_history FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='employer_shortlist_history is append-only'//
DROP TRIGGER IF EXISTS trg_payment_order_keep_bd//
CREATE TRIGGER trg_payment_order_keep_bd BEFORE DELETE ON payment_order FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_order: financial records are never deleted'//
DROP TRIGGER IF EXISTS trg_invoice_keep_bd//
CREATE TRIGGER trg_invoice_keep_bd BEFORE DELETE ON invoice FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='invoice: financial records are never deleted'//
DROP TRIGGER IF EXISTS trg_payment_refund_keep_bd//
CREATE TRIGGER trg_payment_refund_keep_bd BEFORE DELETE ON payment_refund FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_refund: financial records are never deleted'//

-- Money: an order keeps its amount, and a finished order keeps its status (a refund is a row of its own).
DROP TRIGGER IF EXISTS trg_payment_order_final_bu//
CREATE TRIGGER trg_payment_order_final_bu BEFORE UPDATE ON payment_order FOR EACH ROW
BEGIN
  IF NOT (NEW.amount<=>OLD.amount AND NEW.currency_code<=>OLD.currency_code AND NEW.gateway_reference<=>OLD.gateway_reference AND NEW.user_account_id<=>OLD.user_account_id) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_order: amount, currency, person and reference never change. Add a refund instead';
  END IF;
  IF OLD.payment_status IN ('paid','failed','cancelled') AND NEW.payment_status<>OLD.payment_status AND NOT (OLD.payment_status='paid' AND NEW.payment_status='refunded') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='payment_order: a finished order keeps its status';
  END IF;
END//

-- Wallet: the wallet row is locked, so two purchases at the same moment cannot overdraw it.
DROP TRIGGER IF EXISTS trg_wallet_ledger_balance_bi//
CREATE TRIGGER trg_wallet_ledger_balance_bi BEFORE INSERT ON wallet_ledger FOR EACH ROW
BEGIN
  DECLARE cur CHAR(3); DECLARE bal DECIMAL(18,2);
  SELECT currency_code INTO cur FROM wallet WHERE id=NEW.wallet_id FOR UPDATE;
  IF cur<>NEW.currency_code THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger: the currency differs from the wallet'; END IF;
  IF NEW.entry_type='debit' THEN
    SELECT COALESCE(SUM(IF(entry_type='debit',-amount,amount)),0) INTO bal FROM wallet_ledger WHERE wallet_id=NEW.wallet_id;
    IF bal<NEW.amount THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger: the balance is too low'; END IF;
  END IF;
  IF NEW.entry_type='reversal' AND NOT EXISTS (SELECT 1 FROM wallet_ledger WHERE id=NEW.original_entry_id AND wallet_id=NEW.wallet_id) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='wallet_ledger: a reversal must point to an entry of the same wallet';
  END IF;
END//

-- Subscription periods of one licence never overlap. The licence row is locked first.
DROP TRIGGER IF EXISTS trg_subscription_period_overlap_bi//
CREATE TRIGGER trg_subscription_period_overlap_bi BEFORE INSERT ON subscription_period FOR EACH ROW
BEGIN
  DECLARE x BIGINT UNSIGNED;
  SELECT id INTO x FROM subscription_licence WHERE id=NEW.subscription_licence_id FOR UPDATE;
  IF EXISTS (SELECT 1 FROM subscription_period p WHERE p.subscription_licence_id=NEW.subscription_licence_id AND p.starts_at<NEW.ends_at AND p.ends_at>NEW.starts_at) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='subscription_period: this licence has a period at that time already';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_subscription_period_overlap_bu//
CREATE TRIGGER trg_subscription_period_overlap_bu BEFORE UPDATE ON subscription_period FOR EACH ROW
BEGIN
  DECLARE x BIGINT UNSIGNED;
  IF NOT (NEW.starts_at<=>OLD.starts_at AND NEW.ends_at<=>OLD.ends_at AND NEW.subscription_licence_id<=>OLD.subscription_licence_id) THEN
    SELECT id INTO x FROM subscription_licence WHERE id=NEW.subscription_licence_id FOR UPDATE;
    IF EXISTS (SELECT 1 FROM subscription_period p WHERE p.subscription_licence_id=NEW.subscription_licence_id AND p.id<>NEW.id AND p.starts_at<NEW.ends_at AND p.ends_at>NEW.starts_at) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='subscription_period: this licence has a period at that time already';
    END IF;
  END IF;
END//

-- A gig worker is never booked twice for the same time. The worker's row is locked first.
DROP TRIGGER IF EXISTS trg_gig_assignment_overlap_bi//
CREATE TRIGGER trg_gig_assignment_overlap_bi BEFORE INSERT ON gig_assignment FOR EACH ROW
BEGIN
  DECLARE w,x BIGINT UNSIGNED; DECLARE s,e DATETIME;
  SELECT a.gig_worker_profile_id,g.starts_at,g.ends_at INTO w,s,e FROM gig_application a JOIN gig_request g ON g.id=a.gig_request_id WHERE a.id=NEW.gig_application_id;
  SELECT id INTO x FROM gig_worker_profile WHERE id=w FOR UPDATE;
  IF NEW.assignment_status<>'cancelled' AND EXISTS (SELECT 1 FROM gig_application a JOIN gig_assignment y ON y.gig_application_id=a.id JOIN gig_request g ON g.id=a.gig_request_id
     WHERE a.gig_worker_profile_id=w AND a.id<>NEW.gig_application_id AND y.assignment_status<>'cancelled' AND g.starts_at<e AND g.ends_at>s) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_assignment: the worker is booked at that time already';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_gig_request_window_bu//
CREATE TRIGGER trg_gig_request_window_bu BEFORE UPDATE ON gig_request FOR EACH ROW
BEGIN
  IF NOT (NEW.starts_at<=>OLD.starts_at AND NEW.ends_at<=>OLD.ends_at) AND EXISTS (SELECT 1 FROM gig_application a JOIN gig_assignment s ON s.gig_application_id=a.id WHERE a.gig_request_id=NEW.id) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='gig_request: the time cannot change after a worker was accepted';
  END IF;
END//

-- Device limit, at the moment of login. A session counts while it is not ended, not revoked, and was used in the last 12 hours.
DROP TRIGGER IF EXISTS trg_user_session_limit_bi//
CREATE TRIGGER trg_user_session_limit_bi BEFORE INSERT ON user_session FOR EACH ROW
BEGIN
  DECLARE x BIGINT UNSIGNED; DECLARE top,live INT;
  IF NEW.ended_at IS NULL AND NEW.revoked_at IS NULL THEN
    SELECT id INTO x FROM user_account WHERE id=NEW.user_account_id FOR UPDATE;
    SELECT COALESCE(MAX(l.max_devices_per_user),2) INTO top FROM licence_seat s JOIN subscription_licence l ON l.id=s.subscription_licence_id
      WHERE s.user_account_id=NEW.user_account_id AND s.released_at IS NULL AND l.licence_status='active';
    SELECT COUNT(*) INTO live FROM user_session WHERE user_account_id=NEW.user_account_id AND ended_at IS NULL AND revoked_at IS NULL AND last_activity_at>UTC_TIMESTAMP()-INTERVAL 12 HOUR;
    IF live>=top THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='user_session: device limit reached'; END IF;
  END IF;
END//
DROP TRIGGER IF EXISTS trg_user_session_closed_bu//
CREATE TRIGGER trg_user_session_closed_bu BEFORE UPDATE ON user_session FOR EACH ROW
BEGIN
  IF (OLD.ended_at IS NOT NULL AND NEW.ended_at IS NULL) OR (OLD.revoked_at IS NOT NULL AND NEW.revoked_at IS NULL) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='user_session: a closed session cannot be opened again';
  END IF;
END//

-- Seats: never more people than the licence allows.
DROP TRIGGER IF EXISTS trg_licence_seat_limit_bi//
CREATE TRIGGER trg_licence_seat_limit_bi BEFORE INSERT ON licence_seat FOR EACH ROW
BEGIN
  DECLARE top,n INT;
  IF NEW.released_at IS NULL THEN
    SELECT max_users INTO top FROM subscription_licence WHERE id=NEW.subscription_licence_id FOR UPDATE;
    SELECT COUNT(*) INTO n FROM licence_seat WHERE subscription_licence_id=NEW.subscription_licence_id AND released_at IS NULL;
    IF n>=top THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='licence_seat: all seats of this licence are taken'; END IF;
  END IF;
END//

-- Recruiters: a job belongs to the company of the person who writes it, and never moves to another company.
DROP TRIGGER IF EXISTS trg_job_requirement_company_bi//
CREATE TRIGGER trg_job_requirement_company_bi BEFORE INSERT ON job_requirement FOR EACH ROW
BEGIN
  IF NOT EXISTS (SELECT 1 FROM organisation_user m WHERE m.organisation_id=NEW.organisation_id AND m.user_account_id=NEW.created_by_user_id AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP())) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement: the person does not belong to this company';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_job_requirement_company_bu//
CREATE TRIGGER trg_job_requirement_company_bu BEFORE UPDATE ON job_requirement FOR EACH ROW
BEGIN
  IF NEW.organisation_id<>OLD.organisation_id THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='job_requirement: a job cannot move to another company'; END IF;
END//

-- Consultants: only jobs that are open to consultants, and only after the company accepted.
DROP TRIGGER IF EXISTS trg_sourcing_request_open_bi//
CREATE TRIGGER trg_sourcing_request_open_bi BEFORE INSERT ON sourcing_request FOR EACH ROW
BEGIN
  IF NOT EXISTS (SELECT 1 FROM job_requirement WHERE id=NEW.job_requirement_id AND consultant_open AND deleted_at IS NULL) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='sourcing_request: this job is not open to consultants';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_sourcing_shortlist_open_bi//
CREATE TRIGGER trg_sourcing_shortlist_open_bi BEFORE INSERT ON sourcing_shortlist FOR EACH ROW
BEGIN
  IF NOT EXISTS (SELECT 1 FROM sourcing_request r JOIN job_requirement j ON j.id=r.job_requirement_id WHERE r.id=NEW.sourcing_request_id AND r.request_status='accepted' AND j.consultant_open) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='sourcing_shortlist: the request is not accepted, or the job is no longer open to consultants';
  END IF;
END//

-- Blocking: a blocked person or company cannot view, download, contact or shortlist the candidate.
DROP TRIGGER IF EXISTS trg_profile_view_history_blocked_bi//
CREATE TRIGGER trg_profile_view_history_blocked_bi BEFORE INSERT ON profile_view_history FOR EACH ROW
BEGIN
  DECLARE u BIGINT UNSIGNED DEFAULT NEW.viewer_user_id;
  IF EXISTS (SELECT 1 FROM candidate_profile c JOIN block_list b ON b.blocker_user_id=c.user_account_id WHERE c.id=NEW.candidate_profile_id AND (b.blocked_user_id=u
     OR b.blocked_organisation_id IN (SELECT m.organisation_id FROM organisation_user m WHERE m.user_account_id=u AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP())))) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_view_history: this candidate blocked the person or the company';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_profile_download_history_blocked_bi//
CREATE TRIGGER trg_profile_download_history_blocked_bi BEFORE INSERT ON profile_download_history FOR EACH ROW
BEGIN
  DECLARE u BIGINT UNSIGNED DEFAULT NEW.actor_user_id;
  IF EXISTS (SELECT 1 FROM candidate_profile c JOIN block_list b ON b.blocker_user_id=c.user_account_id WHERE c.id=NEW.candidate_profile_id AND (b.blocked_user_id=u
     OR b.blocked_organisation_id IN (SELECT m.organisation_id FROM organisation_user m WHERE m.user_account_id=u AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP())))) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='profile_download_history: this candidate blocked the person or the company';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_sourcing_shortlist_blocked_bi//
CREATE TRIGGER trg_sourcing_shortlist_blocked_bi BEFORE INSERT ON sourcing_shortlist FOR EACH ROW
BEGIN
  DECLARE u BIGINT UNSIGNED DEFAULT NEW.added_by_user_id;
  IF EXISTS (SELECT 1 FROM candidate_profile c JOIN block_list b ON b.blocker_user_id=c.user_account_id WHERE c.id=NEW.candidate_profile_id AND (b.blocked_user_id=u
     OR b.blocked_organisation_id IN (SELECT m.organisation_id FROM organisation_user m WHERE m.user_account_id=u AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP())))) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='sourcing_shortlist: this candidate blocked the person or the company';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_employer_shortlist_blocked_bi//
CREATE TRIGGER trg_employer_shortlist_blocked_bi BEFORE INSERT ON employer_shortlist FOR EACH ROW
BEGIN
  DECLARE u BIGINT UNSIGNED DEFAULT NEW.added_by_user_id;
  IF EXISTS (SELECT 1 FROM candidate_profile c JOIN block_list b ON b.blocker_user_id=c.user_account_id WHERE c.id=NEW.candidate_profile_id AND (b.blocked_user_id=u
     OR b.blocked_organisation_id IN (SELECT m.organisation_id FROM organisation_user m WHERE m.user_account_id=u AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP())))) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='employer_shortlist: this candidate blocked the person or the company';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_outreach_recipient_blocked_bi//
CREATE TRIGGER trg_outreach_recipient_blocked_bi BEFORE INSERT ON outreach_recipient FOR EACH ROW
BEGIN
  DECLARE u BIGINT UNSIGNED DEFAULT (SELECT created_by_user_id FROM outreach_batch WHERE id=NEW.outreach_batch_id);
  IF EXISTS (SELECT 1 FROM candidate_profile c JOIN block_list b ON b.blocker_user_id=c.user_account_id WHERE c.id=NEW.candidate_profile_id AND (b.blocked_user_id=u
     OR b.blocked_organisation_id IN (SELECT m.organisation_id FROM organisation_user m WHERE m.user_account_id=u AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP())))) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='outreach_recipient: this candidate blocked the person or the company';
  END IF;
END//

-- Recruiters cannot register candidates.
DROP TRIGGER IF EXISTS trg_candidate_profile_register_bi//
CREATE TRIGGER trg_candidate_profile_register_bi BEFORE INSERT ON candidate_profile FOR EACH ROW
BEGIN
  IF NEW.created_by IS NOT NULL AND NEW.created_by<>NEW.user_account_id AND NOT EXISTS (SELECT 1 FROM user_role u JOIN role_permission p ON p.access_role_id=u.access_role_id JOIN permission x ON x.id=p.permission_id
     WHERE u.user_account_id=NEW.created_by AND x.permission_code='candidate.register_on_behalf') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='candidate_profile: only the candidate can register';
  END IF;
END//
DROP TRIGGER IF EXISTS trg_role_permission_recruiter_bi//
CREATE TRIGGER trg_role_permission_recruiter_bi BEFORE INSERT ON role_permission FOR EACH ROW
BEGIN
  IF EXISTS (SELECT 1 FROM access_role r JOIN permission p ON p.id=NEW.permission_id WHERE r.id=NEW.access_role_id AND p.permission_code='candidate.register_on_behalf' AND r.role_code NOT IN ('admin','super_admin')) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='role_permission: this role may not register candidates';
  END IF;
END//

-- ------------------------------------------------------------ histories that write themselves
DROP TRIGGER IF EXISTS trg_user_session_activity_ai//
CREATE TRIGGER trg_user_session_activity_ai AFTER INSERT ON user_session FOR EACH ROW
  INSERT INTO candidate_activity_log(candidate_profile_id,activity_code,actor_user_id,occurred_at) SELECT id,'login',NEW.user_account_id,NEW.started_at FROM candidate_profile WHERE user_account_id=NEW.user_account_id//
DROP TRIGGER IF EXISTS trg_candidate_profile_activity_au//
CREATE TRIGGER trg_candidate_profile_activity_au AFTER UPDATE ON candidate_profile FOR EACH ROW
BEGIN
  IF NOT (NEW.headline<=>OLD.headline AND NEW.summary<=>OLD.summary AND NEW.current_city_id<=>OLD.current_city_id AND NEW.total_experience_months<=>OLD.total_experience_months AND NEW.profile_visibility<=>OLD.profile_visibility
     AND NEW.first_name<=>OLD.first_name AND NEW.last_name<=>OLD.last_name AND NEW.date_of_birth<=>OLD.date_of_birth) THEN
    INSERT INTO candidate_activity_log(candidate_profile_id,activity_code,actor_user_id,occurred_at) VALUES(NEW.id,'profile_update',NEW.updated_by,UTC_TIMESTAMP());
  END IF;
END//
DROP TRIGGER IF EXISTS trg_resume_version_activity_ai//
CREATE TRIGGER trg_resume_version_activity_ai AFTER INSERT ON resume_version FOR EACH ROW
  INSERT INTO candidate_activity_log(candidate_profile_id,activity_code,actor_user_id,occurred_at) VALUES(NEW.candidate_profile_id,'resume_create',NEW.created_by,UTC_TIMESTAMP())//
DROP TRIGGER IF EXISTS trg_profile_download_history_activity_ai//
CREATE TRIGGER trg_profile_download_history_activity_ai AFTER INSERT ON profile_download_history FOR EACH ROW
  INSERT INTO candidate_activity_log(candidate_profile_id,activity_code,actor_user_id,occurred_at) VALUES(NEW.candidate_profile_id,'profile_download',NEW.actor_user_id,NEW.downloaded_at)//
DROP TRIGGER IF EXISTS trg_employer_shortlist_history_ai//
CREATE TRIGGER trg_employer_shortlist_history_ai AFTER INSERT ON employer_shortlist FOR EACH ROW
  INSERT INTO employer_shortlist_history(employer_shortlist_id,new_status,changed_by_user_id,changed_at) VALUES(NEW.id,NEW.shortlist_status,NEW.added_by_user_id,UTC_TIMESTAMP())//
DROP TRIGGER IF EXISTS trg_employer_shortlist_history_au//
CREATE TRIGGER trg_employer_shortlist_history_au AFTER UPDATE ON employer_shortlist FOR EACH ROW
BEGIN
  IF NEW.shortlist_status<>OLD.shortlist_status THEN
    INSERT INTO employer_shortlist_history(employer_shortlist_id,old_status,new_status,changed_by_user_id,changed_at) VALUES(NEW.id,OLD.shortlist_status,NEW.shortlist_status,NEW.updated_by,UTC_TIMESTAMP());
  END IF;
END//
-- The website keeps the answers with the 'apply' activity. This copies them into their own table.
DROP TRIGGER IF EXISTS trg_candidate_job_activity_answer_ai//
CREATE TRIGGER trg_candidate_job_activity_answer_ai AFTER INSERT ON candidate_job_activity FOR EACH ROW
BEGIN
  IF NEW.activity_type='apply_job' AND JSON_LENGTH(NEW.metadata,'$.answers')>0 THEN
    INSERT INTO application_answer(job_application_id,questionnaire_question_id,answer_text)
    SELECT a.id,q.id,t.answer FROM JSON_TABLE(NEW.metadata,'$.answers[*]' COLUMNS(question_id BIGINT UNSIGNED PATH '$.question_id',answer VARCHAR(1000) PATH '$.answer')) t
    JOIN questionnaire_question q ON q.id=t.question_id JOIN job_application a ON a.id=JSON_EXTRACT(NEW.metadata,'$.application_id') WHERE t.answer IS NOT NULL
    ON DUPLICATE KEY UPDATE answer_text=VALUES(answer_text);
  END IF;
END//

-- ------------------------------------------------------------ audit of changes made outside the website
-- The website writes its own, more detailed audit rows and sets @talentra_app=1. Every other change is recorded here.
DROP TRIGGER IF EXISTS trg_user_role_audit_ai//
CREATE TRIGGER trg_user_role_audit_ai AFTER INSERT ON user_role FOR EACH ROW
BEGIN IF @talentra_app IS NULL THEN INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,event_time,details) VALUES(NEW.created_by,'user_role.grant','user_account',NEW.user_account_id,UTC_TIMESTAMP(),JSON_OBJECT('access_role_id',NEW.access_role_id,'database_user',SESSION_USER())); END IF; END//
DROP TRIGGER IF EXISTS trg_user_role_audit_ad//
CREATE TRIGGER trg_user_role_audit_ad AFTER DELETE ON user_role FOR EACH ROW
  INSERT INTO audit_event(action_code,entity_name,entity_id,event_time,details) VALUES('user_role.remove','user_account',OLD.user_account_id,UTC_TIMESTAMP(),JSON_OBJECT('access_role_id',OLD.access_role_id,'database_user',SESSION_USER()))//
DROP TRIGGER IF EXISTS trg_credential_audit_au//
CREATE TRIGGER trg_credential_audit_au AFTER UPDATE ON credential FOR EACH ROW
BEGIN IF @talentra_app IS NULL AND NEW.password_hash<>OLD.password_hash THEN INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,event_time,details) VALUES(NEW.updated_by,'credential.change','user_account',NEW.user_account_id,UTC_TIMESTAMP(),JSON_OBJECT('database_user',SESSION_USER())); END IF; END//
DROP TRIGGER IF EXISTS trg_user_account_audit_au//
CREATE TRIGGER trg_user_account_audit_au AFTER UPDATE ON user_account FOR EACH ROW
BEGIN IF @talentra_app IS NULL AND (NEW.account_status<>OLD.account_status OR NOT (NEW.deleted_at<=>OLD.deleted_at)) THEN INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,event_time,details)
  VALUES(NEW.updated_by,'user_account.status','user_account',NEW.id,UTC_TIMESTAMP(),JSON_OBJECT('old',OLD.account_status,'new',NEW.account_status,'database_user',SESSION_USER())); END IF; END//
DROP TRIGGER IF EXISTS trg_organisation_audit_au//
CREATE TRIGGER trg_organisation_audit_au AFTER UPDATE ON organisation FOR EACH ROW
BEGIN IF @talentra_app IS NULL AND (NEW.verification_status<>OLD.verification_status OR NEW.account_status<>OLD.account_status) THEN INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,event_time,details)
  VALUES(NEW.updated_by,'organisation.status','organisation',NEW.id,UTC_TIMESTAMP(),JSON_OBJECT('verification',NEW.verification_status,'account',NEW.account_status,'database_user',SESSION_USER())); END IF; END//
DROP TRIGGER IF EXISTS trg_registered_device_audit_au//
CREATE TRIGGER trg_registered_device_audit_au AFTER UPDATE ON registered_device FOR EACH ROW
BEGIN IF @talentra_app IS NULL AND OLD.revoked_at IS NULL AND NEW.revoked_at IS NOT NULL THEN INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,event_time,details)
  VALUES(NEW.updated_by,'device.revoke','registered_device',NEW.id,UTC_TIMESTAMP(),JSON_OBJECT('database_user',SESSION_USER())); END IF; END//
DROP TRIGGER IF EXISTS trg_user_session_audit_au//
CREATE TRIGGER trg_user_session_audit_au AFTER UPDATE ON user_session FOR EACH ROW
BEGIN IF @talentra_app IS NULL AND OLD.revoked_at IS NULL AND NEW.revoked_at IS NOT NULL THEN INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,event_time,details)
  VALUES(NEW.updated_by,'session.revoke','user_session',NEW.id,UTC_TIMESTAMP(),JSON_OBJECT('database_user',SESSION_USER())); END IF; END//

-- ============================================================ 5. PROCEDURES
-- Login: opens a session, or refuses it and writes the refusal to login_attempt and audit_event. Call it outside a transaction.
DROP PROCEDURE IF EXISTS sp_open_session//
CREATE PROCEDURE sp_open_session(IN p_user_id BIGINT UNSIGNED, IN p_device_id BIGINT UNSIGNED, IN p_token_hash VARCHAR(255), OUT p_result VARCHAR(30))
BEGIN
  DECLARE EXIT HANDLER FOR SQLSTATE '45000'
  BEGIN
    ROLLBACK;
    START TRANSACTION;
    INSERT INTO login_attempt(user_account_id,attempted_at,success,failure_reason) VALUES(p_user_id,UTC_TIMESTAMP(),FALSE,'device_limit_reached');
    INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,outcome,event_time) VALUES(p_user_id,'session.device_limit_exceeded','user_account',p_user_id,'rejected',UTC_TIMESTAMP());
    COMMIT;
    SET p_result='device_limit_reached';
  END;
  START TRANSACTION;
  INSERT INTO user_session(user_account_id,registered_device_id,started_at,last_activity_at,session_token_hash) VALUES(p_user_id,p_device_id,UTC_TIMESTAMP(),UTC_TIMESTAMP(),p_token_hash);
  INSERT INTO login_attempt(user_account_id,attempted_at,success) VALUES(p_user_id,UTC_TIMESTAMP(),TRUE);
  COMMIT;
  SET p_result='opened';
END//

-- Jobs that this person may work on: only the own company.
DROP PROCEDURE IF EXISTS sp_company_job//
CREATE PROCEDURE sp_company_job(IN p_user_id BIGINT UNSIGNED)
  SELECT j.id,j.job_title,j.job_status,j.publish_state,j.closing_date FROM job_requirement j WHERE j.deleted_at IS NULL AND j.organisation_id IN
    (SELECT m.organisation_id FROM organisation_user m WHERE m.user_account_id=p_user_id AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP())) ORDER BY j.id DESC LIMIT 500//

-- Candidates with a skill that this person may see: public or limited profiles, not deleted, and not blocking the person or the company.
DROP PROCEDURE IF EXISTS sp_visible_candidate//
CREATE PROCEDURE sp_visible_candidate(IN p_viewer_id BIGINT UNSIGNED, IN p_skill_id BIGINT UNSIGNED, IN p_limit INT)
  SELECT c.id,c.headline,c.total_experience_months FROM candidate_skill s JOIN candidate_profile c ON c.id=s.candidate_profile_id
  WHERE s.skill_id=p_skill_id AND c.deleted_at IS NULL AND c.profile_visibility<>'private'
    AND EXISTS (SELECT 1 FROM user_role u JOIN role_permission p ON p.access_role_id=u.access_role_id JOIN permission x ON x.id=p.permission_id WHERE u.user_account_id=p_viewer_id AND x.permission_code='candidate.search')
    AND NOT EXISTS (SELECT 1 FROM block_list b WHERE b.blocker_user_id=c.user_account_id AND (b.blocked_user_id=p_viewer_id
      OR b.blocked_organisation_id IN (SELECT m.organisation_id FROM organisation_user m WHERE m.user_account_id=p_viewer_id AND (m.valid_to IS NULL OR m.valid_to>UTC_TIMESTAMP()))))
  LIMIT p_limit//

-- Deletion on request: removes everything that identifies the person. Histories and money records stay, without a name.
DROP PROCEDURE IF EXISTS sp_anonymise_user//
CREATE PROCEDURE sp_anonymise_user(IN p_user_id BIGINT UNSIGNED, IN p_actor_id BIGINT UNSIGNED)
BEGIN
  DECLARE c BIGINT UNSIGNED;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
  START TRANSACTION;
  SELECT id INTO c FROM candidate_profile WHERE user_account_id=p_user_id;
  UPDATE user_account SET email=CONCAT('deleted.',id,'@deleted.invalid'),phone_e164=NULL,phone_country_code=NULL,display_name='Deleted user',account_status='deleted',deleted_at=COALESCE(deleted_at,UTC_TIMESTAMP()),updated_by=p_actor_id WHERE id=p_user_id;
  UPDATE credential SET is_active=FALSE,password_hash='removed',updated_by=p_actor_id WHERE user_account_id=p_user_id;
  UPDATE user_session SET revoked_at=UTC_TIMESTAMP(),updated_by=p_actor_id WHERE user_account_id=p_user_id AND ended_at IS NULL AND revoked_at IS NULL;
  UPDATE gig_worker_profile SET is_active=FALSE,profile_summary=NULL,updated_by=p_actor_id WHERE user_account_id=p_user_id;
  IF c IS NOT NULL THEN
    UPDATE candidate_profile SET first_name='Deleted',last_name=NULL,date_of_birth=NULL,headline=NULL,summary=NULL,current_city_id=NULL,profile_visibility='private',resume_visibility=FALSE,deleted_at=COALESCE(deleted_at,UTC_TIMESTAMP()),updated_by=p_actor_id WHERE id=c;
    UPDATE resume_version SET resume_title='Deleted',resume_body='Deleted',updated_by=p_actor_id WHERE candidate_profile_id=c;
    DELETE FROM candidate_contact WHERE candidate_profile_id=c; DELETE FROM candidate_education WHERE candidate_profile_id=c;
    DELETE x FROM candidate_experience_skill x JOIN candidate_experience e ON e.id=x.candidate_experience_id WHERE e.candidate_profile_id=c; DELETE FROM candidate_experience WHERE candidate_profile_id=c;
    DELETE FROM candidate_project WHERE candidate_profile_id=c; DELETE FROM candidate_certification WHERE candidate_profile_id=c; DELETE FROM candidate_accomplishment WHERE candidate_profile_id=c;
    DELETE FROM candidate_career_preference WHERE candidate_profile_id=c; DELETE FROM candidate_preferred_city WHERE candidate_profile_id=c;
  END IF;
  INSERT INTO audit_event(actor_user_id,action_code,entity_name,entity_id,event_time) VALUES(p_actor_id,'user_account.anonymise','user_account',p_user_id,UTC_TIMESTAMP());
  COMMIT;
END//

-- Retention: at most p_limit people in one run, so it never locks the database for long.
DROP PROCEDURE IF EXISTS sp_apply_retention//
CREATE PROCEDURE sp_apply_retention(IN p_limit INT)
BEGIN
  DECLARE done INT DEFAULT 0; DECLARE u BIGINT UNSIGNED;
  DECLARE cur CURSOR FOR SELECT id FROM user_account WHERE display_name<>'Deleted user' AND (deleted_at<UTC_TIMESTAMP()-INTERVAL 30 DAY
     OR (COALESCE(last_login_at,created_at)<UTC_TIMESTAMP()-INTERVAL 36 MONTH AND id IN (SELECT user_account_id FROM candidate_profile))) ORDER BY id LIMIT p_limit;
  DECLARE CONTINUE HANDLER FOR NOT FOUND SET done=1;
  OPEN cur;
  l: LOOP FETCH cur INTO u; IF done THEN LEAVE l; END IF; CALL sp_anonymise_user(u,NULL); SET done=0; END LOOP;
  CLOSE cur;
  DELETE FROM notification_delivery WHERE queued_at<UTC_TIMESTAMP()-INTERVAL 12 MONTH LIMIT 10000;
  DELETE FROM user_session WHERE COALESCE(ended_at,revoked_at)<UTC_TIMESTAMP()-INTERVAL 12 MONTH LIMIT 10000;
END//

-- Star schema: adds new rows, follows changed statuses, versions changed jobs (SCD type 2), then fills the aggregates again.
DROP PROCEDURE IF EXISTS sp_refresh_analytics//
CREATE PROCEDURE sp_refresh_analytics()
BEGIN
  DECLARE t DATETIME DEFAULT UTC_TIMESTAMP();
  INSERT INTO dim_organisation(organisation_id,organisation_name,industry_name,effective_from,is_current)
    SELECT o.id,o.organisation_name,i.industry_name,o.created_at,TRUE FROM organisation o LEFT JOIN industry i ON i.id=o.industry_id WHERE NOT EXISTS (SELECT 1 FROM dim_organisation d WHERE d.organisation_id=o.id);
  INSERT INTO dim_candidate(candidate_profile_id,experience_band,city_name,effective_from,is_current)
    SELECT c.id,CASE WHEN c.total_experience_months=0 THEN 'fresher' WHEN c.total_experience_months<36 THEN '1-3 yrs' WHEN c.total_experience_months<72 THEN '3-6 yrs' ELSE '6+ yrs' END,x.name,c.created_at,TRUE
    FROM candidate_profile c LEFT JOIN city x ON x.id=c.current_city_id WHERE NOT EXISTS (SELECT 1 FROM dim_candidate d WHERE d.candidate_profile_id=c.id);
  DROP TEMPORARY TABLE IF EXISTS tmp_job;
  CREATE TEMPORARY TABLE tmp_job AS SELECT j.id,j.job_title,r.role_name,i.industry_name,e.display_name employment_name,j.created_at,d.job_key FROM job_requirement j LEFT JOIN job_role r ON r.id=j.job_role_id
    LEFT JOIN industry i ON i.id=j.industry_id LEFT JOIN employment_type e ON e.id=j.employment_type_id LEFT JOIN dim_job d ON d.job_requirement_id=j.id AND d.is_current WHERE d.job_key IS NULL OR d.job_title<>j.job_title;
  UPDATE dim_job d JOIN tmp_job x ON x.job_key=d.job_key SET d.is_current=FALSE,d.effective_to=t;
  INSERT INTO dim_job(job_requirement_id,job_title,job_role_name,industry_name,employment_type_name,effective_from,is_current) SELECT id,job_title,role_name,industry_name,employment_name,IF(job_key IS NULL,created_at,t),TRUE FROM tmp_job;
  DROP TEMPORARY TABLE tmp_job;
  INSERT INTO fact_application(application_id,applied_date_key,job_key,organisation_key,candidate_key,application_count,status_code)
    SELECT a.id,DATE_FORMAT(a.applied_at,'%Y%m%d'),j.job_key,o.organisation_key,c.candidate_key,1,a.application_status FROM job_application a JOIN job_requirement q ON q.id=a.job_requirement_id
    JOIN dim_job j ON j.job_requirement_id=q.id AND j.is_current JOIN dim_organisation o ON o.organisation_id=q.organisation_id AND o.is_current JOIN dim_candidate c ON c.candidate_profile_id=a.candidate_profile_id AND c.is_current
    WHERE a.id>(SELECT COALESCE(MAX(f.application_id),0) FROM fact_application f);
  UPDATE fact_application f JOIN job_application a ON a.id=f.application_id SET f.status_code=a.application_status WHERE f.status_code<>a.application_status;

  DELETE FROM agg_application_month; DELETE FROM agg_organisation_month; DELETE FROM agg_gig_month; DELETE FROM agg_job_trend_month;
  INSERT INTO agg_application_month(month_key,status_code,application_count,refreshed_at) SELECT applied_date_key DIV 100 m,status_code,SUM(application_count),t FROM fact_application GROUP BY m,status_code;
  INSERT INTO agg_organisation_month(organisation_key,month_key,application_count,shortlisted_count,joined_count,refreshed_at)
    SELECT organisation_key,applied_date_key DIV 100 m,SUM(application_count),SUM(status_code IN ('shortlisted','interview','offered','joined')),SUM(status_code='joined'),t FROM fact_application GROUP BY organisation_key,m;
  INSERT INTO agg_gig_month(month_key,currency_code,gig_count,estimated_amount,actual_amount,refreshed_at)
    SELECT completed_date_key DIV 100 m,COALESCE(currency_code,'INR') c,SUM(gig_count),COALESCE(SUM(estimated_amount),0),COALESCE(SUM(actual_amount),0),t FROM fact_gig WHERE completed_date_key IS NOT NULL GROUP BY m,c;
  INSERT INTO agg_job_trend_month(month_key,job_role_name,application_count,trend_rank,refreshed_at)
    SELECT m,r,n,k,t FROM (SELECT m,r,n,ROW_NUMBER() OVER(PARTITION BY m ORDER BY n DESC,r) k FROM (SELECT f.applied_date_key DIV 100 m,d.job_role_name r,SUM(f.application_count) n FROM fact_application f JOIN dim_job d ON d.job_key=f.job_key WHERE d.job_role_name IS NOT NULL GROUP BY m,r) y) z WHERE k<=10;
  DELETE FROM agg_kpi_day WHERE snapshot_date=DATE(t);
  INSERT INTO agg_kpi_day(snapshot_date,kpi_code,kpi_value,unit_code,refreshed_at)
    SELECT DATE(t),'applications',SUM(application_count),'count',t FROM agg_application_month
    UNION ALL SELECT DATE(t),'joined_share',100*SUM(IF(status_code='joined',application_count,0))/NULLIF(SUM(application_count),0),'percent',t FROM agg_application_month
    UNION ALL SELECT DATE(t),'withdrawn_share',100*SUM(IF(status_code='withdrawn',application_count,0))/NULLIF(SUM(application_count),0),'percent',t FROM agg_application_month
    UNION ALL SELECT DATE(t),'offers_accepted',100*SUM(offer_status='accepted')/NULLIF(SUM(offer_status IN ('accepted','declined','expired')),0),'percent',t FROM job_offer
    UNION ALL SELECT DATE(t),'jobs_filled',100*SUM(job_status='filled')/NULLIF(COUNT(*),0),'percent',t FROM job_requirement WHERE job_status<>'draft' AND deleted_at IS NULL
    UNION ALL SELECT DATE(t),'gigs_completed',SUM(gig_count),'count',t FROM agg_gig_month
    UNION ALL SELECT DATE(t),'gig_amount_inr',SUM(IF(currency_code='INR',actual_amount,0)),'INR',t FROM agg_gig_month
    UNION ALL SELECT DATE(t),'money_received_inr',SUM(amount),'INR',t FROM payment_order WHERE payment_status='paid' AND currency_code='INR';
END//

-- Fills the star schema and the KPI values of the day, once a day. A laptop is not always on, so the event looks every hour and works only if today is missing.
DROP EVENT IF EXISTS ev_refresh_analytics//
CREATE EVENT ev_refresh_analytics ON SCHEDULE EVERY 1 HOUR STARTS CURRENT_TIMESTAMP+INTERVAL 1 HOUR ON COMPLETION PRESERVE ENABLE DO
BEGIN
  IF NOT EXISTS (SELECT 1 FROM agg_kpi_day WHERE snapshot_date=UTC_DATE()) THEN CALL sp_refresh_analytics(); END IF;
END//
-- Retention is switched OFF, because it removes personal data. Switch it on with: ALTER EVENT ev_apply_retention ENABLE;
DROP EVENT IF EXISTS ev_apply_retention//
CREATE EVENT ev_apply_retention ON SCHEDULE EVERY 1 DAY STARTS CURRENT_DATE+INTERVAL 1 DAY+INTERVAL 21 HOUR ON COMPLETION PRESERVE DISABLE DO CALL sp_apply_retention(1000)//
DELIMITER ;

-- ============================================================ 6. VIEWS: deleted rows are left out, personal data is masked
CREATE OR REPLACE VIEW v_active_user AS SELECT id,display_name,account_status,preferred_language_id,last_login_at FROM user_account WHERE deleted_at IS NULL;
CREATE OR REPLACE VIEW v_active_candidate AS SELECT id,user_account_id,headline,current_city_id,total_experience_months,profile_visibility,completion_score FROM candidate_profile WHERE deleted_at IS NULL;
CREATE OR REPLACE VIEW v_public_candidate AS SELECT c.id,CONCAT(LEFT(c.first_name,1),'.') AS initial,c.headline,x.name AS city_name,c.total_experience_months FROM candidate_profile c LEFT JOIN city x ON x.id=c.current_city_id WHERE c.deleted_at IS NULL AND c.profile_visibility='public';
CREATE OR REPLACE VIEW v_masked_user AS SELECT id,CONCAT(LEFT(email,2),'***@',SUBSTRING_INDEX(email,'@',-1)) AS email_masked,IF(phone_e164 IS NULL,NULL,CONCAT(LEFT(phone_e164,3),'******',RIGHT(phone_e164,2))) AS phone_masked,account_status FROM user_account WHERE deleted_at IS NULL;
CREATE OR REPLACE VIEW v_consultant_job AS SELECT id,job_title,organisation_id,job_role_id,city_id,positions_count,closing_date FROM job_requirement WHERE consultant_open AND job_status='open' AND publish_state='published' AND deleted_at IS NULL;
CREATE OR REPLACE VIEW v_open_gig AS SELECT id,title,starts_at,ends_at,pricing_type,price_amount,currency_code FROM gig_request WHERE gig_status='open';
CREATE OR REPLACE VIEW v_wallet_balance AS SELECT w.id AS wallet_id,w.user_account_id,w.currency_code,COALESCE(SUM(IF(l.entry_type='debit',-l.amount,l.amount)),0) AS balance_amount FROM wallet w LEFT JOIN wallet_ledger l ON l.wallet_id=w.id GROUP BY w.id,w.user_account_id,w.currency_code;
CREATE OR REPLACE VIEW v_reference_code AS SELECT r.domain_code,r.code,l.language_code,COALESCE(t.display_name,e.display_name,r.code) AS display_name,r.sort_order FROM reference_code r CROSS JOIN language l
  LEFT JOIN reference_code_translation t ON t.reference_code_id=r.id AND t.language_id=l.id LEFT JOIN reference_code_translation e ON e.reference_code_id=r.id AND e.language_id=(SELECT id FROM language WHERE language_code='en') WHERE r.is_active;

-- ============================================================ 7. EXISTING ROWS INTO THE NEW TABLES
INSERT INTO candidate_activity_log(candidate_profile_id,activity_code,actor_user_id,occurred_at)
  SELECT c.id,'login',s.user_account_id,s.started_at FROM user_session s JOIN candidate_profile c ON c.user_account_id=s.user_account_id WHERE NOT EXISTS (SELECT 1 FROM candidate_activity_log x WHERE x.activity_code='login' LIMIT 1);
INSERT INTO candidate_activity_log(candidate_profile_id,activity_code,actor_user_id,occurred_at)
  SELECT candidate_profile_id,'profile_download',actor_user_id,downloaded_at FROM profile_download_history WHERE NOT EXISTS (SELECT 1 FROM candidate_activity_log x WHERE x.activity_code='profile_download' LIMIT 1);
INSERT INTO employer_shortlist_history(employer_shortlist_id,new_status,changed_by_user_id,changed_at)
  SELECT s.id,s.shortlist_status,s.added_by_user_id,s.created_at FROM employer_shortlist s WHERE NOT EXISTS (SELECT 1 FROM employer_shortlist_history h WHERE h.employer_shortlist_id=s.id);
INSERT IGNORE INTO application_answer(job_application_id,questionnaire_question_id,answer_text)
  SELECT a.id,q.id,t.answer FROM candidate_job_activity x JOIN JSON_TABLE(x.metadata,'$.answers[*]' COLUMNS(question_id BIGINT UNSIGNED PATH '$.question_id',answer VARCHAR(1000) PATH '$.answer')) t
  JOIN questionnaire_question q ON q.id=t.question_id JOIN job_application a ON a.id=JSON_EXTRACT(x.metadata,'$.application_id') WHERE x.activity_type='apply_job' AND t.answer IS NOT NULL;

-- Synthetic rows, the same every time. One in five candidates did not state a notice period and one in three no salary: those stay NULL, never 0.
INSERT INTO candidate_career_preference(candidate_profile_id,notice_period_days,current_salary,expected_salary,currency_code,is_willing_to_relocate,work_authorisation_code)
  SELECT c.id,IF(MOD(c.id,5)=0,NULL,ELT(1+MOD(c.id*7,4),0,30,60,90)),IF(MOD(c.id,3)=0 OR c.total_experience_months=0,NULL,240000+c.total_experience_months*7500+MOD(c.id*37,20)*6000),
    IF(MOD(c.id,3)=0,NULL,300000+c.total_experience_months*9000+MOD(c.id*41,20)*7000),IF(MOD(c.id,3)=0,NULL,'INR'),MOD(c.id,3)=1,IF(MOD(c.id,4)=0,'not_stated','citizen')
  FROM candidate_profile c WHERE c.deleted_at IS NULL AND NOT EXISTS (SELECT 1 FROM candidate_career_preference p WHERE p.candidate_profile_id=c.id);
INSERT IGNORE INTO candidate_preferred_city(candidate_profile_id,city_id,sort_order) SELECT id,current_city_id,1 FROM candidate_profile WHERE current_city_id IS NOT NULL AND deleted_at IS NULL;
INSERT INTO candidate_certification(candidate_profile_id,certification_name,issuer_name,issued_on)
  SELECT c.id,ELT(1+MOD(c.id,4),'Cloud Practitioner (sample)','Data Analysis (sample)','Project Management (sample)','Electrical Safety (sample)'),'Sample Institute','2025-01-01'+INTERVAL MOD(c.id*13,600) DAY FROM candidate_profile c
  WHERE MOD(c.id,8)=0 AND c.deleted_at IS NULL AND NOT EXISTS (SELECT 1 FROM candidate_certification x WHERE x.candidate_profile_id=c.id);
-- Only when the tables are still empty, so that running this again never adds sample rows to real people.
SET @accomplishment_empty=(SELECT COUNT(*)=0 FROM (SELECT 1 FROM candidate_accomplishment LIMIT 1) x);
INSERT INTO candidate_accomplishment(candidate_profile_id,accomplishment_type_code,title,issuer_name,achieved_on)
  SELECT c.id,ELT(1+MOD(c.id,5),'publication','patent','award','volunteering','test_score'),ELT(1+MOD(c.id,5),'Paper on local hiring (sample)','Tool holder design (sample)','Employee of the year (sample)','Weekend teaching (sample)','English test, band 7 (sample)'),
    IF(MOD(c.id,4)=0,NULL,'Sample Institute'),'2024-01-01'+INTERVAL MOD(c.id*11,900) DAY FROM candidate_profile c
  WHERE MOD(c.id,3)=0 AND c.deleted_at IS NULL AND @accomplishment_empty;
-- The skills of a candidate are spread over the positions, the newest position first.
SET @link_empty=(SELECT COUNT(*)=0 FROM (SELECT 1 FROM candidate_experience_skill LIMIT 1) x);
INSERT INTO candidate_experience_skill(candidate_experience_id,candidate_skill_id)
  SELECT e.id,k.id FROM (SELECT id,candidate_profile_id,ROW_NUMBER() OVER(PARTITION BY candidate_profile_id ORDER BY start_date DESC,id) n,COUNT(*) OVER(PARTITION BY candidate_profile_id) m FROM candidate_experience) e
  JOIN (SELECT id,candidate_profile_id,ROW_NUMBER() OVER(PARTITION BY candidate_profile_id ORDER BY years_experience DESC,id) n FROM candidate_skill) k
    ON k.candidate_profile_id=e.candidate_profile_id AND (e.n=1 AND k.n<=3 OR e.n=1+MOD(k.n,e.m)) WHERE @link_empty;
INSERT INTO organisation_detail(organisation_id,about_text,company_size_code,founded_year,content_language_id)
  SELECT o.id,CONCAT(o.organisation_name,' is a made-up company in the sample data.'),ELT(1+MOD(o.id,6),'size_1_10','size_11_50','size_51_200','size_201_1000','size_1001_5000','size_5001_plus'),1960+MOD(o.id*17,64),(SELECT id FROM language WHERE language_code='en')
  FROM organisation o WHERE NOT EXISTS (SELECT 1 FROM organisation_detail d WHERE d.organisation_id=o.id);
CALL sp_refresh_analytics();

-- ============================================================ 8. DATABASE ROLES: least privilege for every kind of access
CREATE ROLE IF NOT EXISTS talentra_guest_role,talentra_recruiter_role,talentra_consultant_role,talentra_analyst_role,talentra_auditor_role;
GRANT SELECT ON v_published_jobs TO talentra_guest_role;
GRANT SELECT ON v_open_gig TO talentra_guest_role;
GRANT SELECT ON v_reference_code TO talentra_guest_role;
GRANT EXECUTE ON PROCEDURE sp_company_job TO talentra_recruiter_role;
GRANT EXECUTE ON PROCEDURE sp_visible_candidate TO talentra_recruiter_role;
GRANT SELECT ON v_reference_code TO talentra_recruiter_role;
GRANT SELECT ON v_consultant_job TO talentra_consultant_role;
GRANT EXECUTE ON PROCEDURE sp_visible_candidate TO talentra_consultant_role;
GRANT SELECT ON v_reference_code TO talentra_consultant_role;
GRANT SELECT ON dim_date TO talentra_analyst_role;
GRANT SELECT ON dim_job TO talentra_analyst_role;
GRANT SELECT ON dim_organisation TO talentra_analyst_role;
GRANT SELECT ON dim_candidate TO talentra_analyst_role;
GRANT SELECT ON fact_application TO talentra_analyst_role;
GRANT SELECT ON fact_gig TO talentra_analyst_role;
GRANT SELECT ON agg_application_month TO talentra_analyst_role;
GRANT SELECT ON agg_organisation_month TO talentra_analyst_role;
GRANT SELECT ON agg_gig_month TO talentra_analyst_role;
GRANT SELECT ON agg_job_trend_month TO talentra_analyst_role;
GRANT SELECT ON agg_kpi_day TO talentra_analyst_role;
GRANT SELECT ON audit_event TO talentra_auditor_role;
GRANT SELECT ON login_attempt TO talentra_auditor_role;
GRANT SELECT ON v_masked_user TO talentra_auditor_role;
