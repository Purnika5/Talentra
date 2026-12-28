# Seed validation report: talentra

28 December 2026, 10:34. Linux 6.18.44-fc-v5796, 2 CPU cores, x86_64, MySQL 8.0.46-0ubuntu0.24.04.6, buffer pool 4.00 GB. **0 checks failed.** A result of 0 means that no row breaks the rule.

## Rules

| Docket | Check | Rows that break it | Result |
|---|---|---|---|
| Section 5, group 3 | Email addresses with capital letters | 0 | Pass |
| Section 5, group 3 | Phone numbers that are not E.164 | 0 | Pass |
| Section 5, group 3 | Money without a currency (jobs, offers) | 0 | Pass |
| Section 5, group 5 | Salaries of zero | 0 | Pass |
| Section 5, group 5 | Empty texts used for 'missing' | 0 | Pass |
| Section 5, group 9 | People with more open sessions than devices allowed | 0 | Pass |
| Section 5, group 9 | Licences with more seats than allowed | 0 | Pass |
| Section 5, group 10 | Subscription periods that overlap | 0 | Pass |
| Section 5, group 10 | Wallets below zero | 0 | Pass |
| Section 5, group 10 | Reversals without the original entry | 0 | Pass |
| Gig rules | Gig workers booked twice | 0 | Pass |
| Section 3 | Sourcing requests for jobs that are not open to consultants | 0 | Pass |
| Section 3 | Jobs written by someone outside the company | 0 | Pass |
| Section 3 | Views by someone the candidate blocked | 0 | Pass |
| Section 3 | Recruiters who may register candidates | 0 | Pass |
| Section 4 | Skills linked to a position of another candidate | 0 | Pass |
| Pipeline | Applications without a history | 0 | Pass |
| Pipeline | Star schema rows with another status than the application | 0 | Pass |

## Planted data-quality cases

| Case | Rows |
|---|---|
| Likely duplicate candidates (same name, birth date and city) | 100 |
| Names in Hindi or Telugu script | 2,188 |

## Applications by status

| Status | Rows |
|---|---|
| applied | 16,500 |
| rejected | 10,000 |
| screening | 6,000 |
| shortlisted | 6,000 |
| interview | 5,000 |
| withdrawn | 2,500 |
| joined | 2,000 |
| offered | 2,000 |

## Code columns

| Column | Code list | Rows outside the list | Result |
|---|---|---|---|
| user_account.account_status | account_status | 0 | Pass |
| organisation.account_status | organisation_account_status | 0 | Pass |
| organisation.verification_status | verification_status | 0 | Pass |
| organisation.organisation_type | organisation_type | 0 | Pass |
| organisation_identifier.verification_status | verification_status | 0 | Pass |
| organisation_identifier.identifier_type | organisation_identifier_type | 0 | Pass |
| identity_verification.verification_status | verification_status | 0 | Pass |
| organisation_user.membership_role | membership_role | 0 | Pass |
| consent_record.consent_type | consent_type | 0 | Pass |
| audit_event.outcome | audit_outcome | 0 | Pass |
| candidate_contact.contact_type | contact_type | 0 | Pass |
| candidate_profile.profile_visibility | visibility | 0 | Pass |
| user_preference.profile_visibility | visibility | 0 | Pass |
| candidate_skill.proficiency_level | skill_level | 0 | Pass |
| candidate_language.proficiency_level | language_level | 0 | Pass |
| candidate_project.project_type | project_type | 0 | Pass |
| course_enrolment.enrolment_status | enrolment_status | 0 | Pass |
| job_requirement.job_status | job_status | 0 | Pass |
| job_requirement.publish_state | publish_state | 0 | Pass |
| job_requirement.currency_code | currency | 0 | Pass |
| job_application.application_status | application_status | 0 | Pass |
| job_application.source_code | application_source | 0 | Pass |
| application_status_history.new_status | application_status | 0 | Pass |
| application_status_history.old_status | application_status | 0 | Pass |
| questionnaire_question.question_type | question_type | 0 | Pass |
| interview.interview_mode | interview_mode | 0 | Pass |
| interview.interview_status | interview_status | 0 | Pass |
| job_offer.offer_status | offer_status | 0 | Pass |
| job_offer.currency_code | currency | 0 | Pass |
| employer_shortlist.shortlist_status | employer_shortlist_status | 0 | Pass |
| candidate_job_activity.activity_type | candidate_job_activity_type | 0 | Pass |
| sourcing_request.request_status | sourcing_request_status | 0 | Pass |
| sourcing_shortlist.shortlist_status | sourcing_shortlist_status | 0 | Pass |
| outreach_batch.batch_status | outreach_batch_status | 0 | Pass |
| outreach_batch.channel_code | message_channel | 0 | Pass |
| outreach_recipient.delivery_status | outreach_delivery_status | 0 | Pass |
| gig_service.rate_unit | gig_rate_unit | 0 | Pass |
| gig_service.currency_code | currency | 0 | Pass |
| gig_request.pricing_type | gig_rate_unit | 0 | Pass |
| gig_request.gig_status | gig_status | 0 | Pass |
| gig_request.currency_code | currency | 0 | Pass |
| gig_application.application_status | gig_application_status | 0 | Pass |
| gig_assignment.assignment_status | gig_assignment_status | 0 | Pass |
| gig_assignment.external_status | gig_external_status | 0 | Pass |
| gig_availability.availability_status | gig_availability_status | 0 | Pass |
| gig_worker_list.list_type | gig_list_type | 0 | Pass |
| subscription_licence.licence_status | licence_status | 0 | Pass |
| subscription_period.subscription_status | subscription_status | 0 | Pass |
| payment_order.payment_status | payment_status | 0 | Pass |
| payment_order.currency_code | currency | 0 | Pass |
| payment_refund.refund_status | refund_status | 0 | Pass |
| payment_refund.currency_code | currency | 0 | Pass |
| invoice.invoice_status | invoice_status | 0 | Pass |
| wallet.wallet_status | wallet_status | 0 | Pass |
| wallet.currency_code | currency | 0 | Pass |
| wallet_ledger.entry_type | wallet_entry_type | 0 | Pass |
| wallet_ledger.currency_code | currency | 0 | Pass |
| credit_consumption.usage_type | credit_usage_type | 0 | Pass |
| job_alert_preference.frequency_code | alert_frequency | 0 | Pass |
| notification_delivery.delivery_status | delivery_status | 0 | Pass |
| community_post.post_status | post_status | 0 | Pass |
| community_reaction.reaction_type | reaction_type | 0 | Pass |
| support_ticket.ticket_status | ticket_status | 0 | Pass |
| support_ticket.priority_code | ticket_priority | 0 | Pass |
| referral_event.referral_status | referral_status | 0 | Pass |
| external_event.processing_status | external_event_status | 0 | Pass |
| company_data_reference.reference_type | company_reference_type | 0 | Pass |
| profile_view_history.source_code | profile_view_source | 0 | Pass |
| candidate_career_preference.work_authorisation_code | work_authorisation | 0 | Pass |
| candidate_career_preference.currency_code | currency | 0 | Pass |
| organisation_detail.company_size_code | company_size | 0 | Pass |
| candidate_activity_log.activity_code | candidate_activity | 0 | Pass |
| candidate_accomplishment.accomplishment_type_code | accomplishment_type | 0 | Pass |

## Rows in each table

| Table | Rows |
|---|---|
| access_role | 9 |
| agg_application_month | 294 |
| agg_gig_month | 30 |
| agg_job_trend_month | 365 |
| agg_kpi_day | 16 |
| agg_organisation_month | 1,758 |
| application_answer | 0 |
| application_status_history | 123,500 |
| assessment | 10 |
| audit_event | 14,569 |
| block_list | 1,001 |
| candidate_accomplishment | 3,315 |
| candidate_activity_log | 17,000 |
| candidate_assessment | 2,500 |
| candidate_career_preference | 9,937 |
| candidate_certification | 1,243 |
| candidate_contact | 20,000 |
| candidate_education | 16,000 |
| candidate_experience | 14,000 |
| candidate_experience_skill | 42,000 |
| candidate_job_activity | 20,000 |
| candidate_language | 18,000 |
| candidate_preferred_city | 9,623 |
| candidate_profile | 10,000 |
| candidate_project | 8,000 |
| candidate_skill | 40,000 |
| city | 31 |
| community_post | 1,000 |
| community_reaction | 3,000 |
| company_data_reference | 200 |
| consent_record | 16,320 |
| country | 3 |
| course_enrolment | 4,000 |
| credential | 10,880 |
| credit_consumption | 4,500 |
| dim_candidate | 10,000 |
| dim_date | 3,287 |
| dim_job | 1,177 |
| dim_organisation | 105 |
| employer_shortlist | 15,000 |
| employer_shortlist_history | 15,000 |
| employment_type | 6 |
| external_event | 7,360 |
| external_reference | 1,100 |
| fact_application | 50,000 |
| fact_gig | 310 |
| faq | 14 |
| feature_flag | 3 |
| gig_application | 2,510 |
| gig_assignment | 310 |
| gig_availability | 1,500 |
| gig_earning_reconciliation | 310 |
| gig_rating | 206 |
| gig_request | 500 |
| gig_service | 1,000 |
| gig_worker_list | 250 |
| gig_worker_profile | 500 |
| identity_verification | 5,000 |
| industry | 20 |
| interview | 13,000 |
| invoice | 1,700 |
| job_alert_preference | 4,000 |
| job_application | 50,000 |
| job_offer | 4,000 |
| job_position | 1,333 |
| job_requirement | 1,000 |
| job_role | 32 |
| job_skill | 3,999 |
| language | 3 |
| licence_seat | 300 |
| login_attempt | 16,537 |
| notification | 1,000 |
| notification_delivery | 20,000 |
| organisation | 105 |
| organisation_detail | 105 |
| organisation_identifier | 200 |
| organisation_location | 168 |
| organisation_user | 310 |
| outreach_batch | 500 |
| outreach_recipient | 10,000 |
| payment_order | 2,050 |
| payment_refund | 10 |
| permission | 24 |
| plan_entitlement | 20 |
| profile_download_history | 3,000 |
| profile_view_history | 10,000 |
| qualification | 17 |
| questionnaire | 500 |
| questionnaire_question | 2,000 |
| recruiter_mapping | 330 |
| reference_code | 236 |
| reference_code_translation | 708 |
| referral_event | 1,000 |
| registered_device | 15,232 |
| resume_template | 5 |
| resume_version | 16,000 |
| retention_rule | 16 |
| role_permission | 71 |
| skill | 72 |
| social_share_event | 1,000 |
| sourcing_request | 300 |
| sourcing_shortlist | 540 |
| state | 16 |
| subscription_licence | 100 |
| subscription_period | 300 |
| subscription_plan | 5 |
| support_ticket | 500 |
| system_error_log | 500 |
| ui_translation | 81 |
| user_account | 10,880 |
| user_preference | 10,880 |
| user_role | 10,980 |
| user_session | 15,232 |
| wallet | 350 |
| wallet_ledger | 5,930 |
| work_type | 3 |
