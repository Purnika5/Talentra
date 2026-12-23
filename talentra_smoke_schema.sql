-- Creates a SEPARATE test database talentra_smoke with the same 98 tables, for the smoke test.
-- Run in MySQL Workbench as root. It does not touch the real talentra database.

-- TALENTRA DATABASE | MySQL 8.0
-- Generated starter schema from the Talentra Database Design Hackathon Docket.
-- Run this in MySQL Workbench as a fresh schema.
-- WARNING: CREATE DATABASE IF NOT EXISTS does not delete existing data.
-- All timestamps are UTC. Monetary values use DECIMAL + currency_code.
-- Sensitive identifiers/tokens must be encrypted/tokenised by the application or KMS.
-- Audit/event and financial ledger tables are intended to be append-only by permissions.

CREATE DATABASE IF NOT EXISTS talentra_smoke
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE talentra_smoke;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 1;

-- 1. MASTER DATA
CREATE TABLE IF NOT EXISTS country (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  country_code CHAR(2) NOT NULL UNIQUE,
  name VARCHAR(150) NOT NULL,
  phone_code VARCHAR(8),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_by BIGINT UNSIGNED NULL, updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS state (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  country_id BIGINT UNSIGNED NOT NULL,
  state_code VARCHAR(20), name VARCHAR(150) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_state_country_code (country_id,state_code),
  CONSTRAINT fk_state_country FOREIGN KEY(country_id) REFERENCES country(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS city (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  state_id BIGINT UNSIGNED NOT NULL,
  name VARCHAR(150) NOT NULL, latitude DECIMAL(10,7), longitude DECIMAL(10,7),
  place_reference VARCHAR(255), is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_city_state_name(state_id,name),
  CONSTRAINT fk_city_state FOREIGN KEY(state_id) REFERENCES state(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS language (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  language_code VARCHAR(10) NOT NULL UNIQUE, language_name VARCHAR(100) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE, sort_order INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS skill (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  skill_name VARCHAR(150) NOT NULL UNIQUE, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS qualification (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  qualification_name VARCHAR(150) NOT NULL UNIQUE, level_code VARCHAR(40),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS industry (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  industry_name VARCHAR(150) NOT NULL UNIQUE, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_role (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  role_name VARCHAR(150) NOT NULL UNIQUE, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS employment_type (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(40) NOT NULL UNIQUE, display_name VARCHAR(100) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  sort_order INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS work_type (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(40) NOT NULL UNIQUE, display_name VARCHAR(100) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  sort_order INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ui_translation (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  translation_key VARCHAR(180) NOT NULL, language_id BIGINT UNSIGNED NOT NULL,
  translated_text VARCHAR(1000) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_translation_key_language(translation_key,language_id),
  CONSTRAINT fk_translation_language FOREIGN KEY(language_id) REFERENCES language(id)
) ENGINE=InnoDB;

-- 2. IDENTITY, ACCESS, ORGANISATIONS
CREATE TABLE IF NOT EXISTS user_account (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(254) NOT NULL UNIQUE, phone_e164 VARCHAR(20), phone_country_code VARCHAR(8),
  display_name VARCHAR(150) NOT NULL, account_status VARCHAR(30) NOT NULL DEFAULT 'pending',
  preferred_language_id BIGINT UNSIGNED, email_verified BOOLEAN NOT NULL DEFAULT FALSE,
  phone_verified BOOLEAN NOT NULL DEFAULT FALSE, last_login_at DATETIME,
  deleted_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_user_status(account_status),
  CONSTRAINT fk_user_language FOREIGN KEY(preferred_language_id) REFERENCES language(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS credential (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL, password_changed_at DATETIME,
  mfa_enabled BOOLEAN NOT NULL DEFAULT FALSE, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_credential_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS access_role (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  role_code VARCHAR(50) NOT NULL UNIQUE, role_name VARCHAR(100) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS permission (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  permission_code VARCHAR(100) NOT NULL UNIQUE, description VARCHAR(255),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_role (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, access_role_id BIGINT UNSIGNED NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_user_role(user_account_id,access_role_id),
  CONSTRAINT fk_user_role_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_user_role_role FOREIGN KEY(access_role_id) REFERENCES access_role(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS role_permission (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  access_role_id BIGINT UNSIGNED NOT NULL, permission_id BIGINT UNSIGNED NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_role_permission(access_role_id,permission_id),
  CONSTRAINT fk_role_permission_role FOREIGN KEY(access_role_id) REFERENCES access_role(id),
  CONSTRAINT fk_role_permission_permission FOREIGN KEY(permission_id) REFERENCES permission(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS consent_record (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, consent_type VARCHAR(80) NOT NULL,
  consent_version VARCHAR(40) NOT NULL, granted BOOLEAN NOT NULL, recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  source_ip VARBINARY(16), withdrawn_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_consent_user(user_account_id,consent_type),
  CONSTRAINT fk_consent_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS audit_event (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  actor_user_id BIGINT UNSIGNED NULL, action_code VARCHAR(100) NOT NULL,
  entity_name VARCHAR(100) NOT NULL, entity_id BIGINT UNSIGNED,
  event_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, ip_address VARBINARY(16),
  outcome VARCHAR(30) NOT NULL DEFAULT 'success', details JSON,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_audit_actor_time(actor_user_id,event_time), KEY idx_audit_entity(entity_name,entity_id),
  CONSTRAINT fk_audit_actor FOREIGN KEY(actor_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS system_error_log (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  error_code VARCHAR(80), message VARCHAR(1000) NOT NULL, component VARCHAR(100),
  occurred_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, correlation_id VARCHAR(100),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS organisation (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  parent_organisation_id BIGINT UNSIGNED NULL, organisation_name VARCHAR(200) NOT NULL,
  organisation_type VARCHAR(40) NOT NULL, website VARCHAR(255), industry_id BIGINT UNSIGNED,
  verification_status VARCHAR(30) NOT NULL DEFAULT 'pending', account_status VARCHAR(30) NOT NULL DEFAULT 'active',
  deleted_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_org_parent(parent_organisation_id),
  CONSTRAINT fk_org_parent FOREIGN KEY(parent_organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_org_industry FOREIGN KEY(industry_id) REFERENCES industry(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS organisation_identifier (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, country_id BIGINT UNSIGNED NOT NULL,
  identifier_type VARCHAR(50) NOT NULL, identifier_token VARCHAR(255) NOT NULL,
  verification_status VARCHAR(30) NOT NULL DEFAULT 'pending', verified_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_org_identifier(country_id,identifier_type,identifier_token),
  CONSTRAINT fk_org_identifier_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_org_identifier_country FOREIGN KEY(country_id) REFERENCES country(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS organisation_location (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, city_id BIGINT UNSIGNED,
  address_line VARCHAR(500), postal_code VARCHAR(20), is_head_office BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_org_location_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_org_location_city FOREIGN KEY(city_id) REFERENCES city(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS organisation_user (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, user_account_id BIGINT UNSIGNED NOT NULL,
  membership_role VARCHAR(50) NOT NULL, is_account_admin BOOLEAN NOT NULL DEFAULT FALSE,
  valid_from DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, valid_to DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_org_user_start(organisation_id,user_account_id,valid_from),
  CONSTRAINT fk_org_user_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_org_user_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT chk_org_user_dates CHECK(valid_to IS NULL OR valid_to >= valid_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS recruiter_mapping (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, recruiter_user_id BIGINT UNSIGNED NOT NULL,
  valid_from DATETIME NOT NULL, valid_to DATETIME NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_recruiter_org(recruiter_user_id,organisation_id),
  CONSTRAINT fk_recruiter_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_recruiter_user FOREIGN KEY(recruiter_user_id) REFERENCES user_account(id),
  CONSTRAINT chk_recruiter_dates CHECK(valid_to IS NULL OR valid_to >= valid_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS identity_verification (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, provider_code VARCHAR(80) NOT NULL,
  verification_token VARCHAR(255) NOT NULL, verification_status VARCHAR(30) NOT NULL,
  verified_at DATETIME NULL, response_reference VARCHAR(255),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_identity_user(user_account_id,verification_status),
  CONSTRAINT fk_identity_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

-- 3. CANDIDATE PROFILE
CREATE TABLE IF NOT EXISTS candidate_profile (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL UNIQUE, first_name VARCHAR(150) NOT NULL,
  last_name VARCHAR(150), date_of_birth DATE NULL, headline VARCHAR(250),
  summary TEXT, current_city_id BIGINT UNSIGNED, total_experience_months INT NOT NULL DEFAULT 0,
  profile_visibility VARCHAR(30) NOT NULL DEFAULT 'private', completion_score DECIMAL(5,2) NOT NULL DEFAULT 0,
  resume_visibility BOOLEAN NOT NULL DEFAULT FALSE, deleted_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_candidate_city(current_city_id), KEY idx_candidate_experience(total_experience_months),
  CONSTRAINT fk_candidate_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_candidate_city FOREIGN KEY(current_city_id) REFERENCES city(id),
  CONSTRAINT chk_candidate_experience CHECK(total_experience_months >= 0),
  CONSTRAINT chk_candidate_completion CHECK(completion_score BETWEEN 0 AND 100)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_contact (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, contact_type VARCHAR(30) NOT NULL,
  contact_value_encrypted VARBINARY(512) NOT NULL, is_primary BOOLEAN NOT NULL DEFAULT FALSE,
  verified_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_candidate_contact(candidate_profile_id,contact_type),
  CONSTRAINT fk_contact_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_education (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, qualification_id BIGINT UNSIGNED,
  institution_name VARCHAR(200) NOT NULL, field_of_study VARCHAR(150),
  start_date DATE, end_date DATE, grade_value VARCHAR(40), grade_scale VARCHAR(40),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_education_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_education_qualification FOREIGN KEY(qualification_id) REFERENCES qualification(id),
  CONSTRAINT chk_education_dates CHECK(end_date IS NULL OR start_date IS NULL OR end_date >= start_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_experience (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, employer_name VARCHAR(200) NOT NULL,
  job_title VARCHAR(150) NOT NULL, employment_type_id BIGINT UNSIGNED,
  start_date DATE NOT NULL, end_date DATE NULL, is_current BOOLEAN NOT NULL DEFAULT FALSE,
  description TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_experience_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_experience_type FOREIGN KEY(employment_type_id) REFERENCES employment_type(id),
  CONSTRAINT chk_experience_dates CHECK(end_date IS NULL OR end_date >= start_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_skill (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, skill_id BIGINT UNSIGNED NOT NULL,
  proficiency_level VARCHAR(30), years_experience DECIMAL(4,1),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_candidate_skill(candidate_profile_id,skill_id),
  CONSTRAINT fk_candidate_skill_profile FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_candidate_skill_skill FOREIGN KEY(skill_id) REFERENCES skill(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_language (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, language_id BIGINT UNSIGNED NOT NULL,
  proficiency_level VARCHAR(30),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_candidate_language(candidate_profile_id,language_id),
  CONSTRAINT fk_candidate_language_profile FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_candidate_language_language FOREIGN KEY(language_id) REFERENCES language(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_project (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, project_name VARCHAR(200) NOT NULL,
  role_name VARCHAR(150), start_date DATE, end_date DATE, description TEXT, outcome VARCHAR(500),
  project_type VARCHAR(30) NOT NULL DEFAULT 'candidate',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_project_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT chk_project_dates CHECK(end_date IS NULL OR start_date IS NULL OR end_date >= start_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS resume_template (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  template_name VARCHAR(150) NOT NULL, template_code VARCHAR(60) NOT NULL UNIQUE,
  template_body JSON, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS resume_version (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, resume_template_id BIGINT UNSIGNED,
  version_number INT NOT NULL, resume_title VARCHAR(200) NOT NULL, resume_body LONGTEXT NOT NULL,
  content_language_id BIGINT UNSIGNED, is_current BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_resume_version(candidate_profile_id,version_number),
  CONSTRAINT fk_resume_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_resume_template FOREIGN KEY(resume_template_id) REFERENCES resume_template(id),
  CONSTRAINT fk_resume_language FOREIGN KEY(content_language_id) REFERENCES language(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS assessment (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  assessment_name VARCHAR(180) NOT NULL, provider_name VARCHAR(120),
  description VARCHAR(500), is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_assessment (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, assessment_id BIGINT UNSIGNED NOT NULL,
  score DECIMAL(8,2), maximum_score DECIMAL(8,2), completed_at DATETIME,
  result_reference VARCHAR(255),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_candidate_assessment_profile FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_candidate_assessment_assessment FOREIGN KEY(assessment_id) REFERENCES assessment(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS course_enrolment (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, course_name VARCHAR(200) NOT NULL,
  provider_name VARCHAR(150), enrolment_status VARCHAR(30) NOT NULL DEFAULT 'enrolled',
  started_on DATE, completed_on DATE, credential_reference VARCHAR(255),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_course_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id)
) ENGINE=InnoDB;

-- 4. JOBS, QUESTIONNAIRES, APPLICATION PIPELINE
CREATE TABLE IF NOT EXISTS job_requirement (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, created_by_user_id BIGINT UNSIGNED NOT NULL,
  job_title VARCHAR(200) NOT NULL, job_description LONGTEXT NOT NULL,
  job_role_id BIGINT UNSIGNED, industry_id BIGINT UNSIGNED, employment_type_id BIGINT UNSIGNED,
  work_type_id BIGINT UNSIGNED, city_id BIGINT UNSIGNED,
  job_status VARCHAR(30) NOT NULL DEFAULT 'draft', publish_state VARCHAR(30) NOT NULL DEFAULT 'unpublished',
  consultant_open BOOLEAN NOT NULL DEFAULT FALSE, positions_count INT NOT NULL DEFAULT 1,
  min_experience_months INT NOT NULL DEFAULT 0, max_experience_months INT,
  min_salary DECIMAL(14,2), max_salary DECIMAL(14,2), currency_code CHAR(3),
  content_language_id BIGINT UNSIGNED, published_at DATETIME, closing_date DATE,
  deleted_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_job_status_publish(job_status,publish_state,published_at),
  KEY idx_job_org(organisation_id,job_status),
  KEY idx_job_role_city(job_role_id,city_id),
  CONSTRAINT fk_job_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_job_creator FOREIGN KEY(created_by_user_id) REFERENCES user_account(id),
  CONSTRAINT fk_job_role FOREIGN KEY(job_role_id) REFERENCES job_role(id),
  CONSTRAINT fk_job_industry FOREIGN KEY(industry_id) REFERENCES industry(id),
  CONSTRAINT fk_job_employment FOREIGN KEY(employment_type_id) REFERENCES employment_type(id),
  CONSTRAINT fk_job_work_type FOREIGN KEY(work_type_id) REFERENCES work_type(id),
  CONSTRAINT fk_job_city FOREIGN KEY(city_id) REFERENCES city(id),
  CONSTRAINT fk_job_language FOREIGN KEY(content_language_id) REFERENCES language(id),
  CONSTRAINT chk_job_positions CHECK(positions_count > 0),
  CONSTRAINT chk_job_experience CHECK(max_experience_months IS NULL OR max_experience_months >= min_experience_months),
  CONSTRAINT chk_job_salary CHECK(max_salary IS NULL OR min_salary IS NULL OR max_salary >= min_salary),
  CONSTRAINT chk_job_closing CHECK(closing_date IS NULL OR closing_date >= DATE(created_at))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_skill (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_requirement_id BIGINT UNSIGNED NOT NULL, skill_id BIGINT UNSIGNED NOT NULL,
  is_mandatory BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_job_skill(job_requirement_id,skill_id),
  CONSTRAINT fk_job_skill_job FOREIGN KEY(job_requirement_id) REFERENCES job_requirement(id),
  CONSTRAINT fk_job_skill_skill FOREIGN KEY(skill_id) REFERENCES skill(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_position (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_requirement_id BIGINT UNSIGNED NOT NULL, position_title VARCHAR(180) NOT NULL,
  headcount INT NOT NULL DEFAULT 1, location_city_id BIGINT UNSIGNED,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_position_job FOREIGN KEY(job_requirement_id) REFERENCES job_requirement(id),
  CONSTRAINT fk_position_city FOREIGN KEY(location_city_id) REFERENCES city(id),
  CONSTRAINT chk_position_headcount CHECK(headcount > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS questionnaire (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_requirement_id BIGINT UNSIGNED NOT NULL, title VARCHAR(180) NOT NULL,
  is_required BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_questionnaire_job FOREIGN KEY(job_requirement_id) REFERENCES job_requirement(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS questionnaire_question (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  questionnaire_id BIGINT UNSIGNED NOT NULL, question_text VARCHAR(1000) NOT NULL,
  question_type VARCHAR(30) NOT NULL, is_required BOOLEAN NOT NULL DEFAULT TRUE, sort_order INT NOT NULL DEFAULT 0,
  options_json JSON,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_question_questionnaire FOREIGN KEY(questionnaire_id) REFERENCES questionnaire(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_application (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_requirement_id BIGINT UNSIGNED NOT NULL, candidate_profile_id BIGINT UNSIGNED NOT NULL,
  resume_version_id BIGINT UNSIGNED, application_status VARCHAR(30) NOT NULL DEFAULT 'applied',
  applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, source_code VARCHAR(40) NOT NULL DEFAULT 'direct',
  withdrawn_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_application_job_candidate(job_requirement_id,candidate_profile_id),
  KEY idx_application_candidate(candidate_profile_id,applied_at),
  KEY idx_application_job_status(job_requirement_id,application_status),
  CONSTRAINT fk_application_job FOREIGN KEY(job_requirement_id) REFERENCES job_requirement(id),
  CONSTRAINT fk_application_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_application_resume FOREIGN KEY(resume_version_id) REFERENCES resume_version(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS application_status_history (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_application_id BIGINT UNSIGNED NOT NULL, old_status VARCHAR(30), new_status VARCHAR(30) NOT NULL,
  changed_by_user_id BIGINT UNSIGNED, changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  remarks VARCHAR(1000),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_application_history(job_application_id,changed_at),
  CONSTRAINT fk_application_history_application FOREIGN KEY(job_application_id) REFERENCES job_application(id),
  CONSTRAINT fk_application_history_actor FOREIGN KEY(changed_by_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS interview (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_application_id BIGINT UNSIGNED NOT NULL, scheduled_at DATETIME NOT NULL,
  interview_mode VARCHAR(30) NOT NULL, location_or_link VARCHAR(500),
  interview_status VARCHAR(30) NOT NULL DEFAULT 'scheduled', feedback TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_interview_application FOREIGN KEY(job_application_id) REFERENCES job_application(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_offer (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_application_id BIGINT UNSIGNED NOT NULL, offer_status VARCHAR(30) NOT NULL DEFAULT 'issued',
  offered_salary DECIMAL(14,2), currency_code CHAR(3), issued_at DATETIME, expires_at DATETIME,
  accepted_at DATETIME, joined_at DATETIME,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_offer_application(job_application_id),
  CONSTRAINT fk_offer_application FOREIGN KEY(job_application_id) REFERENCES job_application(id),
  CONSTRAINT chk_offer_dates CHECK(expires_at IS NULL OR issued_at IS NULL OR expires_at >= issued_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS employer_shortlist (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_requirement_id BIGINT UNSIGNED NOT NULL, candidate_profile_id BIGINT UNSIGNED NOT NULL,
  added_by_user_id BIGINT UNSIGNED NOT NULL, shortlist_status VARCHAR(30) NOT NULL DEFAULT 'shortlisted',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_employer_shortlist(job_requirement_id,candidate_profile_id),
  CONSTRAINT fk_shortlist_job FOREIGN KEY(job_requirement_id) REFERENCES job_requirement(id),
  CONSTRAINT fk_shortlist_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_shortlist_actor FOREIGN KEY(added_by_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS candidate_job_activity (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, job_requirement_id BIGINT UNSIGNED,
  activity_type VARCHAR(40) NOT NULL, occurred_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  metadata JSON,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_candidate_activity(candidate_profile_id,occurred_at),
  CONSTRAINT fk_job_activity_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_job_activity_job FOREIGN KEY(job_requirement_id) REFERENCES job_requirement(id)
) ENGINE=InnoDB;

-- 5. BLOCKING, SOURCING, CONSULTANT WORKFLOW
CREATE TABLE IF NOT EXISTS block_list (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  blocker_user_id BIGINT UNSIGNED NOT NULL, blocked_user_id BIGINT UNSIGNED NULL,
  blocked_organisation_id BIGINT UNSIGNED NULL, reason VARCHAR(500),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_block_blocker FOREIGN KEY(blocker_user_id) REFERENCES user_account(id),
  CONSTRAINT fk_block_user FOREIGN KEY(blocked_user_id) REFERENCES user_account(id),
  CONSTRAINT fk_block_org FOREIGN KEY(blocked_organisation_id) REFERENCES organisation(id),
  CONSTRAINT chk_block_target CHECK((blocked_user_id IS NOT NULL AND blocked_organisation_id IS NULL) OR (blocked_user_id IS NULL AND blocked_organisation_id IS NOT NULL))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sourcing_request (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_requirement_id BIGINT UNSIGNED NOT NULL, requesting_user_id BIGINT UNSIGNED NOT NULL,
  consultant_user_id BIGINT UNSIGNED, request_status VARCHAR(30) NOT NULL DEFAULT 'open',
  request_message VARCHAR(1000), responded_at DATETIME,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_sourcing_consultant(consultant_user_id,request_status),
  CONSTRAINT fk_sourcing_job FOREIGN KEY(job_requirement_id) REFERENCES job_requirement(id),
  CONSTRAINT fk_sourcing_requester FOREIGN KEY(requesting_user_id) REFERENCES user_account(id),
  CONSTRAINT fk_sourcing_consultant FOREIGN KEY(consultant_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sourcing_shortlist (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  sourcing_request_id BIGINT UNSIGNED NOT NULL, employer_shortlist_id BIGINT UNSIGNED,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, added_by_user_id BIGINT UNSIGNED NOT NULL,
  shortlist_status VARCHAR(30) NOT NULL DEFAULT 'proposed',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_sourcing_shortlist_request FOREIGN KEY(sourcing_request_id) REFERENCES sourcing_request(id),
  CONSTRAINT fk_sourcing_shortlist_employer FOREIGN KEY(employer_shortlist_id) REFERENCES employer_shortlist(id),
  CONSTRAINT fk_sourcing_shortlist_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_sourcing_shortlist_actor FOREIGN KEY(added_by_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS outreach_batch (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, created_by_user_id BIGINT UNSIGNED NOT NULL,
  batch_status VARCHAR(30) NOT NULL DEFAULT 'queued', channel_code VARCHAR(30) NOT NULL,
  scheduled_at DATETIME, completed_at DATETIME,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_outreach_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_outreach_user FOREIGN KEY(created_by_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS outreach_recipient (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  outreach_batch_id BIGINT UNSIGNED NOT NULL, candidate_profile_id BIGINT UNSIGNED NOT NULL,
  delivery_status VARCHAR(30) NOT NULL DEFAULT 'pending', delivered_at DATETIME,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_outreach_recipient(outreach_batch_id,candidate_profile_id),
  CONSTRAINT fk_recipient_batch FOREIGN KEY(outreach_batch_id) REFERENCES outreach_batch(id),
  CONSTRAINT fk_recipient_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id)
) ENGINE=InnoDB;

-- 6. GIG MARKETPLACE (separate gig-specific lifecycle)
CREATE TABLE IF NOT EXISTS gig_worker_profile (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL UNIQUE, profile_summary TEXT,
  default_rate DECIMAL(14,2), currency_code CHAR(3), is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_gig_worker_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT chk_gig_rate CHECK(default_rate IS NULL OR default_rate >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_service (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  gig_worker_profile_id BIGINT UNSIGNED NOT NULL, service_name VARCHAR(180) NOT NULL,
  description VARCHAR(1000), charge_rate DECIMAL(14,2) NOT NULL, currency_code CHAR(3) NOT NULL,
  rate_unit VARCHAR(30) NOT NULL DEFAULT 'fixed',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_gig_service_worker FOREIGN KEY(gig_worker_profile_id) REFERENCES gig_worker_profile(id),
  CONSTRAINT chk_gig_service_rate CHECK(charge_rate >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_availability (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  gig_worker_profile_id BIGINT UNSIGNED NOT NULL, available_from DATETIME NOT NULL,
  available_to DATETIME NOT NULL, availability_status VARCHAR(30) NOT NULL DEFAULT 'available',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_gig_availability(gig_worker_profile_id,available_from,available_to),
  CONSTRAINT fk_gig_availability_worker FOREIGN KEY(gig_worker_profile_id) REFERENCES gig_worker_profile(id),
  CONSTRAINT chk_gig_availability_dates CHECK(available_to > available_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_request (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  requester_organisation_id BIGINT UNSIGNED NOT NULL, created_by_user_id BIGINT UNSIGNED NOT NULL,
  title VARCHAR(200) NOT NULL, description LONGTEXT NOT NULL,
  starts_at DATETIME NOT NULL, ends_at DATETIME NOT NULL,
  pricing_type VARCHAR(20) NOT NULL, price_amount DECIMAL(14,2) NOT NULL, currency_code CHAR(3) NOT NULL,
  gig_status VARCHAR(30) NOT NULL DEFAULT 'open',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_gig_request_status(gig_status,starts_at),
  CONSTRAINT fk_gig_request_org FOREIGN KEY(requester_organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_gig_request_user FOREIGN KEY(created_by_user_id) REFERENCES user_account(id),
  CONSTRAINT chk_gig_request_dates CHECK(ends_at > starts_at),
  CONSTRAINT chk_gig_request_price CHECK(price_amount >= 0),
  CONSTRAINT chk_gig_pricing_type CHECK(pricing_type IN ('fixed','hourly','daily','project'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_application (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  gig_request_id BIGINT UNSIGNED NOT NULL, gig_worker_profile_id BIGINT UNSIGNED NOT NULL,
  application_status VARCHAR(30) NOT NULL DEFAULT 'applied', applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  proposed_amount DECIMAL(14,2), currency_code CHAR(3), message VARCHAR(1000),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_gig_application(gig_request_id,gig_worker_profile_id),
  CONSTRAINT fk_gig_application_request FOREIGN KEY(gig_request_id) REFERENCES gig_request(id),
  CONSTRAINT fk_gig_application_worker FOREIGN KEY(gig_worker_profile_id) REFERENCES gig_worker_profile(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_assignment (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  gig_application_id BIGINT UNSIGNED NOT NULL UNIQUE, assignment_status VARCHAR(30) NOT NULL DEFAULT 'accepted',
  external_handoff_reference VARCHAR(255) UNIQUE, external_status VARCHAR(80),
  started_at DATETIME, completed_at DATETIME,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_gig_assignment_application FOREIGN KEY(gig_application_id) REFERENCES gig_application(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_earning_reconciliation (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  gig_assignment_id BIGINT UNSIGNED NOT NULL, external_event_reference VARCHAR(255) NOT NULL UNIQUE,
  estimated_amount DECIMAL(14,2), total_amount DECIMAL(14,2), projected_amount DECIMAL(14,2),
  currency_code CHAR(3) NOT NULL, reconciled_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  source_system VARCHAR(80) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_gig_earning_assignment FOREIGN KEY(gig_assignment_id) REFERENCES gig_assignment(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_worker_list (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  requester_user_id BIGINT UNSIGNED NOT NULL, gig_worker_profile_id BIGINT UNSIGNED NOT NULL,
  list_type VARCHAR(20) NOT NULL, note VARCHAR(500),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_gig_worker_list(requester_user_id,gig_worker_profile_id,list_type),
  CONSTRAINT fk_gig_list_requester FOREIGN KEY(requester_user_id) REFERENCES user_account(id),
  CONSTRAINT fk_gig_list_worker FOREIGN KEY(gig_worker_profile_id) REFERENCES gig_worker_profile(id),
  CONSTRAINT chk_gig_list_type CHECK(list_type IN ('favourite','blacklist'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gig_rating (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  gig_assignment_id BIGINT UNSIGNED NOT NULL UNIQUE, requester_user_id BIGINT UNSIGNED NOT NULL,
  rating TINYINT UNSIGNED NOT NULL, review VARCHAR(1000),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_gig_rating_assignment FOREIGN KEY(gig_assignment_id) REFERENCES gig_assignment(id),
  CONSTRAINT fk_gig_rating_requester FOREIGN KEY(requester_user_id) REFERENCES user_account(id),
  CONSTRAINT chk_gig_rating CHECK(rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;

-- 7. LICENCES, DEVICES, SESSIONS
CREATE TABLE IF NOT EXISTS subscription_plan (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  plan_code VARCHAR(50) NOT NULL UNIQUE, plan_name VARCHAR(120) NOT NULL,
  billing_period VARCHAR(30) NOT NULL, price_amount DECIMAL(14,2) NOT NULL DEFAULT 0,
  currency_code CHAR(3) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT chk_plan_price CHECK(price_amount >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS plan_entitlement (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  subscription_plan_id BIGINT UNSIGNED NOT NULL, entitlement_code VARCHAR(80) NOT NULL,
  entitlement_value VARCHAR(255) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_plan_entitlement(subscription_plan_id,entitlement_code),
  CONSTRAINT fk_entitlement_plan FOREIGN KEY(subscription_plan_id) REFERENCES subscription_plan(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS subscription_licence (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, subscription_plan_id BIGINT UNSIGNED NOT NULL,
  max_users INT NOT NULL, max_devices_per_user INT NOT NULL,
  licence_status VARCHAR(30) NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_licence_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_licence_plan FOREIGN KEY(subscription_plan_id) REFERENCES subscription_plan(id),
  CONSTRAINT chk_licence_users CHECK(max_users > 0),
  CONSTRAINT chk_licence_devices CHECK(max_devices_per_user > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS licence_seat (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  subscription_licence_id BIGINT UNSIGNED NOT NULL, user_account_id BIGINT UNSIGNED NOT NULL,
  assigned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, released_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_licence_seat_active(subscription_licence_id,released_at),
  CONSTRAINT fk_seat_licence FOREIGN KEY(subscription_licence_id) REFERENCES subscription_licence(id),
  CONSTRAINT fk_seat_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS registered_device (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, device_fingerprint_hash VARCHAR(255) NOT NULL,
  device_name VARCHAR(150), registered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  revoked_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_user_device(user_account_id,device_fingerprint_hash),
  CONSTRAINT fk_device_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_session (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, registered_device_id BIGINT UNSIGNED NOT NULL,
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, last_activity_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ended_at DATETIME NULL, revoked_at DATETIME NULL, session_token_hash VARCHAR(255) NOT NULL UNIQUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_session_active(user_account_id,ended_at,revoked_at),
  CONSTRAINT fk_session_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_session_device FOREIGN KEY(registered_device_id) REFERENCES registered_device(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS login_attempt (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NULL, attempted_email VARCHAR(254),
  attempted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, success BOOLEAN NOT NULL DEFAULT FALSE,
  ip_address VARBINARY(16), failure_reason VARCHAR(120),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_login_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

-- 8. SUBSCRIPTIONS, PAYMENTS, WALLET AND DOWNLOAD HISTORY
CREATE TABLE IF NOT EXISTS subscription_period (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  subscription_licence_id BIGINT UNSIGNED NOT NULL, starts_at DATETIME NOT NULL, ends_at DATETIME NOT NULL,
  subscription_status VARCHAR(30) NOT NULL DEFAULT 'active', renewed_from_id BIGINT UNSIGNED NULL,
  cancelled_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_subscription_period( subscription_licence_id,starts_at,ends_at),
  CONSTRAINT fk_period_licence FOREIGN KEY(subscription_licence_id) REFERENCES subscription_licence(id),
  CONSTRAINT fk_period_renewal FOREIGN KEY(renewed_from_id) REFERENCES subscription_period(id),
  CONSTRAINT chk_subscription_dates CHECK(ends_at > starts_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payment_order (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, subscription_period_id BIGINT UNSIGNED NULL,
  gateway_code VARCHAR(60) NOT NULL, gateway_reference VARCHAR(255) NOT NULL UNIQUE,
  amount DECIMAL(14,2) NOT NULL, currency_code CHAR(3) NOT NULL,
  payment_status VARCHAR(30) NOT NULL DEFAULT 'initiated', idempotency_key VARCHAR(120) NOT NULL UNIQUE,
  paid_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_payment_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_payment_period FOREIGN KEY(subscription_period_id) REFERENCES subscription_period(id),
  CONSTRAINT chk_payment_amount CHECK(amount >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS invoice (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  payment_order_id BIGINT UNSIGNED NOT NULL UNIQUE, invoice_number VARCHAR(80) NOT NULL UNIQUE,
  issued_at DATETIME NOT NULL, total_amount DECIMAL(14,2) NOT NULL, currency_code CHAR(3) NOT NULL,
  invoice_status VARCHAR(30) NOT NULL DEFAULT 'issued',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_invoice_payment FOREIGN KEY(payment_order_id) REFERENCES payment_order(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payment_refund (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  payment_order_id BIGINT UNSIGNED NOT NULL, gateway_refund_reference VARCHAR(255) UNIQUE,
  refund_amount DECIMAL(14,2) NOT NULL, currency_code CHAR(3) NOT NULL,
  refund_status VARCHAR(30) NOT NULL DEFAULT 'requested', requested_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  processed_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_refund_payment FOREIGN KEY(payment_order_id) REFERENCES payment_order(id),
  CONSTRAINT chk_refund_amount CHECK(refund_amount > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS wallet (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL UNIQUE, currency_code CHAR(3) NOT NULL,
  wallet_status VARCHAR(30) NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_wallet_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS wallet_ledger (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  wallet_id BIGINT UNSIGNED NOT NULL, entry_type VARCHAR(30) NOT NULL,
  amount DECIMAL(14,2) NOT NULL, currency_code CHAR(3) NOT NULL,
  reference_type VARCHAR(60), reference_id BIGINT UNSIGNED, idempotency_key VARCHAR(120) NOT NULL UNIQUE,
  original_entry_id BIGINT UNSIGNED NULL, entry_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_wallet_ledger(wallet_id,entry_time),
  CONSTRAINT fk_wallet_ledger_wallet FOREIGN KEY(wallet_id) REFERENCES wallet(id),
  CONSTRAINT fk_wallet_ledger_original FOREIGN KEY(original_entry_id) REFERENCES wallet_ledger(id),
  CONSTRAINT chk_wallet_entry_amount CHECK(amount > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS credit_consumption (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  wallet_id BIGINT UNSIGNED NOT NULL, actor_user_id BIGINT UNSIGNED NOT NULL,
  usage_type VARCHAR(40) NOT NULL, credits_used DECIMAL(12,2) NOT NULL,
  reference_type VARCHAR(60), reference_id BIGINT UNSIGNED, consumed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_credit_wallet FOREIGN KEY(wallet_id) REFERENCES wallet(id),
  CONSTRAINT fk_credit_actor FOREIGN KEY(actor_user_id) REFERENCES user_account(id),
  CONSTRAINT chk_credit_used CHECK(credits_used > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS profile_download_history (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, actor_user_id BIGINT UNSIGNED NOT NULL,
  organisation_id BIGINT UNSIGNED, wallet_ledger_id BIGINT UNSIGNED,
  downloaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, purpose VARCHAR(255),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_download_candidate(candidate_profile_id,downloaded_at),
  CONSTRAINT fk_download_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_download_actor FOREIGN KEY(actor_user_id) REFERENCES user_account(id),
  CONSTRAINT fk_download_org FOREIGN KEY(organisation_id) REFERENCES organisation(id),
  CONSTRAINT fk_download_ledger FOREIGN KEY(wallet_ledger_id) REFERENCES wallet_ledger(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS profile_view_history (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, viewer_user_id BIGINT UNSIGNED NOT NULL,
  viewed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, source_code VARCHAR(40),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_profile_view(candidate_profile_id,viewed_at),
  CONSTRAINT fk_view_candidate FOREIGN KEY(candidate_profile_id) REFERENCES candidate_profile(id),
  CONSTRAINT fk_viewer_user FOREIGN KEY(viewer_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

-- 9. NOTIFICATIONS, PREFERENCES, COMMUNITY AND SUPPORT
CREATE TABLE IF NOT EXISTS user_preference (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL UNIQUE, language_id BIGINT UNSIGNED,
  profile_visibility VARCHAR(30) NOT NULL DEFAULT 'private',
  email_enabled BOOLEAN NOT NULL DEFAULT TRUE, sms_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  push_enabled BOOLEAN NOT NULL DEFAULT TRUE, privacy_settings JSON,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_preference_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_preference_language FOREIGN KEY(language_id) REFERENCES language(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_alert_preference (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, keyword VARCHAR(180),
  city_id BIGINT UNSIGNED, job_role_id BIGINT UNSIGNED, frequency_code VARCHAR(30) NOT NULL DEFAULT 'daily',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_alert_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_alert_city FOREIGN KEY(city_id) REFERENCES city(id),
  CONSTRAINT fk_alert_role FOREIGN KEY(job_role_id) REFERENCES job_role(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notification (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  notification_type VARCHAR(60) NOT NULL, title VARCHAR(200) NOT NULL,
  payload JSON, language_id BIGINT UNSIGNED,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_notification_language FOREIGN KEY(language_id) REFERENCES language(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notification_delivery (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  notification_id BIGINT UNSIGNED NOT NULL, user_account_id BIGINT UNSIGNED NOT NULL,
  provider_code VARCHAR(60) NOT NULL, delivery_status VARCHAR(30) NOT NULL DEFAULT 'queued',
  provider_reference VARCHAR(255), attempt_count INT NOT NULL DEFAULT 0,
  queued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, delivered_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_notification_delivery(user_account_id,delivery_status,queued_at),
  CONSTRAINT fk_delivery_notification FOREIGN KEY(notification_id) REFERENCES notification(id),
  CONSTRAINT fk_delivery_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS community_post (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, post_text TEXT NOT NULL,
  content_language_id BIGINT UNSIGNED, post_status VARCHAR(30) NOT NULL DEFAULT 'published',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_community_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_community_language FOREIGN KEY(content_language_id) REFERENCES language(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS community_reaction (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  community_post_id BIGINT UNSIGNED NOT NULL, user_account_id BIGINT UNSIGNED NOT NULL,
  reaction_type VARCHAR(30) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_community_reaction(community_post_id,user_account_id,reaction_type),
  CONSTRAINT fk_reaction_post FOREIGN KEY(community_post_id) REFERENCES community_post(id),
  CONSTRAINT fk_reaction_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS support_ticket (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, subject VARCHAR(200) NOT NULL,
  description TEXT NOT NULL, ticket_status VARCHAR(30) NOT NULL DEFAULT 'open',
  priority_code VARCHAR(20) NOT NULL DEFAULT 'normal', assigned_to_user_id BIGINT UNSIGNED,
  resolved_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_ticket_user FOREIGN KEY(user_account_id) REFERENCES user_account(id),
  CONSTRAINT fk_ticket_assignee FOREIGN KEY(assigned_to_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS faq (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  question VARCHAR(500) NOT NULL, answer TEXT NOT NULL,
  language_id BIGINT UNSIGNED, category VARCHAR(100), is_published BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_faq_language FOREIGN KEY(language_id) REFERENCES language(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS referral_event (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  referrer_user_id BIGINT UNSIGNED NOT NULL, referred_user_id BIGINT UNSIGNED NULL,
  referral_code VARCHAR(80) NOT NULL, referral_status VARCHAR(30) NOT NULL DEFAULT 'created',
  occurred_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_referral_referrer FOREIGN KEY(referrer_user_id) REFERENCES user_account(id),
  CONSTRAINT fk_referral_referred FOREIGN KEY(referred_user_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

-- 10. EXTERNAL INTEGRATION REFERENCES AND DATA LINEAGE
CREATE TABLE IF NOT EXISTS external_event (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  source_system VARCHAR(80) NOT NULL, external_event_id VARCHAR(255) NOT NULL,
  event_type VARCHAR(100) NOT NULL, processing_status VARCHAR(30) NOT NULL DEFAULT 'received',
  received_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, processed_at DATETIME NULL,
  payload_reference VARCHAR(500), error_message VARCHAR(1000),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_external_event(source_system,external_event_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS external_reference (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  entity_name VARCHAR(100) NOT NULL, internal_entity_id BIGINT UNSIGNED NOT NULL,
  source_system VARCHAR(80) NOT NULL, external_id VARCHAR(255) NOT NULL,
  source_updated_at DATETIME, last_synced_at DATETIME,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  UNIQUE KEY uq_external_reference(source_system,entity_name,external_id),
  KEY idx_external_internal(entity_name,internal_entity_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS company_data_reference (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, reference_type VARCHAR(40) NOT NULL,
  source_name VARCHAR(120) NOT NULL, source_reference VARCHAR(255),
  rating_value DECIMAL(5,2), salary_min DECIMAL(14,2), salary_max DECIMAL(14,2),
  currency_code CHAR(3), refreshed_at DATETIME NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_company_reference_org FOREIGN KEY(organisation_id) REFERENCES organisation(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS social_share_event (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_account_id BIGINT UNSIGNED NOT NULL, entity_type VARCHAR(50) NOT NULL,
  entity_id BIGINT UNSIGNED NOT NULL, destination_code VARCHAR(50) NOT NULL,
  shared_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_share_user FOREIGN KEY(user_account_id) REFERENCES user_account(id)
) ENGINE=InnoDB;

-- 11. ANALYTICS STAR-SCHEMA FOUNDATION
CREATE TABLE IF NOT EXISTS dim_date (
  date_key INT PRIMARY KEY, full_date DATE NOT NULL UNIQUE,
  calendar_year SMALLINT NOT NULL, calendar_quarter TINYINT NOT NULL,
  calendar_month TINYINT NOT NULL, month_name VARCHAR(20) NOT NULL,
  day_of_month TINYINT NOT NULL, day_of_week TINYINT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_job (
  job_key BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  job_requirement_id BIGINT UNSIGNED NOT NULL, job_title VARCHAR(200) NOT NULL,
  job_role_name VARCHAR(150), industry_name VARCHAR(150), employment_type_name VARCHAR(100),
  effective_from DATETIME NOT NULL, effective_to DATETIME NULL, is_current BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE KEY uq_dim_job_version(job_requirement_id,effective_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_organisation (
  organisation_key BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  organisation_id BIGINT UNSIGNED NOT NULL, organisation_name VARCHAR(200) NOT NULL,
  industry_name VARCHAR(150), effective_from DATETIME NOT NULL, effective_to DATETIME NULL,
  is_current BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE KEY uq_dim_org_version(organisation_id,effective_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_candidate (
  candidate_key BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  candidate_profile_id BIGINT UNSIGNED NOT NULL, experience_band VARCHAR(40),
  city_name VARCHAR(150), effective_from DATETIME NOT NULL, effective_to DATETIME NULL,
  is_current BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE KEY uq_dim_candidate_version(candidate_profile_id,effective_from)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_application (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  application_id BIGINT UNSIGNED NOT NULL UNIQUE,
  applied_date_key INT NOT NULL, job_key BIGINT UNSIGNED NOT NULL,
  organisation_key BIGINT UNSIGNED NOT NULL, candidate_key BIGINT UNSIGNED NOT NULL,
  application_count INT NOT NULL DEFAULT 1, status_code VARCHAR(30) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  KEY idx_fact_application_date(applied_date_key,status_code),
  CONSTRAINT fk_fact_app_date FOREIGN KEY(applied_date_key) REFERENCES dim_date(date_key),
  CONSTRAINT fk_fact_app_job FOREIGN KEY(job_key) REFERENCES dim_job(job_key),
  CONSTRAINT fk_fact_app_org FOREIGN KEY(organisation_key) REFERENCES dim_organisation(organisation_key),
  CONSTRAINT fk_fact_app_candidate FOREIGN KEY(candidate_key) REFERENCES dim_candidate(candidate_key)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_gig (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  gig_assignment_id BIGINT UNSIGNED NOT NULL UNIQUE,
  completed_date_key INT, organisation_key BIGINT UNSIGNED NOT NULL,
  estimated_amount DECIMAL(14,2), actual_amount DECIMAL(14,2), currency_code CHAR(3),
  gig_count INT NOT NULL DEFAULT 1,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, created_by BIGINT UNSIGNED NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, updated_by BIGINT UNSIGNED NULL,
  CONSTRAINT fk_fact_gig_date FOREIGN KEY(completed_date_key) REFERENCES dim_date(date_key),
  CONSTRAINT fk_fact_gig_org FOREIGN KEY(organisation_key) REFERENCES dim_organisation(organisation_key)
) ENGINE=InnoDB;

-- 12. STARTER REFERENCE DATA AND USEFUL VIEWS
INSERT IGNORE INTO country(country_code,name,phone_code) VALUES
('IN','India','+91'),('US','United States','+1'),('GB','United Kingdom','+44');

INSERT IGNORE INTO language(language_code,language_name,sort_order) VALUES
('en','English',1),('te','Telugu',2),('hi','Hindi',3);

INSERT IGNORE INTO access_role(role_code,role_name) VALUES
('super_admin','Super Admin'),('admin','Admin'),('account_admin','Account Admin'),
('guest','Guest'),('candidate','Candidate'),('employer','Employer'),
('recruiter','Recruiter'),('consultant','Consultant'),('placement_officer','Placement Officer');

INSERT IGNORE INTO employment_type(code,display_name,sort_order) VALUES
('full_time','Full Time',1),('contract','Contract',2),('part_time','Part Time',3),
('apprentice','Apprentice',4),('internship','Internship',5),('gig','Gig',6);

INSERT IGNORE INTO work_type(code,display_name,sort_order) VALUES
('onsite','On-site',1),('hybrid','Hybrid',2),('remote','Remote',3);

CREATE OR REPLACE VIEW v_published_jobs AS
SELECT j.id,j.job_title,j.organisation_id,j.job_role_id,j.city_id,j.employment_type_id,
       j.work_type_id,j.min_salary,j.max_salary,j.currency_code,j.published_at,j.closing_date
FROM job_requirement j
WHERE j.publish_state='published' AND j.job_status='open' AND j.deleted_at IS NULL;

CREATE OR REPLACE VIEW v_application_pipeline AS
SELECT j.id AS job_requirement_id,j.job_title,
       a.application_status,COUNT(*) AS application_count
FROM job_requirement j
LEFT JOIN job_application a ON a.job_requirement_id=j.id
GROUP BY j.id,j.job_title,a.application_status;

-- IMPORTANT IMPLEMENTATION NOTES:
-- 1) Enforce organisation/recruiter/consultant row access in the application service or MySQL views/procedures.
-- 2) Block visibility: every candidate search/profile query must exclude users/orgs blocked by that candidate.
-- 3) Recruiters must not have a candidate-registration permission.
-- 4) Device/session cap: begin a transaction, lock the relevant licence/seat row with SELECT ... FOR UPDATE,
--    count unended/unrevoked sessions, compare with max_devices_per_user, then insert or reject and audit.
-- 5) Prevent overlapping gig worker bookings in a transaction using SELECT ... FOR UPDATE on the worker,
--    checking time-window overlap before inserting an accepted assignment. A simple CHECK cannot enforce cross-row overlap.
-- 6) Prevent overlapping subscription periods similarly with transactional locking; a row CHECK only validates each period.
-- 7) Make audit_event, wallet_ledger, profile_download_history and history tables append-only for application roles
--    using GRANTs (no UPDATE/DELETE). Corrections are new compensating rows.
-- 8) This schema is the operational foundation; populate dim_date and SCD dimensions and build KPI-specific marts.
-- 9) The docket's 1M/5M seed benchmark is intentionally NOT auto-run here; generate synthetic data in a separate script.
-- 10) MySQL CHECK constraints are enforced from MySQL 8.0.16 onward.

GRANT SELECT, INSERT ON talentra_smoke.* TO 'talentra_seed'@'localhost';
