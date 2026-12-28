# Seed validation report: talentra_smoke

28 December 2026, 11:12. Windows 11, 12 CPU cores, Intel64 Family 6 Model 154 Stepping 4, GenuineIntel, MySQL 8.0.41, buffer pool 1.88 GB. **0 checks failed.** A result of 0 means that no row breaks the rule.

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
| Likely duplicate candidates (same name, birth date and city) | 9 |
| Names in Hindi or Telugu script | 230 |

## Applications by status

| Status | Rows |
|---|---|
| applied | 1,650 |
| rejected | 1,000 |
| screening | 600 |
| shortlisted | 600 |
| interview | 500 |
| withdrawn | 250 |
| joined | 200 |
| offered | 200 |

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
| agg_application_month | 286 |
| agg_gig_month | 15 |
| agg_job_trend_month | 235 |
| agg_kpi_day | 16 |
| agg_organisation_month | 215 |
| application_answer | 0 |
| application_status_history | 12,350 |
| assessment | 10 |
| audit_event | 1,531 |
| block_list | 100 |
| candidate_accomplishment | 329 |
| candidate_activity_log | 1,700 |
| candidate_assessment | 250 |
| candidate_career_preference | 989 |
| candidate_certification | 124 |
| candidate_contact | 2,000 |
| candidate_education | 1,615 |
| candidate_experience | 1,400 |
| candidate_experience_skill | 4,200 |
| candidate_job_activity | 2,000 |
| candidate_language | 1,800 |
| candidate_preferred_city | 955 |
| candidate_profile | 1,000 |
| candidate_project | 800 |
| candidate_skill | 4,000 |
| city | 31 |
| community_post | 100 |
| community_reaction | 300 |
| company_data_reference | 40 |
| consent_record | 1,706 |
| country | 3 |
| course_enrolment | 400 |
| credential | 1,137 |
| credit_consumption | 500 |
| dim_candidate | 1,000 |
| dim_date | 3,287 |
| dim_job | 118 |
| dim_organisation | 22 |
| employer_shortlist | 1,500 |
| employer_shortlist_history | 1,500 |
| employment_type | 6 |
| external_event | 916 |
| external_reference | 120 |
| fact_application | 5,000 |
| fact_gig | 31 |
| faq | 14 |
| feature_flag | 3 |
| gig_application | 251 |
| gig_assignment | 31 |
| gig_availability | 150 |
| gig_earning_reconciliation | 31 |
| gig_rating | 20 |
| gig_request | 50 |
| gig_service | 100 |
| gig_worker_list | 25 |
| gig_worker_profile | 50 |
| identity_verification | 500 |
| industry | 20 |
| interview | 1,300 |
| invoice | 320 |
| job_alert_preference | 400 |
| job_application | 5,000 |
| job_offer | 400 |
| job_position | 133 |
| job_requirement | 100 |
| job_role | 32 |
| job_skill | 399 |
| language | 3 |
| licence_seat | 60 |
| login_attempt | 1,734 |
| notification | 103 |
| notification_delivery | 2,003 |
| organisation | 22 |
| organisation_detail | 22 |
| organisation_identifier | 40 |
| organisation_location | 35 |
| organisation_user | 62 |
| outreach_batch | 100 |
| outreach_recipient | 2,000 |
| payment_order | 385 |
| payment_refund | 2 |
| permission | 24 |
| plan_entitlement | 20 |
| profile_download_history | 300 |
| profile_view_history | 1,000 |
| qualification | 17 |
| questionnaire | 50 |
| questionnaire_question | 200 |
| recruiter_mapping | 66 |
| reference_code | 236 |
| reference_code_translation | 708 |
| referral_event | 100 |
| registered_device | 1,594 |
| resume_template | 5 |
| resume_version | 1,600 |
| retention_rule | 16 |
| role_permission | 71 |
| skill | 72 |
| social_share_event | 100 |
| sourcing_request | 30 |
| sourcing_shortlist | 54 |
| state | 16 |
| subscription_licence | 20 |
| subscription_period | 60 |
| subscription_plan | 5 |
| support_ticket | 50 |
| system_error_log | 50 |
| ui_translation | 921 |
| user_account | 1,137 |
| user_preference | 1,137 |
| user_role | 1,157 |
| user_session | 1,594 |
| wallet | 65 |
| wallet_ledger | 763 |
| work_type | 3 |
