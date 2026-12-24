# Competitive coverage benchmark (section 4)

Compared with Naukri, Monster and LinkedIn. The entries come from their public help pages and guides, read on 24 December 2026. What they store internally is not public, so **"not found" means that the pages we read do not mention it, not that the platform lacks it.**

About Monster: the job board was sold to Bold in July 2025 after a Chapter 11 filing, and the brand continues [12]. The former Monster site for India and the Gulf now runs as *foundit*; its privacy page still names the company Monster.com (India) [9].

## Candidate profile

| Data element | Naukri | Monster | LinkedIn | Talentra | Result |
|---|---|---|---|---|---|
| Headline and summary | Yes [1] | Summary [9] | Yes [5] | `candidate_profile` | Matches |
| Work experience | Yes [1][2] | Yes [8][9] | Yes [5] | `candidate_experience` | Matches |
| Education | Yes [1] | Yes [8][9] | Yes [5] | `candidate_education` | Matches |
| Skills | Key skills and IT skills [1] | Yes [9] | Yes, tied to a position [6] | `candidate_skill` with level and years | Matches; **falls short** of LinkedIn's link to a position |
| Projects | Yes [1] | Not found | Yes [5] | `candidate_project`, also for gigs, with outcome | Exceeds |
| Languages | Yes [2] | Yes [9] | Yes [5] | `candidate_language` with level | Matches |
| Certifications | Yes [2] | Searchable [7] | Yes [5] | `candidate_certification` | Matches |
| Notice period | Yes, also a search filter [4] | Not found | Not found | `candidate_career_preference` | Matches Naukri |
| Current and expected salary | Yes [3][4] | Salary expectations [7] | Not found | `candidate_career_preference`, class Sensitive | Matches |
| Preferred places, relocation | Yes [4] | Willing to relocate [7] | Location preferences [10] | `candidate_preferred_city`, `is_willing_to_relocate` | Matches |
| Work authorisation | Not found | Yes [7] | As a screening question [11] | `work_authorisation_code` | Matches Monster |
| Veteran status | Not found | Yes [7] | Not found | Not stored | **Falls short, on purpose:** it is a sensitive personal fact, and nothing on the platform needs it |
| Publications, patents, awards, test scores, volunteering | "Accomplishments" [2] | Not found | Yes, separate sections [5] | Only scores (`candidate_assessment`) | **Falls short.** Could be added as one table `candidate_accomplishment` |
| Recommendations, endorsements | Not found | Not found | Yes [5] | Only ratings of gig workers | **Falls short.** Talentra is not a social network |
| Courses | Not found | Training history [8] | Yes [5] | `course_enrolment` | Matches |
| Resume versions with layout and language | Resume templates [2] | Several resumes [8] | Not found | `resume_version`, `resume_template` | Matches |
| Who viewed and downloaded the profile, and what it cost | Views are mentioned [2] | Not found | Profile views [5] | `profile_view_history`, `profile_download_history` linked to the ledger | **Exceeds:** each download is tied to its credit entry |
| Blocking single people and whole companies | Not found | Private candidates [7] | Not found | `block_list`, enforced by triggers | **Exceeds** |

## Employer and jobs

| Data element | Naukri | Monster | LinkedIn | Talentra | Result |
|---|---|---|---|---|---|
| Company name, about, address | Yes [3] | Not found | Yes [10] | `organisation`, `organisation_detail`, `organisation_location` | Matches |
| Company size, industry | Industry filter [4] | Industry search [7] | Yes [10] | `company_size_code`, `industry_id` | Matches |
| Founded, specialties, logo, followers | Logo [3] | Not found | Yes [10] | Only the year | **Falls short** |
| Company hierarchy | Not found | Not found | Showcase pages [10] | `parent_organisation_id` | Matches |
| Tax and registration check | Not found | Not found | Work email verification [10] | `organisation_identifier` with status, stored as a token | **Exceeds** |
| Job: title, place, experience, salary, skills | Yes [3] | Title, skills, place [7] | Yes [11] | `job_requirement`, `job_skill`, `job_position` | Matches |
| Must-have and preferred skills | Yes [3] | Not found | Required and preferred [11] | `job_skill.is_mandatory` | Matches |
| Workplace type (remote, hybrid) | Not found | Not found | Yes [11] | `work_type` | Matches |
| Screening questions | Yes [3] | Not found | Yes [11] | `questionnaire`, `application_answer` | Matches |
| Team that handles the answers | Up to five people [4] | Not found | Recruiter seats [11] | `organisation_user`, `licence_seat` | Matches |

## Domains that matter to this platform

| Domain | Talentra | Found at the three |
|---|---|---|
| Gig marketplace with time windows, prices, handoff and ratings | 9 tables | Not found on the pages we read |
| Consultants who source for a company, with accept or decline | `sourcing_request`, `sourcing_shortlist` | Not found |
| Campus hiring with placement officers | Role, institution, students | LinkedIn has university pages [10] |
| Wallet ledger that only grows | `wallet_ledger` | Not found |
| Device limit for each licence, enforced in the database | `user_session`, trigger | Not found |
| Every label and code in English, Hindi and Telugu | `ui_translation`, `reference_code_translation` | Not found |

**Conclusion.** Talentra matches the three platforms on the core of a profile and a job. It goes further on gigs, consultants, privacy (blocking, download trail) and money. It falls short on social proof, accomplishments, company branding and linking a skill to a position. We added notice period, salary wishes, preferred cities, certificates and company size **because of this comparison**.

## Sources

1. [Naukri: Best practices for your profile](https://www.naukri.com/blog/how-to-set-your-naukri-profile/amp/)
2. [Naukri: Time to revisit your profile](https://www.naukri.com/blog/time-to-revisit-your-profile-on-naukri/) and [How to use Naukri](https://www.naukri.com/faq/job-seeker-getting-around-naukri)
3. [Naukri: Creating jobs](https://www.naukri.com/recruit/learning-center/guides/job-posting) and [Job posting questions](https://www.naukri.com/faq/recruiter-job-posting)
4. [Naukri: Resdex guide](https://www.naukri.com/recruit/learning-center/guides/resdex)
5. [LinkedIn: Add sections to your profile](https://www.linkedin.com/help/billing/answer/1284)
6. [LinkedIn: Experience section](https://www.linkedin.com/help/learning/answer/a593695)
7. [Monster: Upload your resume](https://www.monster.com/resume/upload) and [Search for candidates](https://hiring.monster.com/employer-resources/monster-training/find-resumes/search-for-candidates-in-searchmonster)
8. [Monster: Privacy notice](http://mycareerfinders.com/privacy-notice.html) (copy on another site) and [How to create a profile on Monster](https://eliteproresume.com/resources/how-to-create-a-resume-profile-and-look-for-jobs-on-monster/)
9. [foundit Gulf: Privacy statement](https://www.founditgulf.com/info/privacy)
10. [LinkedIn: Complete your Page](https://www.linkedin.com/help/linkedin/answer/111872), [Pages for members](https://www.linkedin.com/help/learning/answer/a550270), [SHRM on LinkedIn company pages](https://www.shrm.org/mena/topics-tools/news/talent-acquisition/practical-guide-to-making-recruiting-efforts-visible-linkedin) and [Michigan State University on "Open to work"](https://www.careers.egr.msu.edu/_files/ugd/bc0367_5a8094c2a34b479f8d5ff5a217fffde3.pdf)
11. [LinkedIn: Post a job](https://www.linkedin.com/help/learning/answer/a415043), [Screening questions](https://www.linkedin.com/help/linkedin/answer/a519651) and [Jobs features](https://business.linkedin.com/in/en/hire/post-jobs/jobs-features)
12. [Staffing Industry Analysts, 29 July 2025](https://www.staffingindustry.com/news/global-daily-news/court-approves-sales-of-careerbuilder-monster-businesses)
