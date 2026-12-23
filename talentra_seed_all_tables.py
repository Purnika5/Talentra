#!/usr/bin/env python3
"""Talentra hackathon seed generator for ALL 98 tables (MySQL 8.0.16+).

This replaces talentra_full_dataset_generator.py, which filled only 5 core tables.

Laptop-scale volumes at --scale 1.0 (docket section 6 and backlogs B60-B64):
  1,000,000 candidate profiles (with duplicates and multilingual names)
    100,000 job requirements
  5,000,000 job applications across the full status pipeline
plus every other module: identity, organisations, profile detail, pipeline history,
sourcing, gig marketplace, licences/devices/sessions, subscriptions, payments, wallet
ledger, downloads/views, notifications, community, support, integrations, analytics.

Safety design (same as the original generator):
  * Foreign-key checks must be ON; rows are inserted parent-first.
  * Every bulk table uses deterministic explicit IDs 1..N, so a stopped run can be
    continued with --resume. Each batch is one transaction.
  * Nothing is ever UPDATEd or DELETEd. The script needs only SELECT and INSERT.
  * Master/reference tables are only filled when they are completely empty. If a
    master table already has rows, those rows are used as they are.
  * --preflight-only checks connection, schema and plan without inserting anything.
  * --verify prints row counts and integrity checks without inserting anything.

Password: set the environment variable TALENTRA_DB_PASSWORD, or type it at the
hidden prompt.
"""
from __future__ import annotations

import argparse
import bisect
import getpass
import hashlib
import json
import os
import random
import sys
import time
from datetime import date, datetime, timedelta

try:
    import mysql.connector
except ImportError:
    print("Missing dependency. Install it with:  python -m pip install mysql-connector-python")
    sys.exit(1)

SCRIPT_VERSION = "2.0"
REF_NOW = datetime(2026, 12, 1, 0, 0, 0)        # fixed "today" so data is reproducible
D2019 = datetime(2019, 1, 1)

ALL_TABLES = """country state city language skill qualification industry job_role employment_type work_type
ui_translation user_account credential access_role permission user_role role_permission consent_record
audit_event system_error_log organisation organisation_identifier organisation_location organisation_user
recruiter_mapping identity_verification candidate_profile candidate_contact candidate_education
candidate_experience candidate_skill candidate_language candidate_project resume_template resume_version
assessment candidate_assessment course_enrolment job_requirement job_skill job_position questionnaire
questionnaire_question job_application application_status_history interview job_offer employer_shortlist
candidate_job_activity block_list sourcing_request sourcing_shortlist outreach_batch outreach_recipient
gig_worker_profile gig_service gig_availability gig_request gig_application gig_assignment
gig_earning_reconciliation gig_worker_list gig_rating subscription_plan plan_entitlement subscription_licence
licence_seat registered_device user_session login_attempt subscription_period payment_order invoice
payment_refund wallet wallet_ledger credit_consumption profile_download_history profile_view_history
user_preference job_alert_preference notification notification_delivery community_post community_reaction
support_ticket faq referral_event external_event external_reference company_data_reference
social_share_event dim_date dim_job dim_organisation dim_candidate fact_application fact_gig""".split()

# ----------------------------------------------------------------------------------
# Deterministic helpers
# ----------------------------------------------------------------------------------
MASK = 0xFFFFFFFF


def hx(i: int, salt: int = 0) -> int:
    """Stateless 32-bit hash: the same (i, salt) always gives the same value."""
    x = (i * 0x9E3779B1 + (salt + 1) * 0x85EBCA77) & MASK
    x ^= x >> 16
    x = (x * 0x7FEB352D) & MASK
    x ^= x >> 15
    x = (x * 0x846CA68B) & MASK
    x ^= x >> 16
    return x


def unit(i: int, salt: int = 0) -> float:
    return hx(i, salt) / 4294967296.0


def pick(seq, i: int, salt: int = 0):
    return seq[hx(i, salt) % len(seq)]


class Weighted:
    def __init__(self, pairs):
        self.items = [p[0] for p in pairs]
        self.cum = []
        tot = 0
        for _, w in pairs:
            tot += w
            self.cum.append(tot)
        self.total = tot

    def __call__(self, i: int, salt: int = 0):
        return self.items[bisect.bisect_right(self.cum, hx(i, salt) % self.total)]


_WCACHE = {}


def wp(pairs):
    """Cached Weighted built from a literal list of (item, weight) pairs."""
    key = tuple(pairs)
    w = _WCACHE.get(key)
    if w is None:
        w = _WCACHE[key] = Weighted(pairs)
    return w


class Pattern:
    """Child rows per parent follow a repeating list of counts, so the id of any
    child row maps back to (parent, k) arithmetically. This is what makes resume safe."""

    def __init__(self, counts):
        self.counts = list(counts)
        self.L = len(self.counts)
        self.P = [0]
        for c in self.counts:
            self.P.append(self.P[-1] + c)
        self.T = self.P[-1]

    def total(self, n: int) -> int:
        q, r = divmod(n, self.L)
        return q * self.T + self.P[r]

    def first_id(self, parent: int) -> int:
        return self.total(parent - 1) + 1

    def count_of(self, parent: int) -> int:
        return self.counts[(parent - 1) % self.L]

    def locate(self, row_id: int):
        cyc, r = divmod(row_id - 1, self.T)
        idx = bisect.bisect_right(self.P, r) - 1
        return cyc * self.L + idx + 1, r - self.P[idx]


def days(n) -> timedelta:
    return timedelta(days=n)


def dt_between(i, salt, start: datetime, end: datetime) -> datetime:
    span = int((end - start).total_seconds())
    return start + timedelta(seconds=hx(i, salt) % max(1, span))


def date_key(d) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def token(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()


def ipv4(i, salt=0) -> bytes:
    x = hx(i, salt)
    return bytes([10 + (x & 0x3F), (x >> 8) & 0xFF, (x >> 16) & 0xFF, 1 + ((x >> 24) % 254)])


def slugify(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


# ----------------------------------------------------------------------------------
# Reference data used to seed EMPTY master tables and to write realistic text
# ----------------------------------------------------------------------------------
FIRST = [("Aarav", "आरव", "ఆరవ్"), ("Aditya", "आदित्य", "ఆదిత్య"), ("Ananya", "अनन्या", "అనన్య"),
         ("Arjun", "अर्जुन", "అర్జున్"), ("Diya", "दिया", "దియా"), ("Ishaan", "ईशान", "ఈశాన్"),
         ("Kavya", "काव्या", "కావ్య"), ("Meera", "मीरा", "మీరా"), ("Neha", "नेहा", "నేహా"),
         ("Rahul", "राहुल", "రాహుల్"), ("Riya", "रिया", "రియా"), ("Sai", "साई", "సాయి"),
         ("Sanjay", "संजय", "సంజయ్"), ("Tara", "तारा", "తార"), ("Vihaan", "विहान", "విహాన్"),
         ("Priya", "प्रिया", "ప్రియ"), ("Kiran", "किरण", "కిరణ్"), ("Nikhil", "निखिल", "నిఖిల్"),
         ("Lakshmi", "लक्ष्मी", "లక్ష్మి"), ("Venkat", "वेंकट", "వెంకట్"), ("Sita", "सीता", "సీత"),
         ("Ravi", "रवि", "రవి"), ("Pooja", "पूजा", "పూజ"), ("Suresh", "सुरेश", "సురేష్"),
         ("Anjali", "अंजलि", "అంజలి"), ("Mohan", "मोहन", "మోహన్"), ("Divya", "दिव्या", "దివ్య"),
         ("Harsha", "हर्ष", "హర్ష"), ("Swathi", "स्वाति", "స్వాతి"), ("Rohit", "रोहित", "రోహిత్"),
         ("Purnima", "पूर्णिमा", "పూర్ణిమ"), ("Gopal", "गोपाल", "గోపాల్")]
LAST = [("Sharma", "शर्मा", "శర్మ"), ("Reddy", "रेड्डी", "రెడ్డి"), ("Kumar", "कुमार", "కుమార్"),
        ("Patel", "पटेल", "పటేల్"), ("Gupta", "गुप्ता", "గుప్తా"), ("Rao", "राव", "రావు"),
        ("Iyer", "अय्यर", "అయ్యర్"), ("Nair", "नायर", "నాయర్"), ("Singh", "सिंह", "సింగ్"),
        ("Das", "दास", "దాస్"), ("Verma", "वर्मा", "వర్మ"), ("Mishra", "मिश्रा", "మిశ్రా"),
        ("Naidu", "नायडू", "నాయుడు"), ("Menon", "मेनन", "మీనన్"), ("Joshi", "जोशी", "జోషి"),
        ("Khan", "ख़ान", "ఖాన్"), ("Chowdary", "चौधरी", "చౌదరి"), ("Pillai", "पिल्लै", "పిళ్ళై"),
        ("Bose", "बोस", "బోస్"), ("Yadav", "यादव", "యాదవ్")]
GLOBAL_NAMES = [("John", "Smith"), ("Maria", "Garcia"), ("Wei", "Chen"), ("Fatima", "Ali"),
                ("Olga", "Ivanova"), ("Kenji", "Sato"), ("Amara", "Okafor"), ("Lucas", "Silva"),
                ("Emma", "Brown"), ("Noah", "Müller"), ("Zoë", "Dubois"), ("Søren", "Larsen")]

GEO = {  # country_code -> [(state_code, state_name, [(city, lat, lon, weight)])]
    "IN": [("TG", "Telangana", [("Hyderabad", 17.3850, 78.4867, 14), ("Warangal", 17.9689, 79.5941, 2), ("Karimnagar", 18.4386, 79.1288, 1)]),
           ("AP", "Andhra Pradesh", [("Visakhapatnam", 17.6868, 83.2185, 4), ("Vijayawada", 16.5062, 80.6480, 3), ("Guntur", 16.3067, 80.4365, 2), ("Tirupati", 13.6288, 79.4192, 2)]),
           ("KA", "Karnataka", [("Bengaluru", 12.9716, 77.5946, 16), ("Mysuru", 12.2958, 76.6394, 2), ("Mangaluru", 12.9141, 74.8560, 1)]),
           ("TN", "Tamil Nadu", [("Chennai", 13.0827, 80.2707, 10), ("Coimbatore", 11.0168, 76.9558, 3), ("Madurai", 9.9252, 78.1198, 2)]),
           ("MH", "Maharashtra", [("Mumbai", 19.0760, 72.8777, 10), ("Pune", 18.5204, 73.8567, 9), ("Nagpur", 21.1458, 79.0882, 2)]),
           ("DL", "Delhi", [("New Delhi", 28.6139, 77.2090, 8)]),
           ("UP", "Uttar Pradesh", [("Noida", 28.5355, 77.3910, 5), ("Lucknow", 26.8467, 80.9462, 2)]),
           ("HR", "Haryana", [("Gurugram", 28.4595, 77.0266, 6)]),
           ("WB", "West Bengal", [("Kolkata", 22.5726, 88.3639, 4)]),
           ("GJ", "Gujarat", [("Ahmedabad", 23.0225, 72.5714, 3), ("Surat", 21.1702, 72.8311, 1)]),
           ("KL", "Kerala", [("Kochi", 9.9312, 76.2673, 3), ("Thiruvananthapuram", 8.5241, 76.9366, 2)]),
           ("RJ", "Rajasthan", [("Jaipur", 26.9124, 75.7873, 2)])],
    "US": [("CA", "California", [("San Francisco", 37.7749, -122.4194, 1)]),
           ("NY", "New York", [("New York", 40.7128, -74.0060, 1)]),
           ("TX", "Texas", [("Austin", 30.2672, -97.7431, 1)])],
    "GB": [("ENG", "England", [("London", 51.5074, -0.1278, 1), ("Manchester", 53.4808, -2.2426, 1)])],
}
CURRENCY = {"IN": "INR", "US": "USD", "GB": "GBP"}

SKILLS = ["Python", "Java", "JavaScript", "TypeScript", "SQL", "MySQL", "PostgreSQL", "MongoDB", "React",
          "Angular", "Node.js", "Spring Boot", "Django", "Flask", "AWS", "Azure", "Google Cloud", "Docker",
          "Kubernetes", "Terraform", "Linux", "Git", "CI/CD", "Selenium", "Manual Testing", "Power BI",
          "Tableau", "Excel", "Machine Learning", "Deep Learning", "NLP", "Data Visualization", "Spark",
          "Hadoop", "Kafka", "C++", "C#", ".NET", "Go", "Kotlin", "Swift", "Flutter", "Android", "iOS",
          "HTML", "CSS", "Figma", "UI Design", "Communication", "Team Leadership", "Project Management",
          "Agile", "Scrum", "Accounting", "Tally", "GST Compliance", "Sales", "Negotiation",
          "Customer Service", "Recruitment", "Payroll", "Digital Marketing", "SEO", "Content Writing",
          "Forklift Operation", "Warehouse Management", "Electrical Wiring", "Welding", "AutoCAD",
          "Driving (LMV)", "Telugu", "Hindi"]
QUALIFICATIONS = [("Secondary School Certificate (10th)", "secondary"), ("Intermediate / Higher Secondary (12th)", "higher_secondary"),
                  ("ITI Certificate", "vocational"), ("Diploma in Engineering", "diploma"), ("B.Tech / B.E.", "bachelor"),
                  ("B.Sc", "bachelor"), ("B.Com", "bachelor"), ("BCA", "bachelor"), ("BBA", "bachelor"), ("B.A.", "bachelor"),
                  ("M.Tech / M.E.", "master"), ("M.Sc", "master"), ("MCA", "master"), ("MBA", "master"), ("M.Com", "master"),
                  ("Ph.D.", "doctorate"), ("Chartered Accountant", "professional")]
INDUSTRIES = ["Information Technology", "IT Services and Consulting", "Banking and Financial Services", "Insurance",
              "Healthcare", "Pharmaceuticals", "Manufacturing", "Automotive", "Retail", "E-commerce", "Logistics",
              "Telecommunications", "Education", "Hospitality", "Construction", "Energy", "Media and Entertainment",
              "Government and Public Sector", "Staffing and Recruitment", "Agriculture"]
ROLE_SKILLS = {
    "Software Engineer": ["Java", "Python", "SQL", "Git", "Agile", "Linux"],
    "Python Developer": ["Python", "Django", "Flask", "SQL", "Git", "Docker"],
    "Java Developer": ["Java", "Spring Boot", "SQL", "MySQL", "Git", "Kafka"],
    "Frontend Developer": ["JavaScript", "TypeScript", "React", "Angular", "HTML", "CSS"],
    "Backend Developer": ["Node.js", "Java", "Go", "PostgreSQL", "MongoDB", "Docker"],
    "Full Stack Developer": ["JavaScript", "React", "Node.js", "SQL", "Git", "AWS"],
    "Mobile App Developer": ["Kotlin", "Swift", "Flutter", "Android", "iOS", "Git"],
    "Data Analyst": ["SQL", "Excel", "Power BI", "Tableau", "Python", "Data Visualization"],
    "Data Engineer": ["Python", "Spark", "Kafka", "SQL", "Hadoop", "AWS"],
    "Data Scientist": ["Python", "Machine Learning", "Deep Learning", "NLP", "SQL", "Spark"],
    "ML Engineer": ["Python", "Machine Learning", "Deep Learning", "Docker", "Kubernetes", "Google Cloud"],
    "DevOps Engineer": ["Docker", "Kubernetes", "Terraform", "AWS", "CI/CD", "Linux"],
    "Cloud Engineer": ["AWS", "Azure", "Google Cloud", "Terraform", "Linux", "Docker"],
    "QA Engineer": ["Selenium", "Manual Testing", "Java", "Python", "Agile", "SQL"],
    "UI/UX Designer": ["Figma", "UI Design", "HTML", "CSS", "Communication"],
    "Database Administrator": ["MySQL", "PostgreSQL", "SQL", "Linux", "AWS"],
    ".NET Developer": ["C#", ".NET", "SQL", "Azure", "Git"],
    "Project Manager": ["Project Management", "Agile", "Scrum", "Communication", "Team Leadership"],
    "Business Analyst": ["SQL", "Excel", "Communication", "Agile", "Power BI"],
    "Accountant": ["Accounting", "Tally", "GST Compliance", "Excel"],
    "Sales Executive": ["Sales", "Negotiation", "Communication", "Customer Service"],
    "Customer Support Associate": ["Customer Service", "Communication", "Excel", "Telugu", "Hindi"],
    "HR Recruiter": ["Recruitment", "Communication", "Payroll", "Excel"],
    "Digital Marketing Specialist": ["Digital Marketing", "SEO", "Content Writing", "Communication"],
    "Content Writer": ["Content Writing", "SEO", "Communication"],
    "Warehouse Associate": ["Warehouse Management", "Forklift Operation", "Excel"],
    "Electrician": ["Electrical Wiring", "AutoCAD"],
    "Welder": ["Welding", "AutoCAD"],
    "Delivery Driver": ["Driving (LMV)", "Customer Service", "Telugu", "Hindi"],
    "Mechanical Design Engineer": ["AutoCAD", "Project Management", "Communication"],
    "Graduate Engineer Trainee": ["Python", "Java", "SQL", "Communication"],
    "Apprentice Technician": ["Electrical Wiring", "Welding", "Communication"],
}
JOB_ROLES = list(ROLE_SKILLS.keys())
ROLE_PAY = {"Warehouse Associate": 0.45, "Electrician": 0.5, "Welder": 0.5, "Delivery Driver": 0.45, "Apprentice Technician": 0.35,
            "Customer Support Associate": 0.55, "Graduate Engineer Trainee": 0.6, "Content Writer": 0.6, "Sales Executive": 0.7,
            "Accountant": 0.8, "HR Recruiter": 0.75, "Data Scientist": 1.6, "ML Engineer": 1.7, "Cloud Engineer": 1.4,
            "DevOps Engineer": 1.4, "Project Manager": 1.6, "Data Engineer": 1.5}
EMPLOYMENT_TYPES = [("full_time", "Full Time", 1), ("contract", "Contract", 2), ("part_time", "Part Time", 3),
                    ("apprentice", "Apprentice", 4), ("internship", "Internship", 5), ("gig", "Gig", 6)]
WORK_TYPES = [("onsite", "On-site", 1), ("hybrid", "Hybrid", 2), ("remote", "Remote", 3)]
LANGUAGES = [("en", "English", 1), ("te", "Telugu", 2), ("hi", "Hindi", 3), ("ta", "Tamil", 4), ("kn", "Kannada", 5)]
ACCESS_ROLES = [("super_admin", "Super Admin"), ("admin", "Admin"), ("account_admin", "Account Admin"),
                ("guest", "Guest"), ("candidate", "Candidate"), ("employer", "Employer"), ("recruiter", "Recruiter"),
                ("consultant", "Consultant"), ("placement_officer", "Placement Officer")]
PERMISSIONS = [("job.search", "Search published jobs"), ("job.apply", "Apply to a job"),
               ("profile.edit_own", "Edit own candidate profile"), ("resume.create", "Create resume versions"),
               ("job.post", "Post job requirements for own organisation"), ("job.edit_own_org", "Edit job requirements of own organisation"),
               ("candidate.search", "Search visible candidate profiles"), ("candidate.contact", "Contact candidates"),
               ("candidate.download_profile", "Download a candidate profile (consumes credits)"),
               ("candidate.register_on_behalf", "Register a candidate on their behalf"),
               ("outreach.bulk_send", "Send bulk outreach"), ("sourcing.request", "Request to source for a consultant-open job"),
               ("sourcing.respond", "Accept or decline sourcing requests"), ("wallet.recharge", "Recharge wallet"),
               ("org.manage_users", "Manage organisation users and seats"), ("org.verify", "Verify organisations"),
               ("user.block", "Block users or organisations"), ("audit.read", "Read the audit trail"),
               ("admin.manage_master_data", "Manage master and reference data"), ("support.manage", "Manage support tickets"),
               ("campus.manage_drives", "Manage campus drives and student lists"), ("gig.post", "Post gig requests"),
               ("gig.apply", "Apply to gig requests"), ("community.post", "Create community posts")]
ROLE_PERMS = {
    "super_admin": [p[0] for p in PERMISSIONS],
    "admin": ["org.verify", "user.block", "audit.read", "admin.manage_master_data", "support.manage", "job.search", "candidate.search"],
    "account_admin": ["org.manage_users", "wallet.recharge", "job.post", "job.edit_own_org", "candidate.search", "sourcing.respond"],
    "guest": ["job.search"],
    "candidate": ["job.search", "job.apply", "profile.edit_own", "resume.create", "gig.apply", "community.post", "user.block"],
    "employer": ["job.post", "job.edit_own_org", "candidate.search", "candidate.contact", "candidate.download_profile",
                 "outreach.bulk_send", "sourcing.respond", "wallet.recharge", "gig.post"],
    "recruiter": ["job.post", "job.edit_own_org", "candidate.search", "candidate.contact", "candidate.download_profile",
                  "outreach.bulk_send", "gig.post"],   # deliberately NO candidate.register_on_behalf
    "consultant": ["job.search", "sourcing.request", "candidate.search", "candidate.contact", "candidate.download_profile", "wallet.recharge"],
    "placement_officer": ["campus.manage_drives", "job.search", "candidate.contact", "community.post"],
}
UI_TEXT = {  # key -> {language_code: text}
    "nav.home": {"en": "Home", "hi": "होम", "te": "హోమ్"},
    "nav.jobs": {"en": "Jobs", "hi": "नौकरियाँ", "te": "ఉద్యోగాలు"},
    "nav.profile": {"en": "My Profile", "hi": "मेरी प्रोफ़ाइल", "te": "నా ప్రొఫైల్"},
    "nav.applications": {"en": "My Applications", "hi": "मेरे आवेदन", "te": "నా దరఖాస్తులు"},
    "nav.messages": {"en": "Messages", "hi": "संदेश", "te": "సందేశాలు"},
    "nav.wallet": {"en": "Wallet", "hi": "वॉलेट", "te": "వాలెట్"},
    "nav.support": {"en": "Help and Support", "hi": "सहायता", "te": "సహాయం"},
    "action.apply": {"en": "Apply now", "hi": "अभी आवेदन करें", "te": "ఇప్పుడే దరఖాస్తు చేయండి"},
    "action.save_job": {"en": "Save job", "hi": "नौकरी सहेजें", "te": "ఉద్యోగాన్ని సేవ్ చేయండి"},
    "action.search": {"en": "Search", "hi": "खोजें", "te": "వెతకండి"},
    "action.login": {"en": "Log in", "hi": "लॉग इन करें", "te": "లాగిన్ అవ్వండి"},
    "action.logout": {"en": "Log out", "hi": "लॉग आउट करें", "te": "లాగౌట్ అవ్వండి"},
    "action.register": {"en": "Register", "hi": "पंजीकरण करें", "te": "నమోదు చేసుకోండి"},
    "label.email": {"en": "Email address", "hi": "ईमेल पता", "te": "ఇమెయిల్ చిరునామా"},
    "label.phone": {"en": "Phone number", "hi": "फ़ोन नंबर", "te": "ఫోన్ నంబర్"},
    "label.city": {"en": "City", "hi": "शहर", "te": "నగరం"},
    "label.skills": {"en": "Skills", "hi": "कौशल", "te": "నైపుణ్యాలు"},
    "label.experience": {"en": "Experience", "hi": "अनुभव", "te": "అనుభవం"},
    "label.salary": {"en": "Salary", "hi": "वेतन", "te": "జీతం"},
    "status.applied": {"en": "Applied", "hi": "आवेदन किया", "te": "దరఖాస్తు చేశారు"},
    "status.shortlisted": {"en": "Shortlisted", "hi": "शॉर्टलिस्ट किया गया", "te": "షార్ట్‌లిస్ట్ చేయబడింది"},
    "status.interview": {"en": "Interview", "hi": "साक्षात्कार", "te": "ఇంటర్వ్యూ"},
    "status.offered": {"en": "Offered", "hi": "प्रस्ताव दिया गया", "te": "ఆఫర్ ఇవ్వబడింది"},
    "status.joined": {"en": "Joined", "hi": "कार्यभार ग्रहण किया", "te": "చేరారు"},
    "status.rejected": {"en": "Not selected", "hi": "चयनित नहीं", "te": "ఎంపిక కాలేదు"},
    "msg.welcome": {"en": "Welcome to Talentra", "hi": "टैलेंट्रा में आपका स्वागत है", "te": "టాలెంట్రాకు స్వాగతం"},
    "msg.profile_incomplete": {"en": "Complete your profile to get better job matches",
                               "hi": "बेहतर नौकरी मिलान के लिए अपनी प्रोफ़ाइल पूरी करें",
                               "te": "మెరుగైన ఉద్యోగ సరిపోలికల కోసం మీ ప్రొఫైల్‌ను పూర్తి చేయండి"},
}
FAQS = [
    ("account", "How do I reset my password?", "Use the Forgot password link on the login page. A reset link is sent to your registered email address."),
    ("account", "How many devices can I use at the same time?", "The number of devices depends on your licence. When the limit is reached, end a session on another device first."),
    ("jobs", "How do I track my applications?", "Open My Applications to see each application's current status and history."),
    ("jobs", "Can I withdraw an application?", "Yes. Open the application and choose Withdraw. The employer is notified."),
    ("privacy", "How do I block an employer or recruiter?", "Open their profile and choose Block. Blocked parties can no longer see your profile."),
    ("privacy", "How do I delete my account?", "Go to Settings, Privacy, Delete account. Data is removed according to the retention policy."),
    ("wallet", "How are credits consumed?", "Credits are deducted for job postings, profile downloads and bulk outreach. Every deduction appears in the wallet ledger."),
    ("wallet", "How do refunds work?", "Refunds are issued to the original payment method and recorded as a new ledger entry."),
    ("gig", "How do gig payments work?", "Gig fulfilment and payment happen in the partner fulfilment system. Talentra shows the reconciled earnings."),
    ("employer", "How is my company verified?", "Upload your registration and tax identifiers. Verification is completed by the registration service."),
]
FAQ_HI = [("account", "मैं अपना पासवर्ड कैसे रीसेट करूँ?", "लॉगिन पेज पर पासवर्ड भूल गए लिंक का उपयोग करें।"),
          ("jobs", "मैं अपने आवेदनों को कैसे ट्रैक करूँ?", "मेरे आवेदन खोलें और हर आवेदन की स्थिति देखें।")]
FAQ_TE = [("account", "నా పాస్‌వర్డ్‌ను ఎలా రీసెట్ చేయాలి?", "లాగిన్ పేజీలో పాస్‌వర్డ్ మర్చిపోయారా లింక్‌ను ఉపయోగించండి."),
          ("jobs", "నా దరఖాస్తులను ఎలా ట్రాక్ చేయాలి?", "నా దరఖాస్తులు తెరిచి ప్రతి దరఖాస్తు స్థితిని చూడండి.")]
RESUME_TEMPLATES = [("Classic Professional", "classic"), ("Modern Two Column", "modern_two_col"), ("Fresher Campus", "fresher"),
                    ("Technical Detailed", "technical"), ("Skilled Trades", "trades")]
ASSESSMENTS = [("Python Fundamentals", "Talentra Assess"), ("Java Fundamentals", "Talentra Assess"), ("SQL Proficiency", "Talentra Assess"),
               ("Aptitude and Reasoning", "Talentra Assess"), ("English Communication", "Talentra Assess"),
               ("Data Analysis with Excel", "SkillCheck"), ("Cloud Basics", "SkillCheck"), ("Customer Service Simulation", "SkillCheck"),
               ("Self-assessment: Career Interests", "Talentra Self"), ("Self-assessment: Work Style", "Talentra Self")]
PLANS = [("FREE", "Free Starter", "monthly", 0, {"max_users": "1", "max_devices_per_user": "1", "job_postings_per_month": "1", "profile_downloads_per_month": "0"}),
         ("BASIC_M", "Basic Monthly", "monthly", 2999, {"max_users": "3", "max_devices_per_user": "2", "job_postings_per_month": "10", "profile_downloads_per_month": "50"}),
         ("PRO_Y", "Professional Annual", "annual", 49999, {"max_users": "10", "max_devices_per_user": "2", "job_postings_per_month": "100", "profile_downloads_per_month": "1000"}),
         ("ENT_Y", "Enterprise Annual", "annual", 199999, {"max_users": "100", "max_devices_per_user": "3", "job_postings_per_month": "unlimited", "profile_downloads_per_month": "10000"}),
         ("CONSULT_M", "Consultant Monthly", "monthly", 1999, {"max_users": "1", "max_devices_per_user": "2", "job_postings_per_month": "0", "profile_downloads_per_month": "200"})]

ORG_A = ["Northstar", "BluePeak", "Vertex", "BrightPath", "Cedar", "Nimbus", "Orion", "Silverline", "Aster", "Summit",
         "Lotus", "Indus", "Godavari", "Krishna", "Deccan", "Kaveri", "Saffron", "Peacock", "Banyan", "Monsoon",
         "Coral", "Granite", "Harbor", "Quantum", "Pinnacle"]
ORG_B = ["Technologies", "Systems", "Digital", "Solutions", "Labs", "Works", "Software", "Infotech", "Analytics",
         "Logistics", "Retail", "Healthcare", "Finance", "Manufacturing", "Foods", "Motors", "Consulting", "Staffing"]
LEGAL = ["Pvt Ltd", "Ltd", "LLP", "Pvt Ltd", "Inc"]
INSTITUTIONS = ["Institute of Technology", "College of Engineering", "University", "Polytechnic", "Degree College"]
EMPLOYERS_PAST = ["Infosys-like Services", "Metro Retail", "City Hospital", "Sunrise Logistics", "Apex Bank", "Local Startup",
                  "Govt. Department", "Family Business", "Freelance", "Prime Manufacturing", "TeleConnect", "EduSpark"]
SENIORITY = ["", "", "Junior ", "Senior ", "Lead ", "Associate "]
COLLEGES = ["Osmania University", "JNTU Hyderabad", "Andhra University", "Anna University", "VIT Vellore",
            "IIIT Hyderabad", "BITS Pilani", "University of Mumbai", "Delhi University", "Govt. ITI Warangal",
            "SRM Institute", "Amity University", "Pune University", "NIT Warangal", "Christ University"]
FIELDS = ["Computer Science", "Electronics", "Mechanical", "Civil", "Commerce", "Mathematics", "Physics",
          "Business Administration", "Information Technology", "Electrical", "Statistics", "English"]

# Application pipeline: 100-slot cycle so every status share is exact and history rows
# per application are arithmetic. Paths list the statuses the application passed through.
APP_STATUS_WEIGHTS = [("applied", 33), ("screening", 12), ("shortlisted", 12), ("interview", 10), ("offered", 4),
                      ("joined", 4), ("rejected", 20), ("withdrawn", 5)]
APP_PATH = {"applied": ["applied"], "screening": ["applied", "screening"],
            "shortlisted": ["applied", "screening", "shortlisted"],
            "interview": ["applied", "screening", "shortlisted", "interview"],
            "offered": ["applied", "screening", "shortlisted", "interview", "offered"],
            "joined": ["applied", "screening", "shortlisted", "interview", "offered", "joined"],
            "rejected": ["applied", "screening", "rejected"], "withdrawn": ["applied", "withdrawn"]}
APP_CYCLE = [s for s, w in APP_STATUS_WEIGHTS for _ in range(w)]
random.Random(20261218).shuffle(APP_CYCLE)
JOB_STATUS20 = ["open"] * 12 + ["closed"] * 3 + ["filled"] * 2 + ["on_hold"] * 2
random.Random(7).shuffle(JOB_STATUS20)
JOB_STATUS20.append("draft")                      # job id multiple of 20 -> draft
CONS_OPEN20 = [i % 3 == 2 for i in range(19)] + [False]   # 6 of 20 jobs open to consultants
SOURCING_CYCLE10 = ["accepted"] * 6 + ["declined"] * 2 + ["requested", "expired"]


# ----------------------------------------------------------------------------------
# Table specification and the generic insert loop
# ----------------------------------------------------------------------------------
class Spec:
    def __init__(self, name, columns, segments, pk="id"):
        self.name, self.columns, self.segments, self.pk = name, columns, segments, pk
        self.total = sum(c for c, _ in segments)
        self.offsets = []
        o = 0
        for c, _ in segments:
            self.offsets.append(o)
            o += c

    def row(self, rid):
        for (cnt, fn), off in zip(self.segments, self.offsets):
            if rid <= off + cnt:
                return fn(rid - off, rid)
        raise ValueError(rid)

    def sql(self):
        cols = [self.pk] + self.columns
        return "INSERT INTO `%s` (%s) VALUES (%s)" % (self.name, ",".join("`%s`" % c for c in cols), ",".join(["%s"] * len(cols)))


class Plan:
    """All volumes and ID layouts for one --scale value."""

    def __init__(self, scale: float):
        s = scale
        self.C = max(200, int(round(1_000_000 * s)))          # candidates
        self.O = max(20, int(round(10_000 * s)))              # employer organisations
        self.I = max(2, self.C // 2000)                       # institutions (placement officers)
        self.J = max(100, int(round(100_000 * s)))            # job requirements
        self.R = 3 * self.O                                   # recruiters: 3 per employer org (first = employer admin)
        self.K = max(5, self.C // 200)                        # consultants
        self.GW = max(20, self.C // 20)                       # gig workers (= gig requests)
        self.P = max(2, self.C // 1000)                       # placement officers
        self.AD = 20                                          # 2 super admins + 18 admins
        self.RECR0 = self.C
        self.CONS0 = self.RECR0 + self.R
        self.GIG0 = self.CONS0 + self.K
        self.TPO0 = self.GIG0 + self.GW
        self.ADM0 = self.TPO0 + self.P
        self.U = self.ADM0 + self.AD
        self.W = self.R + self.K                              # wallets
        self.OB = 5 * self.O                                  # outreach batches


def connect(args, password):
    conn = mysql.connector.connect(host=args.host, port=args.port, user=args.user, password=password,
                                   database=args.database, autocommit=False, charset="utf8mb4",
                                   collation="utf8mb4_0900_ai_ci")
    cur = conn.cursor()
    cur.execute("SET time_zone = '+00:00'")
    return conn, cur


def table_count(cur, table, pk="id"):
    cur.execute(f"SELECT COUNT(*), COALESCE(MAX(`{pk}`),0) FROM `{table}`")
    c, m = cur.fetchone()
    return int(c), int(m)


# ----------------------------------------------------------------------------------
# Master data: seed only when EMPTY, otherwise read what is there
# ----------------------------------------------------------------------------------
def master_status(cur):
    st = {}
    for t in ["country", "state", "city", "language", "skill", "qualification", "industry", "job_role", "employment_type",
              "work_type", "ui_translation", "access_role", "permission", "role_permission", "resume_template", "assessment",
              "subscription_plan", "plan_entitlement", "faq", "dim_date"]:
        cur.execute(f"SELECT COUNT(*) FROM `{t}`")
        st[t] = cur.fetchone()[0]
    return st


def seed_master(cur, conn, log):
    """Insert seed rows into master tables that are completely empty. Never touches non-empty tables."""
    def empty(t):
        cur.execute(f"SELECT COUNT(*) FROM `{t}`")
        return cur.fetchone()[0] == 0

    def ins(t, cols, rows):
        if rows:
            cur.executemany("INSERT INTO `%s` (%s) VALUES (%s)" % (t, ",".join(cols), ",".join(["%s"] * len(cols))), rows)
            conn.commit()
            log(f"  seeded {t}: {len(rows)} rows")

    if empty("country"):
        ins("country", ["country_code", "name", "phone_code"], [("IN", "India", "+91"), ("US", "United States", "+1"), ("GB", "United Kingdom", "+44")])
    if empty("language"):
        ins("language", ["language_code", "language_name", "sort_order"], LANGUAGES)
    if empty("state"):
        cur.execute("SELECT id, country_code FROM country")
        cmap = {code: i for i, code in cur.fetchall()}
        ins("state", ["country_id", "state_code", "name"],
            [(cmap[cc], sc, sn) for cc, states in GEO.items() if cc in cmap for sc, sn, _ in states])
    if empty("city"):
        cur.execute("SELECT s.id, co.country_code, s.state_code FROM state s JOIN country co ON co.id=s.country_id")
        smap = {(cc, sc): i for i, cc, sc in cur.fetchall()}
        rows = []
        for cc, states in GEO.items():
            for sc, _, cities in states:
                if (cc, sc) in smap:
                    for name, lat, lon, _w in cities:
                        rows.append((smap[(cc, sc)], name, lat, lon, f"geo:{lat:.4f},{lon:.4f} (source: synthetic seed)"))
        ins("city", ["state_id", "name", "latitude", "longitude", "place_reference"], rows)
    if empty("skill"):
        ins("skill", ["skill_name"], [(s,) for s in SKILLS])
    if empty("qualification"):
        ins("qualification", ["qualification_name", "level_code"], QUALIFICATIONS)
    if empty("industry"):
        ins("industry", ["industry_name"], [(s,) for s in INDUSTRIES])
    if empty("job_role"):
        ins("job_role", ["role_name"], [(s,) for s in JOB_ROLES])
    if empty("employment_type"):
        ins("employment_type", ["code", "display_name", "sort_order"], EMPLOYMENT_TYPES)
    if empty("work_type"):
        ins("work_type", ["code", "display_name", "sort_order"], WORK_TYPES)
    if empty("access_role"):
        ins("access_role", ["role_code", "role_name"], ACCESS_ROLES)
    if empty("permission"):
        ins("permission", ["permission_code", "description"], PERMISSIONS)
    if empty("role_permission"):
        cur.execute("SELECT id, role_code FROM access_role")
        rmap = {c: i for i, c in cur.fetchall()}
        cur.execute("SELECT id, permission_code FROM permission")
        pmap = {c: i for i, c in cur.fetchall()}
        ins("role_permission", ["access_role_id", "permission_id"],
            [(rmap[r], pmap[p]) for r, perms in ROLE_PERMS.items() if r in rmap for p in perms if p in pmap])
    if empty("ui_translation"):
        cur.execute("SELECT id, language_code FROM language")
        lmap = {c: i for i, c in cur.fetchall()}
        ins("ui_translation", ["translation_key", "language_id", "translated_text"],
            [(k, lmap[lc], txt) for k, tr in UI_TEXT.items() for lc, txt in tr.items() if lc in lmap])
    if empty("resume_template"):
        ins("resume_template", ["template_name", "template_code", "template_body"],
            [(n, c, json.dumps({"sections": ["header", "summary", "experience", "education", "skills", "projects"], "layout": c})) for n, c in RESUME_TEMPLATES])
    if empty("assessment"):
        ins("assessment", ["assessment_name", "provider_name", "description"],
            [(n, p, f"{n} assessment, scored out of 100") for n, p in ASSESSMENTS])
    if empty("subscription_plan"):
        ins("subscription_plan", ["plan_code", "plan_name", "billing_period", "price_amount", "currency_code"],
            [(c, n, b, p, "INR") for c, n, b, p, _ in PLANS])
    if empty("plan_entitlement"):
        cur.execute("SELECT id, plan_code FROM subscription_plan")
        pmap = {c: i for i, c in cur.fetchall()}
        ins("plan_entitlement", ["subscription_plan_id", "entitlement_code", "entitlement_value"],
            [(pmap[c], k, v) for c, _, _, _, ents in PLANS if c in pmap for k, v in ents.items()])
    if empty("faq"):
        cur.execute("SELECT id, language_code FROM language")
        lmap = {c: i for i, c in cur.fetchall()}
        rows = [(q, a, lmap.get("en"), cat) for cat, q, a in FAQS]
        if "hi" in lmap:
            rows += [(q, a, lmap["hi"], cat) for cat, q, a in FAQ_HI]
        if "te" in lmap:
            rows += [(q, a, lmap["te"], cat) for cat, q, a in FAQ_TE]
        ins("faq", ["question", "answer", "language_id", "category"], rows)
    if empty("dim_date"):
        rows = []
        d = date(2019, 1, 1)
        while d <= date(2027, 12, 31):
            rows.append((date_key(d), d, d.year, (d.month - 1) // 3 + 1, d.month, d.strftime("%B"), d.day, d.isoweekday()))
            d += days(1)
        ins("dim_date", ["date_key", "full_date", "calendar_year", "calendar_quarter", "calendar_month", "month_name",
                         "day_of_month", "day_of_week"], rows)


def load_pools(cur, simulate_empty=False):
    """Read master data ids. In preflight, empty tables are simulated with the seed lists."""
    pools = {}

    def q(sql):
        cur.execute(sql)
        return cur.fetchall()

    # cities with country code and seed weight
    rows = q("SELECT c.id, c.name, co.country_code FROM city c JOIN state s ON s.id=c.state_id JOIN country co ON co.id=s.country_id ORDER BY c.id")
    if not rows and simulate_empty:
        rows = [(i + 1, n, cc) for i, (cc, n) in enumerate((cc, n) for cc, st in GEO.items() for _, _, cs in st for n, _, _, _ in cs)]
    wmap = {n: w for st in GEO.values() for _, _, cs in st for n, _, _, w in cs}
    pools["city"] = [(r[0], r[1], r[2]) for r in rows]
    pools["city_pick"] = Weighted([((r[0], r[1], r[2]), wmap.get(r[1], 1)) for r in rows]) if rows else None

    def simple(sql, seed):
        rows = q(sql)
        if not rows and simulate_empty:
            rows = [(i + 1, s) for i, s in enumerate(seed)]
        return rows

    pools["skill"] = simple("SELECT id, skill_name FROM skill ORDER BY id", SKILLS)
    pools["qualification"] = simple("SELECT id, qualification_name FROM qualification ORDER BY id", [q_[0] for q_ in QUALIFICATIONS])
    pools["industry"] = simple("SELECT id, industry_name FROM industry ORDER BY id", INDUSTRIES)
    pools["job_role"] = simple("SELECT id, role_name FROM job_role ORDER BY id", JOB_ROLES)
    pools["employment_type"] = simple("SELECT id, code FROM employment_type ORDER BY id", [e[0] for e in EMPLOYMENT_TYPES])
    pools["work_type"] = simple("SELECT id, code FROM work_type ORDER BY id", [w[0] for w in WORK_TYPES])
    pools["language"] = simple("SELECT id, language_code FROM language ORDER BY id", [l_[0] for l_ in LANGUAGES])
    pools["access_role"] = simple("SELECT id, role_code FROM access_role ORDER BY id", [a[0] for a in ACCESS_ROLES])
    pools["resume_template"] = simple("SELECT id, template_code FROM resume_template ORDER BY id", [t[1] for t in RESUME_TEMPLATES])
    pools["assessment"] = simple("SELECT id, assessment_name FROM assessment ORDER BY id", [a[0] for a in ASSESSMENTS])
    rows = q("SELECT id, plan_code, price_amount, currency_code FROM subscription_plan ORDER BY id")
    if not rows and simulate_empty:
        rows = [(i + 1, p[0], p[3], "INR") for i, p in enumerate(PLANS)]
    pools["plan"] = rows
    return pools


# ----------------------------------------------------------------------------------
# All bulk tables, in foreign-key dependency order
# ----------------------------------------------------------------------------------
def build_specs(plan: Plan, pools):
    C, O, I, J, R, K, GW, P = plan.C, plan.O, plan.I, plan.J, plan.R, plan.K, plan.GW, plan.P
    RECR0, CONS0, GIG0, TPO0, ADM0, U, W, OB = plan.RECR0, plan.CONS0, plan.GIG0, plan.TPO0, plan.ADM0, plan.U, plan.W, plan.OB

    def need(name):
        if not pools[name]:
            raise RuntimeError(f"Master table `{name}` is empty and could not be seeded. Please check it.")
        return pools[name]

    skills = need("skill")
    skill_ids = [r[0] for r in skills]
    skill_by_name = {r[1]: r[0] for r in skills}
    roles = need("job_role")
    role_ids = [r[0] for r in roles]
    role_name = {r[0]: r[1] for r in roles}
    role_skills = {}
    for rid, rname in roles:
        ids = [skill_by_name[s] for s in ROLE_SKILLS.get(rname, []) if s in skill_by_name]
        role_skills[rid] = ids if ids else skill_ids
    quals = [r[0] for r in need("qualification")]
    industries = [r[0] for r in need("industry")]
    industry_name = {r[0]: r[1] for r in pools["industry"]}
    lang = {r[1]: r[0] for r in need("language")}
    lang_ids = [r[0] for r in pools["language"]]
    en = lang.get("en", lang_ids[0])
    emp = {r[1]: r[0] for r in pools["employment_type"]}
    emp_name = {r[0]: r[1] for r in pools["employment_type"]}
    wt = {r[1]: r[0] for r in pools["work_type"]}
    roles_by_code = {r[1]: r[0] for r in need("access_role")}
    for code in ("candidate", "recruiter", "employer", "consultant", "placement_officer", "admin", "super_admin", "account_admin"):
        if code not in roles_by_code:
            raise RuntimeError(f"access_role is missing role_code '{code}'. Run the schema's starter INSERTs first.")
    templates = [r[0] for r in need("resume_template")]
    assessments = need("assessment")
    plans = need("plan")
    paid_plans = [p for p in plans if float(p[2] or 0) > 0] or plans
    cities = pools["city"]
    city_pick = pools["city_pick"]
    city_name = {c[0]: c[1] for c in cities}
    city_cc = {c[0]: c[2] for c in cities}

    job_emp = Weighted([(emp.get(c), w) for c, w in [("full_time", 45), ("contract", 25), ("part_time", 8), ("apprentice", 6), ("internship", 7)] if c in emp] or [(None, 1)])
    job_wt = Weighted([(wt.get(c), w) for c, w in [("onsite", 50), ("hybrid", 35), ("remote", 15)] if c in wt] or [(None, 1)])
    lang_pick = Weighted([(lang[c], w) for c, w in [("en", 80), ("hi", 8), ("te", 8), ("ta", 2), ("kn", 2)] if c in lang])

    def pick_city(i, salt):
        return city_pick(i, salt)[0] if city_pick else None

    # ---------------- candidate attributes ----------------
    def cand_name(c):
        if c > 1 and c % 97 == 0:              # deliberate duplicate registration of the previous person
            c = c - 1
        u = hx(c, 1) % 100
        if u < 15:
            f, l_ = GLOBAL_NAMES[hx(c, 2) % len(GLOBAL_NAMES)]
            latin = (f, l_)
            native = (f, l_)
        else:
            fi, li = FIRST[hx(c, 2) % len(FIRST)], LAST[hx(c, 3) % len(LAST)]
            latin = (fi[0], li[0])
            native = (fi[1], li[1]) if u < 25 else (fi[2], li[2]) if u < 35 else latin
        mononym = hx(c, 4) % 100 < 2
        return native[0], (None if mononym else native[1]), latin[0], latin[1]

    def cand_city(c):
        cc = c - 1 if (c > 1 and c % 97 == 0) else c
        return None if hx(cc, 5) % 100 < 3 else pick_city(cc, 6)

    def cand_dob(c):
        cc = c - 1 if (c > 1 and c % 97 == 0) else c
        if hx(cc, 7) % 100 < 5:
            return None                         # not disclosed (unknown), stored as NULL, never a sentinel
        return date(1972, 1, 1) + days(hx(cc, 8) % (365 * 32))

    def cand_role(c):
        return role_ids[hx(c, 9) % len(role_ids)]

    def cand_created(c):
        return dt_between(c, 10, datetime(2021, 1, 1), datetime(2024, 6, 30))

    def cand_deleted(c):
        return hx(c, 11) % 200 == 0

    EXP = Pattern([0, 1, 2, 3, 1])

    def cand_exp_months(c):
        n = EXP.count_of(c)
        return 0 if n == 0 else n * 14 + hx(c, 12) % 48

    # ---------------- account helpers ----------------
    def recruiter_uid(org, k):
        return RECR0 + (org - 1) * 3 + k + 1

    def acct(uid):
        if uid <= C:
            return "candidate", uid
        if uid <= CONS0:
            r = uid - RECR0
            return ("employer" if (r - 1) % 3 == 0 else "recruiter"), r
        if uid <= GIG0:
            return "consultant", uid - CONS0
        if uid <= TPO0:
            return "gig_worker", uid - GIG0
        if uid <= ADM0:
            return "placement_officer", uid - TPO0
        a = uid - ADM0
        return ("super_admin" if a <= 2 else "admin"), a

    def recruiter_org(r):
        return (r - 1) // 3 + 1

    def tpo_org(p):
        return O + (p - 1) % I + 1

    # ---------------- organisation attributes ----------------
    def org_name(o):
        if o > O:
            n = o - O
            return f"{pick([c[1] for c in cities] or ['City'], n, 1)} {pick(INSTITUTIONS, n, 2)} {n}"
        a, b = ORG_A[hx(o, 1) % len(ORG_A)], ORG_B[hx(o, 2) % len(ORG_B)]
        return f"{a} {b} {pick(LEGAL, o, 3)} ({o})"

    def org_industry(o):
        if o > O:
            edu = [i for i in industries if industry_name.get(i) == "Education"]
            return edu[0] if edu else industries[0]
        return industries[hx(o, 4) % len(industries)]

    def org_city(o):
        return pick_city(o, 5)

    def org_created(o):
        return dt_between(o, 6, datetime(2019, 1, 1), datetime(2023, 12, 31))

    def skew_org(i, salt):
        return min(O, 1 + int(O * unit(i, salt) ** 1.6))

    # ---------------- job attributes ----------------
    def job_org(j):
        return skew_org(j, 101)

    def job_status(j):
        return JOB_STATUS20[(j - 1) % 20]

    def job_created(j):
        return datetime(2024, 1, 1) + timedelta(seconds=hx(j, 102) % (1035 * 86400))

    def job_published(j):
        return None if job_status(j) == "draft" else job_created(j) + timedelta(hours=hx(j, 103) % 72)

    def job_closing(j):
        base = job_published(j) or job_created(j)
        return (base + days(30 + hx(j, 104) % 61)).date()

    def job_creator(j):
        return recruiter_uid(job_org(j), hx(j, 105) % 3)

    def job_role(j):
        return role_ids[hx(j, 106) % len(role_ids)]

    def job_city(j):
        return org_city(job_org(j)) if hx(j, 107) % 100 < 70 else pick_city(j, 108)

    def job_change_dt(j):            # SCD type 2 change date for every 10th job
        return job_created(j) + days(30)

    # ---------------- applications ----------------
    APPS = Pattern([3, 5, 7, 5, 5])          # average 5 per candidate
    A = APPS.total(C)
    stride7 = J // 7

    def app_cand_k(a):
        return APPS.locate(a)

    def app_job_for(c, k):
        base = int(J * unit(c, 201) ** 2)
        j = (base + k * stride7) % J + 1
        if job_status(j) == "draft":
            j -= 1
        return j

    def app_info(a):
        c, k = APPS.locate(a)
        j = app_job_for(c, k)
        st = APP_CYCLE[(a - 1) % 100]
        pub = job_published(j)
        window = max(1, int((datetime.combine(job_closing(j), datetime.min.time()) - pub).total_seconds()))
        applied = pub + timedelta(seconds=hx(a, 202) % window)
        return c, j, st, applied

    RV = Pattern([1, 2, 1, 1, 3])

    def current_resume(c):
        return RV.first_id(c) + RV.count_of(c) - 1

    # ===================================================================== specs
    specs = []

    # ---------- user_account ----------
    def ua_row(_, uid):
        typ, n = acct(uid)
        lang_id = lang_pick(uid, 1) if lang_ids else None
        if typ == "candidate":
            f, l_, lf, ll = cand_name(uid)
            email = f"{slugify(lf)}.{slugify(ll) or 'x'}.{uid}@example.test"
            display = f if l_ is None else f"{f} {l_}"
            phone = f"+91{6000000000 + uid}"
            created = cand_created(uid)
            if cand_deleted(uid):
                status, deleted = "deleted", created + days(200 + hx(uid, 2) % 400)
            else:
                status = wp([("active", 92), ("inactive", 4), ("pending", 3), ("suspended", 1)])(uid, 3)
                deleted = None
        else:
            fi, li = FIRST[hx(uid, 4) % len(FIRST)], LAST[hx(uid, 5) % len(LAST)]
            display = f"{fi[0]} {li[0]}"
            domain = {"employer": "org", "recruiter": "org", "consultant": "consult", "gig_worker": "gig",
                      "placement_officer": "campus", "super_admin": "talentra", "admin": "talentra"}[typ]
            email = f"{typ}.{n}@{domain}.example.test"
            phone = f"+91{7000000000 + uid}"
            created = dt_between(uid, 6, datetime(2020, 1, 1), datetime(2024, 1, 1))
            status, deleted = "active", None
        last_login = None if status in ("pending", "deleted") else dt_between(uid, 7, datetime(2026, 1, 1), REF_NOW)
        return (email, phone, "IN", display, status, lang_id, status != "pending", hx(uid, 8) % 100 < 70,
                last_login, deleted, created)
    specs.append(Spec("user_account", ["email", "phone_e164", "phone_country_code", "display_name", "account_status",
                                       "preferred_language_id", "email_verified", "phone_verified", "last_login_at",
                                       "deleted_at", "created_at"], [(U, ua_row)]))

    # ---------- credential ----------
    def cred_row(_, uid):
        typ, _n = acct(uid)
        h = token("pw", uid)
        return (uid, "$2b$12$" + h[:53], dt_between(uid, 21, datetime(2024, 1, 1), REF_NOW),
                typ in ("employer", "recruiter", "admin", "super_admin") or hx(uid, 22) % 10 == 0)
    specs.append(Spec("credential", ["user_account_id", "password_hash", "password_changed_at", "mfa_enabled"], [(U, cred_row)]))

    # ---------- user_role ----------
    def ur_row(_, uid):
        typ, _n = acct(uid)
        code = {"gig_worker": "candidate"}.get(typ, typ)
        return (uid, roles_by_code[code])

    def ur_admin_row(o, _):
        return (recruiter_uid(o, 0), roles_by_code["account_admin"])
    specs.append(Spec("user_role", ["user_account_id", "access_role_id"], [(U, ur_row), (O, ur_admin_row)]))

    # ---------- consent_record ----------
    CONS = Pattern([2, 1])

    def consent_row(i, _):
        uid, k = CONS.locate(i)
        ctype = ["terms_of_service", "privacy_policy"][k] if CONS.count_of(uid) == 2 else "marketing_communication"
        granted = ctype != "marketing_communication" or hx(i, 1) % 100 < 60
        rec = dt_between(uid, 10, datetime(2021, 1, 1), datetime(2024, 6, 30))
        withdrawn = rec + days(100 + hx(i, 2) % 300) if (granted and ctype == "marketing_communication" and hx(i, 3) % 10 == 0) else None
        return (uid, ctype, "v2.1" if ctype != "marketing_communication" else "v1.0", granted, rec, ipv4(i, 4), withdrawn)
    specs.append(Spec("consent_record", ["user_account_id", "consent_type", "consent_version", "granted", "recorded_at",
                                         "source_ip", "withdrawn_at"], [(CONS.total(U), consent_row)]))

    # ---------- organisation ----------
    def org_row(o, _):
        if o > O:
            return (None, org_name(o), "institution", f"https://www.inst{o}.example.edu", org_industry(o), "verified", "active", None, org_created(o))
        parent = (hx(o, 7) % (o - 1) + 1) if (o > 1 and o % 25 == 0) else None
        typ = wp([("employer", 80), ("client", 15), ("consultancy", 5)])(o, 8)
        ver = wp([("verified", 72), ("pending", 18), ("rejected", 4), ("expired", 6)])(o, 9)
        acc = "blocked" if o % 100 == 0 else wp([("active", 96), ("suspended", 4)])(o, 10)
        name = org_name(o)
        return (parent, name, typ, f"https://www.{slugify(name)[:40]}.example.com", org_industry(o), ver, acc, None, org_created(o))
    specs.append(Spec("organisation", ["parent_organisation_id", "organisation_name", "organisation_type", "website", "industry_id",
                                       "verification_status", "account_status", "deleted_at", "created_at"], [(O + I, org_row)]))

    # ---------- organisation_identifier (tokenised, never clear text) ----------
    def org_ident_row(i, _):
        o, k = (i - 1) // 2 + 1, (i - 1) % 2
        idtype = ["GSTIN", "PAN"][k]
        ver = wp([("verified", 75), ("pending", 20), ("failed", 5)])(i, 1)
        return (o, plan.country_in_id, idtype, "tok_" + token("orgid", o, idtype)[:40], ver,
                org_created(o) + days(5) if ver == "verified" else None)
    specs.append(Spec("organisation_identifier", ["organisation_id", "country_id", "identifier_type", "identifier_token",
                                                  "verification_status", "verified_at"], [(2 * O, org_ident_row)]))

    LOC = Pattern([1, 2, 3, 1, 1])

    def org_loc_row(i, _):
        o, k = LOC.locate(i)
        city = org_city(o) if k == 0 else pick_city(i, 2)
        return (o, city, f"{1 + hx(i, 3) % 400}, {pick(['MG Road', 'Hitech City', 'Ring Road', 'Station Road', 'Park Street', 'IT Park'], i, 4)}",
                f"{500000 + hx(i, 5) % 99999:06d}", k == 0)
    specs.append(Spec("organisation_location", ["organisation_id", "city_id", "address_line", "postal_code", "is_head_office"],
                      [(LOC.total(O + I), org_loc_row)]))

    def org_user_recr(r, _):
        o, k = recruiter_org(r), (r - 1) % 3
        return (o, RECR0 + r, "employer_admin" if k == 0 else "recruiter", k == 0, org_created(o) + days(1 + k * 30), None)

    def org_user_tpo(p, _):
        o = tpo_org(p)
        return (o, TPO0 + p, "placement_officer", (p - 1) // I == 0, org_created(o) + days(3), None)
    specs.append(Spec("organisation_user", ["organisation_id", "user_account_id", "membership_role", "is_account_admin",
                                            "valid_from", "valid_to"], [(R, org_user_recr), (P, org_user_tpo)]))

    def rmap_cur(r, _):
        o = recruiter_org(r)
        return (o, RECR0 + r, org_created(o) + days(1 + ((r - 1) % 3) * 30), None, True)

    def rmap_hist(m, _):
        r = m * 10
        o = recruiter_org(r)
        prev = o % O + 1
        vf = org_created(o) + days(1 + ((r - 1) % 3) * 30)
        return (prev, RECR0 + r, vf - days(400), vf - days(1), False)
    specs.append(Spec("recruiter_mapping", ["organisation_id", "recruiter_user_id", "valid_from", "valid_to", "is_active"],
                      [(R, rmap_cur), (R // 10, rmap_hist)]))

    IDV = Pattern([1, 0])

    def idv_row(i, _):
        c, _k = IDV.locate(i)
        st = wp([("verified", 80), ("failed", 8), ("pending", 12)])(i, 1)
        return (c, "national_id_service", "tok_" + token("idv", c)[:48], st,
                cand_created(c) + days(2) if st == "verified" else None, f"IDV-{i:09d}")
    specs.append(Spec("identity_verification", ["user_account_id", "provider_code", "verification_token", "verification_status",
                                                "verified_at", "response_reference"], [(IDV.total(C), idv_row)]))

    # ---------- candidate_profile ----------
    def cp_row(c, _):
        f, l_, _lf, _ll = cand_name(c)
        r = cand_role(c)
        em = cand_exp_months(c)
        head = f"{role_name[r]} | {em // 12} yrs experience" if em else f"Aspiring {role_name[r]} (fresher)"
        summary = (f"{role_name[r]} with {em // 12} years {em % 12} months of experience. Skilled in "
                   f"{', '.join(pick([s for s in ROLE_SKILLS.get(role_name[r], SKILLS)] or SKILLS, c, k) for k in range(2))}. "
                   "Open to new opportunities.")
        vis = wp([("public", 60), ("limited", 25), ("private", 15)])(c, 13)
        completion = round(35 + (hx(c, 14) % 6500) / 100, 2)
        deleted = cand_created(c) + days(200 + hx(c, 2) % 400) if cand_deleted(c) else None
        return (c, f, l_, cand_dob(c), head, summary, cand_city(c), em, vis, completion, hx(c, 15) % 4 != 0, deleted, cand_created(c))
    specs.append(Spec("candidate_profile", ["user_account_id", "first_name", "last_name", "date_of_birth", "headline", "summary",
                                            "current_city_id", "total_experience_months", "profile_visibility", "completion_score",
                                            "resume_visibility", "deleted_at", "created_at"], [(C, cp_row)]))

    def contact_row(i, _):
        c, k = (i - 1) // 2 + 1, (i - 1) % 2
        _f, _l, lf, ll = cand_name(c)
        val = f"{slugify(lf)}.{slugify(ll) or 'x'}.{c}@example.test" if k == 0 else f"+91{6000000000 + c}"
        return (c, ["email", "phone"][k], b"tok:" + bytes.fromhex(token("contact", val)), k == 0,
                cand_created(c) + days(1) if hx(i, 1) % 10 < 7 else None)
    specs.append(Spec("candidate_contact", ["candidate_profile_id", "contact_type", "contact_value_encrypted", "is_primary", "verified_at"],
                      [(2 * C, contact_row)]))

    EDU = Pattern([1, 2, 1, 2, 2])

    def edu_row(i, _):
        c, k = EDU.locate(i)
        n = EDU.count_of(c)
        dob = cand_dob(c) or date(1995, 1, 1)
        end_year = dob.year + 21 - (n - 1 - k) * 3
        start = date(end_year - 3, 7, 1)
        end = date(end_year, 5, 31) if hx(i, 1) % 20 else None        # NULL end = still studying
        q_ = quals[(hx(c, 2) + k * 3) % len(quals)]
        gv, gs = (f"{6 + hx(i, 3) % 40 / 10:.1f}", "CGPA_10") if hx(i, 4) % 2 else (f"{55 + hx(i, 3) % 40}", "PERCENT")
        return (c, q_, pick(COLLEGES, i, 5), pick(FIELDS, i, 6), start, end, gv, gs)
    specs.append(Spec("candidate_education", ["candidate_profile_id", "qualification_id", "institution_name", "field_of_study",
                                              "start_date", "end_date", "grade_value", "grade_scale"], [(EDU.total(C), edu_row)]))

    def exp_row(i, _):
        c, k = EXP.locate(i)
        n = EXP.count_of(c)
        tm = cand_exp_months(c)
        per = tm // n
        end_all = REF_NOW.date() - days(hx(c, 3) % 120)
        start = end_all - days(int((n - k) * per * 30.4))
        is_last = k == n - 1
        current = is_last and hx(c, 4) % 10 < 7
        end = None if current else (start + days(int(per * 30.4)))
        r = cand_role(c)
        return (c, pick(EMPLOYERS_PAST, i, 5), pick(SENIORITY, i, 6) + role_name[r], job_emp(i, 7), start, end, current,
                f"Worked as {role_name[r]}; delivered assigned projects and collaborated with cross-functional teams.")
    specs.append(Spec("candidate_experience", ["candidate_profile_id", "employer_name", "job_title", "employment_type_id",
                                               "start_date", "end_date", "is_current", "description"], [(EXP.total(C), exp_row)]))

    CSK = Pattern([min(x, len(skill_ids)) for x in [3, 4, 5, 4, 4]])

    def cskill_row(i, _):
        c, k = CSK.locate(i)
        rs = role_skills[cand_role(c)]
        rot = hx(c, 1) % len(rs)
        pool = rs[rot:] + rs[:rot] + [x for x in skill_ids if x not in rs]
        return (c, pool[k], pick(["beginner", "intermediate", "advanced", "expert"], i, 3), round((hx(i, 4) % 120) / 10, 1))
    specs.append(Spec("candidate_skill", ["candidate_profile_id", "skill_id", "proficiency_level", "years_experience"],
                      [(CSK.total(C), cskill_row)]))

    CLG = Pattern([min(x, len(lang_ids)) for x in [1, 2, 2, 3, 1]])

    def clang_rows_unique(c):
        n = CLG.count_of(c)
        others = [l_ for l_ in lang_ids if l_ != en]
        start = hx(c, 1) % max(1, len(others))
        return [en] + [others[(start + m) % len(others)] for m in range(n - 1)]

    def clang_row2(i, _):
        c, k = CLG.locate(i)
        return (c, clang_rows_unique(c)[k], pick(["basic", "conversational", "fluent", "native"], i, 2))
    specs.append(Spec("candidate_language", ["candidate_profile_id", "language_id", "proficiency_level"], [(CLG.total(C), clang_row2)]))

    PRJ = Pattern([0, 1, 0, 2, 1])

    def proj_row(i, _):
        c, k = PRJ.locate(i)
        r = role_name[cand_role(c)]
        start = date(2020, 1, 1) + days(hx(i, 1) % 1800)
        end = start + days(30 + hx(i, 2) % 300) if hx(i, 3) % 10 else None
        ptype = "gig" if hx(i, 4) % 5 == 0 else "candidate"
        return (c, f"{pick(['Inventory', 'Payroll', 'Attendance', 'E-commerce', 'Chatbot', 'Dashboard', 'Warehouse', 'Booking'], i, 5)} "
                   f"{pick(['System', 'App', 'Portal', 'Automation', 'Migration'], i, 6)}",
                pick(["Developer", "Team Lead", "Analyst", "Contributor", "Owner"], i, 7), start, end,
                f"Project delivered as {r}.", pick(["Delivered on time", "Reduced cost by 15%", "Adopted by 3 teams", "Completed as freelance gig", "Prototype only"], i, 8),
                ptype)
    specs.append(Spec("candidate_project", ["candidate_profile_id", "project_name", "role_name", "start_date", "end_date", "description",
                                            "outcome", "project_type"], [(PRJ.total(C), proj_row)]))

    def rv_row(i, _):
        c, k = RV.locate(i)
        n = RV.count_of(c)
        f, l_, _lf, _ll = cand_name(c)
        r = role_name[cand_role(c)]
        body = (f"{f} {l_ or ''}\n{r}\n\nSUMMARY\nExperienced {r} with {cand_exp_months(c) // 12} years in the field.\n\n"
                f"SKILLS\n{', '.join(ROLE_SKILLS.get(r, SKILLS[:4]))}\n\nEXPERIENCE\nSee profile for detailed work history.\n\n"
                f"EDUCATION\n{pick(COLLEGES, c, 3)}\n(version {k + 1})")
        lid = en if hx(i, 4) % 10 else lang_pick(i, 5)
        return (c, templates[hx(i, 6) % len(templates)], k + 1, f"{r} resume v{k + 1}", body, lid, k == n - 1)
    specs.append(Spec("resume_version", ["candidate_profile_id", "resume_template_id", "version_number", "resume_title", "resume_body",
                                         "content_language_id", "is_current"], [(RV.total(C), rv_row)]))

    CAS = Pattern([1, 0, 0, 0])

    def cas_row(i, _):
        c, _k = CAS.locate(i)
        a = assessments[hx(c, 1) % len(assessments)]
        return (c, a[0], round(30 + hx(i, 2) % 7000 / 100, 2), 100, dt_between(i, 3, datetime(2024, 1, 1), REF_NOW), f"ASM-{i:09d}")
    specs.append(Spec("candidate_assessment", ["candidate_profile_id", "assessment_id", "score", "maximum_score", "completed_at",
                                               "result_reference"], [(CAS.total(C), cas_row)]))

    CEN = Pattern([0, 1, 0, 0, 1])

    def cen_row(i, _):
        c, _k = CEN.locate(i)
        st = wp([("enrolled", 30), ("completed", 55), ("dropped", 15)])(i, 1)
        start = date(2023, 1, 1) + days(hx(i, 2) % 1000)
        return (c, pick(["Python for Data Science", "Full Stack Web Development", "Spoken English", "Tally with GST", "Cloud Practitioner",
                         "Forklift Safety", "Digital Marketing Basics", "Interview Skills"], i, 3),
                pick(["Talentra Learn", "SkillIndia Online", "OpenCourse Hub"], i, 4), st, start,
                start + days(30 + hx(i, 5) % 120) if st == "completed" else None,
                f"CERT-{i:09d}" if st == "completed" else None)
    specs.append(Spec("course_enrolment", ["candidate_profile_id", "course_name", "provider_name", "enrolment_status", "started_on",
                                           "completed_on", "credential_reference"], [(CEN.total(C), cen_row)]))

    # ---------- job_requirement ----------
    def job_row(j, _):
        o = job_org(j)
        r = job_role(j)
        st = job_status(j)
        publish = {"draft": "unpublished", "open": "published", "on_hold": "published"}.get(st, "archived")
        city = job_city(j)
        cc = city_cc.get(city, "IN")
        cur_code = CURRENCY.get(cc, "INR")
        min_exp = [0, 0, 6, 12, 24, 36, 60, 84][hx(j, 1) % 8]
        max_exp = None if hx(j, 2) % 10 == 0 else min_exp + 12 * (1 + hx(j, 3) % 5)
        if hx(j, 4) % 100 < 15:
            smin = smax = cur = None            # salary not disclosed: NULL, not zero
        else:
            base = {"INR": 250000, "USD": 60000, "GBP": 35000}[cur_code]
            mult = ROLE_PAY.get(role_name[r], 1.0)
            smin = round(base * mult * (1 + (hx(j, 5) % 300) / 100) + min_exp * base * mult / 40, -3)
            smax = round(smin * (1.15 + (hx(j, 6) % 45) / 100), -3)
            cur = cur_code
        lid = lang_pick(j, 7)
        title = pick(SENIORITY, j, 8) + role_name[r]
        skills = ", ".join(ROLE_SKILLS.get(role_name[r], [])[:4]) or "relevant skills"
        if lid == lang.get("hi"):
            desc = f"{title} पद के लिए आवेदन आमंत्रित हैं। आवश्यक कौशल: {skills}। स्थान: {city_name.get(city, 'भारत')}।"
        elif lid == lang.get("te"):
            desc = f"{title} పదవికి దరఖాస్తులు ఆహ్వానించబడుతున్నాయి. అవసరమైన నైపుణ్యాలు: {skills}. ప్రదేశం: {city_name.get(city, 'భారత్')}."
        else:
            desc = (f"{org_name(o)} is hiring a {title} in {city_name.get(city, 'India')}. "
                    f"Required skills: {skills}. Experience: {min_exp // 12}+ years. "
                    "Responsibilities include delivery of assigned work, collaboration with the team, and continuous improvement. "
                    "Benefits as per company policy.")
        return (o, job_creator(j), title, desc, r, org_industry(o), job_emp(j, 9), job_wt(j, 10), city, st, publish,
                CONS_OPEN20[(j - 1) % 20], 1 + int(9 * unit(j, 11) ** 3), min_exp, max_exp, smin, smax, cur, lid,
                job_published(j), job_closing(j), job_created(j), job_creator(j))
    specs.append(Spec("job_requirement", ["organisation_id", "created_by_user_id", "job_title", "job_description", "job_role_id",
                                          "industry_id", "employment_type_id", "work_type_id", "city_id", "job_status", "publish_state",
                                          "consultant_open", "positions_count", "min_experience_months", "max_experience_months",
                                          "min_salary", "max_salary", "currency_code", "content_language_id", "published_at",
                                          "closing_date", "created_at", "created_by"], [(J, job_row)]))

    JSK = Pattern([min(x, len(skill_ids)) for x in [3, 4, 5]])

    def jskill_row(i, _):
        j, k = JSK.locate(i)
        rs = role_skills[job_role(j)]
        pool = rs + [x for x in skill_ids if x not in rs]
        return (j, pool[k], k < 2)
    specs.append(Spec("job_skill", ["job_requirement_id", "skill_id", "is_mandatory"], [(JSK.total(J), jskill_row)]))

    JPO = Pattern([1, 2, 1])

    def jpos_row(i, _):
        j, k = JPO.locate(i)
        return (j, pick(SENIORITY, j, 8) + role_name[job_role(j)] + (f" - {['Team A', 'Team B'][k]}" if JPO.count_of(j) > 1 else ""),
                1 + hx(i, 1) % 5, job_city(j) if k == 0 else pick_city(i, 2))
    specs.append(Spec("job_position", ["job_requirement_id", "position_title", "headcount", "location_city_id"], [(JPO.total(J), jpos_row)]))

    QN = Pattern([1, 0])

    def qn_row(i, _):
        j, _k = QN.locate(i)
        return (j, f"Screening questions for {role_name[job_role(j)]}", hx(i, 1) % 4 != 0)
    specs.append(Spec("questionnaire", ["job_requirement_id", "title", "is_required"], [(QN.total(J), qn_row)]))
    QQ = [("How many years of relevant experience do you have?", "number", None),
          ("What is your notice period?", "single_choice", ["Immediate", "15 days", "30 days", "60 days", "90 days"]),
          ("Are you willing to relocate?", "yes_no", ["Yes", "No"]),
          ("Describe a project you are proud of.", "text", None)]

    def qq_row(i, _):
        qid, k = (i - 1) // 4 + 1, (i - 1) % 4
        t, typ, opts = QQ[k]
        return (qid, t, typ, k < 3, k + 1, json.dumps(opts, ensure_ascii=False) if opts else None)
    specs.append(Spec("questionnaire_question", ["questionnaire_id", "question_text", "question_type", "is_required", "sort_order",
                                                 "options_json"], [(4 * QN.total(J), qq_row)]))

    # ---------- job_application ----------
    def app_row(a, _):
        c, j, st, applied = app_info(a)
        src = wp([("direct", 55), ("job_alert", 15), ("search", 15), ("referral", 5), ("consultant", 5), ("campus", 5)])(a, 1)
        withdrawn = applied + days(1 + hx(a, 2) % 20) if st == "withdrawn" else None
        return (j, c, current_resume(c), st, applied, src, withdrawn, applied, c)
    specs.append(Spec("job_application", ["job_requirement_id", "candidate_profile_id", "resume_version_id", "application_status",
                                          "applied_at", "source_code", "withdrawn_at", "created_at", "created_by"], [(A, app_row)]))

    HIST = Pattern([len(APP_PATH[s]) for s in APP_CYCLE])

    def hist_row(i, _):
        a, k = HIST.locate(i)
        c, j, st, applied = app_info(a)
        path = APP_PATH[st]
        actor = c if (k == 0 or path[k] == "withdrawn") else job_creator(j)
        when = applied + days(4 * k) + timedelta(hours=(hx(i, 1) % 24) if k else 0)   # strictly increasing
        return (a, path[k - 1] if k else None, path[k], actor, when, None if k == 0 else f"Moved to {path[k]}")
    specs.append(Spec("application_status_history", ["job_application_id", "old_status", "new_status", "changed_by_user_id",
                                                     "changed_at", "remarks"], [(HIST.total(A), hist_row)]))

    INTV = Pattern([{"interview": 1, "offered": 2, "joined": 2}.get(s, 0) for s in APP_CYCLE])

    def intv_row(i, _):
        a, k = INTV.locate(i)
        c, j, st, applied = app_info(a)
        when = applied + days(7 * (k + 1) + hx(i, 1) % 5)
        mode = pick(["video", "in_person", "phone"], i, 2)
        if st == "interview" and k == INTV.count_of(a) - 1:
            ist = wp([("scheduled", 50), ("completed", 40), ("no_show", 5), ("cancelled", 5)])(i, 3)
        else:
            ist = "completed"
        return (a, when, mode, "https://meet.example.test/" + token("m", i)[:10] if mode == "video" else "Office / phone",
                ist, "Good technical fit." if ist == "completed" else None)
    specs.append(Spec("interview", ["job_application_id", "scheduled_at", "interview_mode", "location_or_link", "interview_status",
                                    "feedback"], [(INTV.total(A), intv_row)]))

    OFR = Pattern([1 if s in ("offered", "joined") else 0 for s in APP_CYCLE])

    def offer_row(i, _):
        a, _k = OFR.locate(i)
        c, j, st, applied = app_info(a)
        issued = applied + days(25 + hx(i, 1) % 10)
        jr = job_row_cache(j)
        sal = jr[1] if jr[1] is not None else None
        cur = jr[2] if sal is not None else None
        if st == "joined":
            return (a, "accepted", sal, cur, issued, issued + days(14), issued + days(3), issued + days(20 + hx(i, 2) % 20))
        ost = wp([("issued", 50), ("declined", 30), ("expired", 20)])(i, 3)
        return (a, ost, sal, cur, issued, issued + days(14), None, None)

    def job_row_cache(j):
        r = job_row(j, j)
        return (r[0], r[16], r[17])        # org, max_salary, currency
    specs.append(Spec("job_offer", ["job_application_id", "offer_status", "offered_salary", "currency_code", "issued_at", "expires_at",
                                    "accepted_at", "joined_at"], [(OFR.total(A), offer_row)]))

    ESL = Pattern([1 if s in ("shortlisted", "interview", "offered", "joined") else 0 for s in APP_CYCLE])

    def esl_row(i, _):
        a, _k = ESL.locate(i)
        c, j, st, applied = app_info(a)
        return (j, c, job_creator(j), "shortlisted" if st == "shortlisted" else "progressed", applied + days(3))
    specs.append(Spec("employer_shortlist", ["job_requirement_id", "candidate_profile_id", "added_by_user_id", "shortlist_status", "created_at"],
                      [(ESL.total(A), esl_row)]))

    ACT = Pattern([2, 3, 1])

    def act_row(i, _):
        c, k = ACT.locate(i)
        typ = ["search", "view_job", "save_job"][k]
        when = dt_between(i, 1, datetime(2024, 1, 1), REF_NOW)
        if typ == "search":
            return (c, None, typ, when, json.dumps({"keyword": role_name[cand_role(c)], "city_id": cand_city(c), "results": hx(i, 2) % 500}))
        j = app_job_for(c, k)
        return (c, j, typ, when, json.dumps({"device": pick(["web", "android", "ios"], i, 3)}))
    specs.append(Spec("candidate_job_activity", ["candidate_profile_id", "job_requirement_id", "activity_type", "occurred_at", "metadata"],
                      [(ACT.total(C), act_row)]))

    # ---------- blocking ----------
    BLK = Pattern([0] * 9 + [1])          # every 10th candidate blocks someone

    def blocked_org_for(c):
        applied_orgs = {job_org(app_job_for(c, k)) for k in range(APPS.count_of(c))}
        o = skew_org(c, 301)
        while o in applied_orgs:
            o = o % O + 1
        return o

    def blk_row(i, _):
        c, _k = BLK.locate(i)
        t = hx(c, 302) % 3
        o = blocked_org_for(c)
        if t == 0:
            return (c, None, o, "Not interested in this company")
        if t == 1:
            return (c, recruiter_uid(o, hx(c, 303) % 3), None, "Too many messages")
        return (c, CONS0 + 1 + hx(c, 304) % K, None, "Unsolicited contact")

    def blk_admin(m, _):
        return (ADM0 + 3 + (m % 18), None, m * 100, "Organisation blocked after verification failure")
    specs.append(Spec("block_list", ["blocker_user_id", "blocked_user_id", "blocked_organisation_id", "reason"],
                      [(BLK.total(C), blk_row), (O // 100, blk_admin)]))

    def visible_cand(x):
        c = x % C + 1
        return c - 1 if c % 10 == 0 else c        # blockers are never sourced, viewed or downloaded

    # ---------- sourcing ----------
    SRQ = Pattern([1 if (CONS_OPEN20[i] and JOB_STATUS20[i] != "draft") else 0 for i in range(20)])

    def sr_info(s):
        j, _k = SRQ.locate(s)
        return j, SOURCING_CYCLE10[(s - 1) % 10], CONS0 + 1 + hx(j, 401) % K

    def sr_row(s, _):
        j, st, cons = sr_info(s)
        consultant_initiated = hx(s, 1) % 10 < 7
        created = (job_published(j) or job_created(j)) + days(1 + hx(s, 2) % 5)
        return (j, cons if consultant_initiated else job_creator(j), cons, st,
                "I have matching candidates for this role." if consultant_initiated else "Please source candidates for this role.",
                created + days(2) if st != "requested" else None, created)
    specs.append(Spec("sourcing_request", ["job_requirement_id", "requesting_user_id", "consultant_user_id", "request_status",
                                           "request_message", "responded_at", "created_at"], [(SRQ.total(J), sr_row)]))

    SSL = Pattern([3 if s == "accepted" else 0 for s in SOURCING_CYCLE10])

    def ssl_row(i, _):
        s, k = SSL.locate(i)
        j, st, cons = sr_info(s)
        return (s, None, visible_cand(hx(s * 7 + k, 402)), cons, pick(["proposed", "accepted_by_employer", "rejected_by_employer"], i, 1))
    specs.append(Spec("sourcing_shortlist", ["sourcing_request_id", "employer_shortlist_id", "candidate_profile_id", "added_by_user_id",
                                             "shortlist_status"], [(SSL.total(SRQ.total(J)), ssl_row)]))

    def ob_info(b):
        o = (b - 1) // 5 + 1
        return o, recruiter_uid(o, hx(b, 501) % 3)

    def ob_row(b, _):
        o, u = ob_info(b)
        st = wp([("completed", 80), ("queued", 10), ("failed", 5), ("cancelled", 5)])(b, 1)
        sched = dt_between(b, 2, datetime(2024, 3, 1), REF_NOW)
        return (o, u, st, pick(["email", "sms", "whatsapp"], b, 3), sched, sched + timedelta(hours=2) if st == "completed" else None)
    specs.append(Spec("outreach_batch", ["organisation_id", "created_by_user_id", "batch_status", "channel_code", "scheduled_at",
                                         "completed_at"], [(OB, ob_row)]))
    stride20 = max(10, C // 20)

    def orc_row(i, _):
        b, k = (i - 1) // 20 + 1, (i - 1) % 20
        base = hx(b, 502) % C
        c = (base + k * stride20) % C + 1
        if c % 10 == 0:
            c -= 1
        st = wp([("delivered", 75), ("failed", 8), ("opened", 12), ("pending", 5)])(i, 1)
        return (b, c, st, dt_between(i, 2, datetime(2024, 3, 1), REF_NOW) if st in ("delivered", "opened") else None)
    specs.append(Spec("outreach_recipient", ["outreach_batch_id", "candidate_profile_id", "delivery_status", "delivered_at"],
                      [(20 * OB, orc_row)]))

    # ---------- gig marketplace ----------
    def gw_row(g, _):
        return (GIG0 + g, f"Freelance {pick(['electrician', 'plumber', 'delivery partner', 'photographer', 'web developer', 'data entry operator', 'tutor', 'event staff'], g, 1)} "
                          f"available for short projects.", 300 + hx(g, 2) % 2700, "INR", hx(g, 3) % 20 != 0)
    specs.append(Spec("gig_worker_profile", ["user_account_id", "profile_summary", "default_rate", "currency_code", "is_active"], [(GW, gw_row)]))

    def gsv_row(i, _):
        g, k = (i - 1) // 2 + 1, (i - 1) % 2
        unit_ = ["hourly", "daily", "fixed"][hx(i, 1) % 3]
        return (g, pick(["Wiring repair", "Website fix", "Photo shoot", "Delivery run", "Data entry batch", "Home tutoring", "Event support"], i, 2),
                "Service offered on the Talentra gig marketplace.", 200 + hx(i, 3) % 4800, "INR", unit_)
    specs.append(Spec("gig_service", ["gig_worker_profile_id", "service_name", "description", "charge_rate", "currency_code", "rate_unit"],
                      [(2 * GW, gsv_row)]))

    def gav_row(i, _):
        g, k = (i - 1) // 3 + 1, (i - 1) % 3
        start = datetime(2025, 1, 1) + days(k * 60 + hx(g, 4) % 30)
        return (g, start, start + days(5 + hx(i, 1) % 20), pick(["available", "available", "tentative", "unavailable"], i, 2))
    specs.append(Spec("gig_availability", ["gig_worker_profile_id", "available_from", "available_to", "availability_status"],
                      [(3 * GW, gav_row)]))

    Q = GW                                          # gig requests; request q's assigned worker is worker q
    ASSIGN = Pattern([1 if (idx % 5 in (0, 1, 2) or idx == 48) else 0 for idx in range(50)])
    GAPP = Pattern([6 if idx == 49 else 5 for idx in range(50)])
    gstride = max(1, GW // 5)

    def gig_window(q):
        if q % 50 == 0 and q > 1:                  # overlap probe: copies the previous request's window +1 day
            s, e = gig_window(q - 1)
            return s + days(1), e + days(1)
        s = datetime(2024, 1, 1) + days(hx(q, 601) % 900) + timedelta(hours=8)
        return s, s + days(1 + hx(q, 602) % 14)

    def gig_assigned(q):
        return ASSIGN.count_of(q) == 1

    def gig_org(q):
        return skew_org(q, 603)

    def gig_completed_by_assignment(a):
        return (a - 1) % 3 != 0

    def greq_row(q, _):
        s, e = gig_window(q)
        o = gig_org(q)
        ptype = pick(["fixed", "hourly", "daily", "project"], q, 1)
        amount = {"fixed": 1500 + hx(q, 2) % 20000, "hourly": 200 + hx(q, 2) % 800, "daily": 1000 + hx(q, 2) % 4000,
                  "project": 10000 + hx(q, 2) % 90000}[ptype]
        if gig_assigned(q):
            a = ASSIGN.total(q)
            st = "completed" if gig_completed_by_assignment(a) else "in_progress"
        else:
            st = wp([("open", 50), ("closed", 25), ("cancelled", 25)])(q, 3)
        return (o, recruiter_uid(o, hx(q, 4) % 3), f"{pick(['Event staff', 'Website bug fixes', 'Product photo shoot', 'Last-mile delivery', 'Data entry', 'Electrical repair', 'Inventory count'], q, 5)} - gig {q}",
                "Short-duration gig. Fulfilment, attendance and payout happen in the partner fulfilment system.",
                s, e, ptype, amount, "INR", st, s - days(10))
    specs.append(Spec("gig_request", ["requester_organisation_id", "created_by_user_id", "title", "description", "starts_at", "ends_at",
                                      "pricing_type", "price_amount", "currency_code", "gig_status", "created_at"], [(Q, greq_row)]))

    def gapp_row(i, _):
        q, k = GAPP.locate(i)
        s, _e = gig_window(q)
        if k == 5:
            w = q - 1
            return (q, w, "rejected", s - days(5), None, None, "Auto-rejected: overlaps the worker's accepted gig " + str(q - 1))
        w = (q - 1 + k * gstride) % GW + 1
        if gig_assigned(q):
            st = "accepted" if k == 0 else "rejected"
        else:
            st = wp([("applied", 70), ("withdrawn", 10), ("rejected", 20)])(i, 1)
        return (q, w, st, s - days(6 + k), 500 + hx(i, 2) % 5000, "INR", "I am available for this window.")
    specs.append(Spec("gig_application", ["gig_request_id", "gig_worker_profile_id", "application_status", "applied_at", "proposed_amount",
                                          "currency_code", "message"], [(GAPP.total(Q), gapp_row)]))
    NA = ASSIGN.total(Q)

    def gas_row(a, _):
        q, _k = ASSIGN.locate(a)
        s, e = gig_window(q)
        done = gig_completed_by_assignment(a)
        return (GAPP.first_id(q), "completed" if done else "in_progress", f"GF-{q:09d}", "closed" if done else "active", s, e if done else None)
    specs.append(Spec("gig_assignment", ["gig_application_id", "assignment_status", "external_handoff_reference", "external_status",
                                         "started_at", "completed_at"], [(NA, gas_row)]))

    def gig_price(q):
        return greq_row(q, q)[7]

    def gern_row(a, _):
        q, _k = ASSIGN.locate(a)
        s, e = gig_window(q)
        price = gig_price(q)
        done = gig_completed_by_assignment(a)
        total = round(price * (0.9 + (hx(a, 1) % 20) / 100), 2) if done else None
        return (a, f"GFE-{a:09d}", price, total, None if done else price, "INR", (e if done else s) + days(1), "gig_fulfilment_partner")
    specs.append(Spec("gig_earning_reconciliation", ["gig_assignment_id", "external_event_reference", "estimated_amount", "total_amount",
                                                     "projected_amount", "currency_code", "reconciled_at", "source_system"], [(NA, gern_row)]))

    NGL = max(10, GW // 2)

    def gwl_row(i, _):
        i0 = i - 1
        r = i0 % R + 1
        g = (r * 7919 + (i0 // R) * 104729) % GW + 1
        lt = "blacklist" if hx(i, 1) % 10 == 0 else "favourite"
        return (RECR0 + r, g, lt, "Reliable and punctual" if lt == "favourite" else "Did not show up")
    specs.append(Spec("gig_worker_list", ["requester_user_id", "gig_worker_profile_id", "list_type", "note"], [(NGL, gwl_row)]))

    GRT = Pattern([0, 1, 1])

    def grt_row(i, _):
        a, _k = GRT.locate(i)
        q, _ = ASSIGN.locate(a)
        o = gig_org(q)
        return (a, recruiter_uid(o, hx(q, 4) % 3), 1 + int(5 * unit(i, 1) ** 0.4) if hx(i, 2) % 10 else 2, "Completed as agreed.")
    specs.append(Spec("gig_rating", ["gig_assignment_id", "requester_user_id", "rating", "review"], [(GRT.total(NA), grt_row)]))

    # ---------- licences, devices, sessions ----------
    def lic_plan(o):
        return paid_plans[hx(o, 701) % len(paid_plans)]

    def lic_row(o, _):
        p = lic_plan(o)
        return (o, p[0], 3 + hx(o, 1) % 8, 2 + hx(o, 2) % 2, "cancelled" if o % 10 == 0 else "active", org_created(o) + days(10))
    specs.append(Spec("subscription_licence", ["organisation_id", "subscription_plan_id", "max_users", "max_devices_per_user",
                                               "licence_status", "created_at"], [(O, lic_row)]))

    def seat_row(r, _):
        o = recruiter_org(r)
        return (o, RECR0 + r, org_created(o) + days(11 + (r - 1) % 3), None)
    specs.append(Spec("licence_seat", ["subscription_licence_id", "user_account_id", "assigned_at", "released_at"], [(R, seat_row)]))

    DEV = Pattern([1, 1, 2, 1, 2])        # every account has 1-2 registered devices (always <= licence device limit)
    ND = DEV.total(U)

    def dev_row(d, _):
        u, k = DEV.locate(d)
        reg = dt_between(d, 1, datetime(2024, 1, 1), datetime(2026, 6, 1))
        return (u, token("device", u, k), pick(["Android phone", "iPhone", "Windows laptop", "MacBook", "Chrome on Linux"], d, 2), reg,
                reg + days(30 + hx(d, 3) % 200) if d % 33 == 0 else None)
    specs.append(Spec("registered_device", ["user_account_id", "device_fingerprint_hash", "device_name", "registered_at", "revoked_at"],
                      [(ND, dev_row)]))

    def sess_row(d, _):
        u, k = DEV.locate(d)
        start = dt_between(d, 4, datetime(2026, 6, 1), REF_NOW)
        revoked = start + timedelta(hours=1) if d % 33 == 0 else None
        ended = None if (revoked is None and hx(d, 5) % 100 < 25) else (start + timedelta(minutes=5 + hx(d, 6) % 600) if revoked is None else None)
        last = start + timedelta(minutes=hx(d, 7) % 300)
        return (u, d, start, last, ended, revoked, token("session", d))
    specs.append(Spec("user_session", ["user_account_id", "registered_device_id", "started_at", "last_activity_at", "ended_at",
                                       "revoked_at", "session_token_hash"], [(ND, sess_row)]))

    LOG = Pattern([2, 1])

    def login_row(i, _):
        u, k = LOG.locate(i)
        when = dt_between(i, 1, datetime(2026, 1, 1), REF_NOW)
        if u % 50 == 0:
            return (u, None, when, False, ipv4(i, 2), "device_limit_reached")
        ok = hx(i, 3) % 100 < 88
        return (u, None, when, ok, ipv4(i, 2), None if ok else pick(["bad_password", "bad_password", "account_locked", "mfa_failed"], i, 4))

    def login_unknown(m, _):
        return (None, f"unknown{m}@example.test", dt_between(m, 5, datetime(2026, 1, 1), REF_NOW), False, ipv4(m, 6), "unknown_account")
    specs.append(Spec("login_attempt", ["user_account_id", "attempted_email", "attempted_at", "success", "ip_address", "failure_reason"],
                      [(LOG.total(U), login_row), (U // 50, login_unknown)]))

    # ---------- subscriptions and payments ----------
    def period_info(pid):
        o, k = (pid - 1) // 3 + 1, (pid - 1) % 3
        start = datetime.combine((org_created(o) + days(10)).date(), datetime.min.time()) + timedelta(days=365 * k)
        start = max(start, datetime(2022, 1, 1) + timedelta(days=365 * k + hx(o, 702) % 365))
        return o, k, start, start + days(365)

    def period_row(pid, _):
        o, k, s, e = period_info(pid)
        if k < 2:
            st, canc = "expired", None
        elif o % 10 == 0:
            st, canc = "cancelled", s + days(100)
        else:
            st, canc = "active", None
        return (o, s, e, st, pid - 1 if k else None, canc)
    specs.append(Spec("subscription_period", ["subscription_licence_id", "starts_at", "ends_at", "subscription_status", "renewed_from_id",
                                              "cancelled_at"], [(3 * O, period_row)]))

    def recharge_amount(w, k):
        return [25000, 50000, 10000, 25000][k] if k < 4 else 25000

    def wallet_uid(w):
        return RECR0 + w if w <= R else CONS0 + (w - R)

    def recharge_time(w, k):
        return datetime(2024, 1, 15) + days(k * 45 + hx(w, 703) % 30)

    PO_SUB = 3 * O

    def po_sub(pid, _):
        o, k, s, e = period_info(pid)
        p = lic_plan(o)
        return (recruiter_uid(o, 0), pid, pick(["razorpay", "payu", "stripe"], pid, 1), f"PG-SUB-{pid:010d}", p[2], p[3] or "INR",
                "paid", f"sub-{pid}", s - days(1))

    def po_recharge(i, _):
        w, k = (i - 1) // 5 + 1, (i - 1) % 5
        t = recharge_time(w, k)
        failed = k == 4
        return (wallet_uid(w), None, pick(["razorpay", "payu"], i, 2), f"PG-RCH-{i:010d}", recharge_amount(w, k), "INR",
                "failed" if failed else "paid", f"rch-{w}-{k}", None if failed else t)
    NPO = PO_SUB + 5 * W
    specs.append(Spec("payment_order", ["user_account_id", "subscription_period_id", "gateway_code", "gateway_reference", "amount",
                                        "currency_code", "payment_status", "idempotency_key", "paid_at"], [(PO_SUB, po_sub), (5 * W, po_recharge)]))

    def inv_sub(pid, iid):
        o, k, s, e = period_info(pid)
        p = lic_plan(o)
        return (pid, f"INV-{iid:010d}", s - days(1), p[2], p[3] or "INR", "issued")

    def inv_rch(m, iid):
        w, k = (m - 1) // 4 + 1, (m - 1) % 4
        return (PO_SUB + (w - 1) * 5 + k + 1, f"INV-{iid:010d}", recharge_time(w, k), recharge_amount(w, k), "INR", "issued")
    specs.append(Spec("invoice", ["payment_order_id", "invoice_number", "issued_at", "total_amount", "currency_code", "invoice_status"],
                      [(PO_SUB, inv_sub), (4 * W, inv_rch)]))

    def refund_row(m, _):
        o = m * 10
        pid = (o - 1) * 3 + 3
        _o, _k, s, e = period_info(pid)
        p = lic_plan(o)
        return (pid, f"RF-{m:09d}", round(float(p[2]) * 0.5, 2) if float(p[2]) > 0 else 1, p[3] or "INR", "processed",
                s + days(100), s + days(105))
    specs.append(Spec("payment_refund", ["payment_order_id", "gateway_refund_reference", "refund_amount", "currency_code", "refund_status",
                                         "requested_at", "processed_at"], [(O // 10, refund_row)]))

    def wallet_row(w, _):
        return (wallet_uid(w), "INR", "active")
    specs.append(Spec("wallet", ["user_account_id", "currency_code", "wallet_status"], [(W, wallet_row)]))

    DL = Pattern([0, 1, 0, 0, 1, 0, 1, 0, 0, 0])     # 0.3 downloads per candidate; never for blockers (c % 10 == 0)
    ND_L = DL.total(C)

    def dl_info(d):
        c, _k = DL.locate(d)
        if hx(d, 801) % 10 < 8:
            o = skew_org(d, 802)
            uid = recruiter_uid(o, hx(d, 803) % 3)
            w = uid - RECR0
        else:
            o = None
            uid = CONS0 + 1 + hx(d, 804) % K
            w = R + (uid - CONS0)
        return c, uid, o, w, dt_between(d, 805, datetime(2024, 7, 1), REF_NOW)

    L_CRED = 4 * W
    L_DL0, L_OB0 = L_CRED, L_CRED + ND_L
    L_JOB0 = L_OB0 + OB
    L_REV0 = L_JOB0 + J

    def led_credit(m, lid):
        w, k = (m - 1) // 4 + 1, (m - 1) % 4
        return (w, "credit", recharge_amount(w, k), "INR", "payment_order", PO_SUB + (w - 1) * 5 + k + 1, f"led-rch-{w}-{k}", None,
                recharge_time(w, k))

    def led_dl(d, lid):
        c, uid, o, w, t = dl_info(d)
        return (w, "debit", 50, "INR", "profile_download_history", d, f"led-dl-{d}", None, t)

    def led_ob(b, lid):
        o, u = ob_info(b)
        return (u - RECR0, "debit", 125, "INR", "outreach_batch", b, f"led-ob-{b}", None, dt_between(b, 2, datetime(2024, 3, 1), REF_NOW))

    def led_job(j, lid):
        return (job_creator(j) - RECR0, "debit", 100, "INR", "job_requirement", j, f"led-job-{j}", None, job_created(j))

    def led_rev(m, lid):
        d = m * 100
        c, uid, o, w, t = dl_info(d)
        return (w, "reversal", 50, "INR", "profile_download_history", d, f"led-rev-{d}", L_DL0 + d, t + days(1))
    specs.append(Spec("wallet_ledger", ["wallet_id", "entry_type", "amount", "currency_code", "reference_type", "reference_id",
                                        "idempotency_key", "original_entry_id", "entry_time"],
                      [(L_CRED, led_credit), (ND_L, led_dl), (OB, led_ob), (J, led_job), (ND_L // 100, led_rev)]))

    def cc_dl(d, _):
        c, uid, o, w, t = dl_info(d)
        return (w, uid, "profile_download", 10, "profile_download_history", d, t)

    def cc_ob(b, _):
        o, u = ob_info(b)
        return (u - RECR0, u, "bulk_outreach", 25, "outreach_batch", b, dt_between(b, 2, datetime(2024, 3, 1), REF_NOW))

    def cc_job(j, _):
        return (job_creator(j) - RECR0, job_creator(j), "job_posting", 20, "job_requirement", j, job_created(j))
    specs.append(Spec("credit_consumption", ["wallet_id", "actor_user_id", "usage_type", "credits_used", "reference_type", "reference_id",
                                             "consumed_at"], [(ND_L, cc_dl), (OB, cc_ob), (J, cc_job)]))

    def pdh_row(d, _):
        c, uid, o, w, t = dl_info(d)
        return (c, uid, o, L_DL0 + d, t, pick(["shortlisting", "client submission", "interview preparation"], d, 1))
    specs.append(Spec("profile_download_history", ["candidate_profile_id", "actor_user_id", "organisation_id", "wallet_ledger_id",
                                                   "downloaded_at", "purpose"], [(ND_L, pdh_row)]))

    PV = Pattern([1, 0, 2, 1, 1, 1, 0, 2, 2, 0])

    def pv_row(i, _):
        c, _k = PV.locate(i)
        viewer = recruiter_uid(skew_org(i, 1), hx(i, 2) % 3) if hx(i, 3) % 10 < 8 else CONS0 + 1 + hx(i, 4) % K
        return (c, viewer, dt_between(i, 5, datetime(2024, 1, 1), REF_NOW), pick(["search", "application", "recommendation", "outreach"], i, 6))
    specs.append(Spec("profile_view_history", ["candidate_profile_id", "viewer_user_id", "viewed_at", "source_code"], [(PV.total(C), pv_row)]))

    # ---------- preferences, notifications, community ----------
    def pref_row(u, _):
        return (u, lang_pick(u, 1), wp([("public", 60), ("limited", 25), ("private", 15)])(u, 13) if u <= C else "limited",
                True, hx(u, 2) % 3 == 0, hx(u, 3) % 4 != 0,
                json.dumps({"show_phone": hx(u, 4) % 2 == 0, "show_email": False, "searchable": hx(u, 5) % 10 != 0}))
    specs.append(Spec("user_preference", ["user_account_id", "language_id", "profile_visibility", "email_enabled", "sms_enabled",
                                          "push_enabled", "privacy_settings"], [(U, pref_row)]))

    JAL = Pattern([1, 0, 1, 0, 0])

    def jal_row(i, _):
        c, _k = JAL.locate(i)
        r = cand_role(c)
        return (c, role_name[r], cand_city(c), r, pick(["daily", "daily", "weekly", "instant"], i, 1), hx(i, 2) % 10 != 0)
    specs.append(Spec("job_alert_preference", ["user_account_id", "keyword", "city_id", "job_role_id", "frequency_code", "is_active"],
                      [(JAL.total(C), jal_row)]))

    NN = max(100, C // 10)

    def notif_row(n, _):
        typ = pick(["job_alert", "application_update", "interview_reminder", "profile_view", "wallet_low_balance", "system_announcement"], n, 1)
        lid = lang_pick(n, 2)
        return (typ, f"{typ.replace('_', ' ').title()} #{n}", json.dumps({"template": typ, "ref": n}), lid)
    specs.append(Spec("notification", ["notification_type", "title", "payload", "language_id"], [(NN, notif_row)]))

    def ndel_row(i, _):
        n = (i - 1) % NN + 1
        u = hx(i, 1) % U + 1
        st = wp([("delivered", 78), ("failed", 5), ("queued", 7), ("bounced", 2), ("read", 8)])(i, 2)
        q_ = dt_between(i, 3, datetime(2024, 1, 1), REF_NOW)
        return (n, u, pick(["email_provider", "sms_provider", "push_service", "whatsapp_provider"], i, 4), st, f"PRV-{i:010d}",
                1 + (hx(i, 5) % 3 if st == "failed" else 0), q_, q_ + timedelta(seconds=5 + hx(i, 6) % 600) if st in ("delivered", "read") else None)
    specs.append(Spec("notification_delivery", ["notification_id", "user_account_id", "provider_code", "delivery_status", "provider_reference",
                                                "attempt_count", "queued_at", "delivered_at"], [(2 * C, ndel_row)]))

    NCP = max(50, C // 10)

    def cpost_row(p, _):
        u = hx(p, 1) % U + 1
        lid = lang_pick(p, 2)
        text = {lang.get("hi"): "आज मेरा इंटरव्यू अच्छा गया! सभी को धन्यवाद।",
                lang.get("te"): "ఈరోజు నా ఇంటర్వ్యూ బాగా జరిగింది! అందరికీ ధన్యవాదాలు."}.get(
            lid, pick(["Just cleared my first technical interview!", "Any tips for a fresher looking for data analyst roles?",
                       "We are hiring warehouse associates in Hyderabad.", "Completed my cloud certification today.",
                       "How do you prepare for HR rounds?"], p, 3))
        return (u, text, lid, wp([("published", 90), ("hidden", 5), ("removed", 5)])(p, 4))
    specs.append(Spec("community_post", ["user_account_id", "post_text", "content_language_id", "post_status"], [(NCP, cpost_row)]))
    rstride = max(1, U // 3)

    def creact_row(i, _):
        p, k = (i - 1) // 3 + 1, (i - 1) % 3
        u = (hx(p, 5) + k * rstride) % U + 1
        return (p, u, pick(["like", "celebrate", "insightful", "support"], i, 1))
    specs.append(Spec("community_reaction", ["community_post_id", "user_account_id", "reaction_type"], [(3 * NCP, creact_row)]))

    NST = max(20, C // 20)

    def ticket_row(t, _):
        u = hx(t, 1) % U + 1
        st = wp([("open", 20), ("in_progress", 15), ("resolved", 55), ("closed", 10)])(t, 2)
        created = dt_between(t, 3, datetime(2024, 1, 1), REF_NOW)
        return (u, pick(["Cannot log in on new device", "Payment deducted but credits not added", "Unable to upload resume",
                         "Remove my profile", "Company verification pending", "Gig payout mismatch"], t, 4),
                "Please help with this issue. Details are in the subject.", st, pick(["low", "normal", "normal", "high", "urgent"], t, 5),
                ADM0 + 3 + hx(t, 6) % 18, created + days(1 + hx(t, 7) % 10) if st in ("resolved", "closed") else None, created)
    specs.append(Spec("support_ticket", ["user_account_id", "subject", "description", "ticket_status", "priority_code",
                                         "assigned_to_user_id", "resolved_at", "created_at"], [(NST, ticket_row)]))

    NRF = max(20, C // 10)

    def ref_row(m, _):
        referrer = hx(m, 1) % C + 1
        st = wp([("created", 30), ("registered", 40), ("hired", 10), ("expired", 20)])(m, 2)
        referred = (hx(m, 3) % C + 1) if st in ("registered", "hired") else None
        if referred == referrer:
            referred = referrer % C + 1
        return (referrer, referred, f"REF{referrer:07d}", st, dt_between(m, 4, datetime(2024, 1, 1), REF_NOW))
    specs.append(Spec("referral_event", ["referrer_user_id", "referred_user_id", "referral_code", "referral_status", "occurred_at"],
                      [(NRF, ref_row)]))

    # ---------- audit trail (append-only) ----------
    def aud_register(u, _):
        return (u, "user_account.register", "user_account", u, dt_between(u, 10, datetime(2021, 1, 1), datetime(2024, 6, 30)),
                ipv4(u, 11), "success", json.dumps({"channel": "web"}))

    def aud_download(d, _):
        c, uid, o, w, t = dl_info(d)
        return (uid, "candidate_profile.download", "candidate_profile", c, t, ipv4(d, 12), "success",
                json.dumps({"wallet_ledger_id": L_DL0 + d, "credits": 10}))

    def aud_devlimit(m, _):
        u = m * 50
        return (u, "session.device_limit_exceeded", "user_account", u, dt_between(m, 13, datetime(2026, 1, 1), REF_NOW),
                ipv4(m, 14), "rejected", json.dumps({"rule": "active_sessions >= max_devices_per_user"}))

    def aud_revoke(m, _):
        d = m * 33
        u, _k = DEV.locate(d)
        return (u, "device.revoke", "registered_device", d, datetime(2026, 1, 1) + days(hx(d, 15) % 300), ipv4(m, 16), "success", None)

    def aud_gig(m, _):
        q = m * 50
        return (recruiter_uid(gig_org(q), hx(q, 4) % 3), "gig_assignment.overlap_blocked", "gig_application",
                GAPP.first_id(q) + 5, gig_window(q)[0] - days(4), None, "rejected",
                json.dumps({"gig_worker_profile_id": q - 1, "conflicting_gig_request_id": q - 1}))

    def aud_block(m, _):
        return (ADM0 + 3 + (m % 18), "organisation.block", "organisation", m * 100, dt_between(m, 17, datetime(2025, 1, 1), REF_NOW),
                None, "success", None)
    specs.append(Spec("audit_event", ["actor_user_id", "action_code", "entity_name", "entity_id", "event_time", "ip_address", "outcome",
                                      "details"],
                      [(U, aud_register), (ND_L, aud_download), (U // 50, aud_devlimit), (ND // 33, aud_revoke),
                       (Q // 50, aud_gig), (O // 100, aud_block)]))

    NSE = max(20, C // 20)

    def err_row(e, _):
        return (pick(["DB_TIMEOUT", "PAYMENT_GATEWAY_5XX", "SMS_PROVIDER_DOWN", "IDV_SERVICE_TIMEOUT", "VALIDATION_ERROR", "NULL_REFERENCE"], e, 1),
                "Synthetic error for monitoring tests", pick(["api", "worker", "payments", "notifications", "search"], e, 2),
                dt_between(e, 3, datetime(2025, 1, 1), REF_NOW), token("corr", e)[:32])
    specs.append(Spec("system_error_log", ["error_code", "message", "component", "occurred_at", "correlation_id"], [(NSE, err_row)]))

    # ---------- integration boundaries ----------
    def ext_payment(m, _):
        return ("payment_gateway", f"evt_pay_{m:010d}", "payment.captured" if m <= PO_SUB or (m - PO_SUB) % 5 else "payment.failed",
                "processed", dt_between(m, 1, datetime(2024, 1, 1), REF_NOW), None, f"payment_order:{m}", None)

    def ext_gig(a, _):
        return ("gig_fulfilment", f"evt_gig_{a:010d}", "assignment.status_changed", "processed",
                dt_between(a, 2, datetime(2024, 1, 1), REF_NOW), None, f"gig_assignment:{a}", None)

    def ext_idv(i, _):
        failed = hx(i, 3) % 50 == 0
        return ("identity_service", f"evt_idv_{i:010d}", "verification.completed", "failed" if failed else "processed",
                dt_between(i, 4, datetime(2021, 1, 1), REF_NOW), None, f"identity_verification:{i}", "Timeout; retry scheduled" if failed else None)
    specs.append(Spec("external_event", ["source_system", "external_event_id", "event_type", "processing_status", "received_at",
                                         "processed_at", "payload_reference", "error_message"],
                      [(NPO, ext_payment), (NA, ext_gig), (IDV.total(C), ext_idv)]))

    def xref_job(j, _):
        return ("job_requirement", j, "legacy_ats", f"LEG-JOB-{j:08d}", job_created(j) - days(1), job_created(j))

    def xref_org(o, _):
        return ("organisation", o, "legacy_crm", f"LEG-ORG-{o:07d}", org_created(o), org_created(o) + days(1))
    specs.append(Spec("external_reference", ["entity_name", "internal_entity_id", "source_system", "external_id", "source_updated_at",
                                             "last_synced_at"], [(J, xref_job), (O, xref_org)]))

    def cdr_row(i, _):
        o, k = (i - 1) // 2 + 1, (i - 1) % 2
        if k == 0:
            return (o, "rating", "ReviewHub (synthetic)", f"RH-{o}", round(2.5 + (hx(i, 1) % 250) / 100, 2), None, None, None,
                    datetime(2026, 10, 1) + days(hx(i, 2) % 60))
        lo = 300000 + hx(i, 3) % 900000
        return (o, "salary", "SalaryScope (synthetic)", f"SS-{o}", None, lo, round(lo * 1.6, -3), "INR", datetime(2026, 10, 1) + days(hx(i, 2) % 60))
    specs.append(Spec("company_data_reference", ["organisation_id", "reference_type", "source_name", "source_reference", "rating_value",
                                                 "salary_min", "salary_max", "currency_code", "refreshed_at"], [(2 * O, cdr_row)]))

    NSS = max(20, C // 10)

    def share_row(m, _):
        return (hx(m, 1) % C + 1, "job_requirement", hx(m, 2) % J + 1, pick(["whatsapp", "linkedin_share", "x_share", "copy_link", "email"], m, 3),
                dt_between(m, 4, datetime(2024, 1, 1), REF_NOW))
    specs.append(Spec("social_share_event", ["user_account_id", "entity_type", "entity_id", "destination_code", "shared_at"], [(NSS, share_row)]))

    # ---------- analytics star schema ----------
    def djob_v1(j, _):
        r = job_role(j)
        o = job_org(j)
        changed = j % 10 == 0
        return (j, pick(SENIORITY, j, 8) + role_name[r], role_name[r], industry_name.get(org_industry(o)), emp_name.get(job_emp(j, 9)),
                job_created(j), job_change_dt(j) if changed else None, not changed)

    def djob_v2(m, _):
        j = m * 10
        r = job_role(j)
        o = job_org(j)
        return (j, "Senior " + role_name[r], role_name[r], industry_name.get(org_industry(o)), emp_name.get(job_emp(j, 9)),
                job_change_dt(j), None, True)
    specs.append(Spec("dim_job", ["job_requirement_id", "job_title", "job_role_name", "industry_name", "employment_type_name",
                                  "effective_from", "effective_to", "is_current"], [(J, djob_v1), (J // 10, djob_v2)], pk="job_key"))

    def dorg_row(o, _):
        return (o, org_name(o), industry_name.get(org_industry(o)), org_created(o), None, True)
    specs.append(Spec("dim_organisation", ["organisation_id", "organisation_name", "industry_name", "effective_from", "effective_to",
                                           "is_current"], [(O + I, dorg_row)], pk="organisation_key"))

    def dcand_row(c, _):
        em = cand_exp_months(c)
        band = "fresher" if em == 0 else "1-3 yrs" if em < 36 else "3-6 yrs" if em < 72 else "6+ yrs"
        return (c, band, city_name.get(cand_city(c)), cand_created(c), None, True)
    specs.append(Spec("dim_candidate", ["candidate_profile_id", "experience_band", "city_name", "effective_from", "effective_to", "is_current"],
                      [(C, dcand_row)], pk="candidate_key"))

    def fapp_row(a, _):
        c, j, st, applied = app_info(a)
        key = J + j // 10 if (j % 10 == 0 and applied >= job_change_dt(j)) else j
        return (a, date_key(applied), key, job_org(j), c, 1, st)
    specs.append(Spec("fact_application", ["application_id", "applied_date_key", "job_key", "organisation_key", "candidate_key",
                                           "application_count", "status_code"], [(A, fapp_row)]))

    def fgig_row(a, _):
        q, _k = ASSIGN.locate(a)
        s, e = gig_window(q)
        done = gig_completed_by_assignment(a)
        price = gig_price(q)
        return (a, date_key(e) if done else None, gig_org(q), price, round(price * (0.9 + (hx(a, 1) % 20) / 100), 2) if done else None, "INR", 1)
    specs.append(Spec("fact_gig", ["gig_assignment_id", "completed_date_key", "organisation_key", "estimated_amount", "actual_amount",
                                   "currency_code", "gig_count"], [(NA, fgig_row)]))

    return specs


# ----------------------------------------------------------------------------------
# Main flow
# ----------------------------------------------------------------------------------
def check_schema(cur, database, specs):
    cur.execute("SELECT TABLE_NAME, COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s", (database,))
    cols = {}
    for t, c in cur.fetchall():
        cols.setdefault(t, set()).add(c)
    missing_tables = [t for t in ALL_TABLES if t not in cols]
    if missing_tables:
        raise RuntimeError(f"These tables are missing in `{database}`: {missing_tables}. Load talentra_mysql8_schema.sql first.")
    for s in specs:
        miss = set([s.pk] + s.columns) - cols[s.name]
        if miss:
            raise RuntimeError(f"Schema mismatch in {s.name}; missing columns: {sorted(miss)}")


def run(args):
    plan = Plan(args.scale)
    password = os.environ.get("TALENTRA_DB_PASSWORD") or getpass.getpass("MySQL password (input stays hidden): ")
    conn, cur = connect(args, password)
    log = lambda m: print(m, flush=True)
    try:
        cur.execute("SELECT VERSION(), @@FOREIGN_KEY_CHECKS")
        ver, fk = cur.fetchone()
        log(f"Connected to MySQL {ver}, database `{args.database}` as {args.user}. Generator v{SCRIPT_VERSION}, scale {args.scale}")
        major = tuple(int(x) for x in ver.split("-")[0].split(".")[:3])
        if major < (8, 0, 16):
            raise RuntimeError("MySQL 8.0.16 or newer is required (CHECK constraints).")
        if int(fk) != 1:
            raise RuntimeError("Foreign-key checks are OFF. Turn them ON before running this generator.")

        mst = master_status(cur)
        cur.execute("SELECT id FROM country WHERE country_code='IN'")
        r = cur.fetchone()
        plan.country_in_id = r[0] if r else 1
        pools = load_pools(cur, simulate_empty=True)
        specs = build_specs(plan, pools)
        check_schema(cur, args.database, specs)

        if args.verify:
            return verify(cur, specs, plan)

        # Existing-data checks
        ua_count, ua_max = table_count(cur, "user_account")
        if ua_count:
            probe_ids = sorted({1, min(ua_max, specs[0].total)})
            cur.execute("SELECT id, email FROM user_account WHERE id IN (%s)" % ",".join(str(x) for x in probe_ids))
            found = dict(cur.fetchall())
            mism = [x for x in probe_ids if found.get(x) != specs[0].row(x)[0]]
            row = (found.get(mism[0]),) if mism else None
            if mism or ua_max > specs[0].total:
                raise RuntimeError(
                    "user_account already holds rows that were not made by this generator at this scale "
                    f"(user_account id {mism[0] if mism else ua_max} has email {row[0] if row else 'beyond target'!r}).\n"
                    "This is usually data from the old 5-table generator or a different --scale. "
                    "See the run steps: empty the database (or use a fresh one) before running this generator.")
            if not args.resume:
                raise RuntimeError("Tables already contain generated rows. Re-run with --resume to continue; nothing was deleted.")

        log("\nMaster/reference tables (filled only when empty):")
        for t, n in mst.items():
            log(f"  {t:<18} {n:>7} rows -> {'will be seeded' if n == 0 else 'kept as is'}")

        log("\nBulk tables (deterministic ids 1..N):")
        plan_rows = []
        total_todo = 0
        for s in specs:
            cnt, mx = table_count(cur, s.name, s.pk)
            if cnt and cnt != mx:
                raise RuntimeError(f"Cannot safely continue {s.name}: COUNT={cnt:,} but MAX({s.pk})={mx:,}. Rows were added outside this generator.")
            if cnt > s.total:
                raise RuntimeError(f"{s.name} has {cnt:,} rows, more than this scale's target {s.total:,}. Wrong --scale?")
            plan_rows.append((s, cnt + 1))
            total_todo += s.total - cnt
            log(f"  {s.name:<28} {cnt:>11,} / {s.total:>11,}")
        log(f"\nRows still to insert: {total_todo:,}")

        if args.preflight_only:
            log("\nPreflight passed. No rows were inserted.")
            return

        log("\nSeeding empty master tables...")
        seed_master(cur, conn, log)
        cur.execute("SELECT id FROM country WHERE country_code='IN'")
        r = cur.fetchone()
        if not r:
            raise RuntimeError("country table has no 'IN' row; organisation identifiers need it.")
        plan.country_in_id = r[0]
        pools = load_pools(cur)
        if not pools["city"]:
            log("  note: city table is empty, so city columns will be NULL")
        specs = build_specs(plan, pools)
        check_schema(cur, args.database, specs)

        t_all = time.time()
        for s in specs:
            cnt, mx = table_count(cur, s.name, s.pk)
            if cnt >= s.total:
                continue
            sql = s.sql()
            t0 = time.time()
            last_print = 0.0
            lo = cnt + 1
            while lo <= s.total:
                hi = min(lo + args.batch_size - 1, s.total)
                rows = [(rid,) + s.row(rid) for rid in range(lo, hi + 1)]
                cur.executemany(sql, rows)
                conn.commit()
                now = time.time()
                if now - last_print > 5 or hi == s.total:
                    rate = (hi - cnt) / max(0.001, now - t0)
                    log(f"  {s.name}: {hi:,}/{s.total:,}  ({rate:,.0f} rows/s)")
                    last_print = now
                lo = hi + 1
            log(f"{s.name} complete in {time.time() - t0:.1f}s")
        log(f"\nALL TABLES COMPLETE in {(time.time() - t_all) / 60:.1f} min")
        verify(cur, specs, plan)
        log("No rows were updated or deleted. Existing master/reference rows were left as they were.")
    finally:
        cur.close()
        conn.close()


def verify(cur, specs, plan):
    print("\nROW COUNTS (actual / target)")
    bad = 0
    for s in specs:
        cnt, _ = table_count(cur, s.name, s.pk)
        flag = "" if cnt == s.total else "   <-- not complete"
        bad += cnt != s.total
        print(f"  {s.name:<28} {cnt:>11,} / {s.total:>11,}{flag}")
    checks = [
        ("Gig assignments that overlap for the same worker (must be 0)",
         """SELECT COUNT(*) FROM gig_assignment a1 JOIN gig_application p1 ON p1.id=a1.gig_application_id JOIN gig_request r1 ON r1.id=p1.gig_request_id
            JOIN gig_application p2 ON p2.gig_worker_profile_id=p1.gig_worker_profile_id AND p2.id<>p1.id
            JOIN gig_assignment a2 ON a2.gig_application_id=p2.id JOIN gig_request r2 ON r2.id=p2.gig_request_id
            WHERE r1.starts_at < r2.ends_at AND r2.starts_at < r1.ends_at"""),
        ("Overlapping subscription periods on one licence (must be 0)",
         """SELECT COUNT(*) FROM subscription_period a JOIN subscription_period b ON a.subscription_licence_id=b.subscription_licence_id AND a.id<b.id
            WHERE a.starts_at < b.ends_at AND b.starts_at < a.ends_at"""),
        ("Wallets with a negative ledger balance (must be 0)",
         """SELECT COUNT(*) FROM (SELECT wallet_id, SUM(CASE WHEN entry_type IN ('credit','reversal') THEN amount ELSE -amount END) bal
            FROM wallet_ledger GROUP BY wallet_id HAVING bal < 0) x"""),
        ("Users with more active sessions than their licence allows (must be 0)",
         """SELECT COUNT(*) FROM (SELECT s.user_account_id, COUNT(*) n, MAX(l.max_devices_per_user) lim FROM user_session s
            JOIN licence_seat ls ON ls.user_account_id=s.user_account_id AND ls.released_at IS NULL
            JOIN subscription_licence l ON l.id=ls.subscription_licence_id
            WHERE s.ended_at IS NULL AND s.revoked_at IS NULL GROUP BY s.user_account_id HAVING n > lim) x"""),
        ("Sourcing requests on jobs NOT open to consultants (must be 0)",
         "SELECT COUNT(*) FROM sourcing_request s JOIN job_requirement j ON j.id=s.job_requirement_id WHERE j.consultant_open=0"),
        ("Profile views by a party the candidate blocked (must be 0)",
         """SELECT COUNT(*) FROM profile_view_history v JOIN block_list b ON b.blocker_user_id=v.candidate_profile_id
            AND b.blocked_user_id=v.viewer_user_id"""),
        ("Applications to draft (unpublished) jobs (must be 0)",
         "SELECT COUNT(*) FROM job_application a JOIN job_requirement j ON j.id=a.job_requirement_id WHERE j.publish_state='unpublished'"),
        ("Recruiters holding a candidate-registration permission (must be 0)",
         """SELECT COUNT(*) FROM role_permission rp JOIN access_role r ON r.id=rp.access_role_id JOIN permission p ON p.id=rp.permission_id
            WHERE r.role_code='recruiter' AND p.permission_code='candidate.register_on_behalf'"""),
        ("Likely duplicate candidates: same name, birth date and city (info)",
         """SELECT COUNT(*) FROM (SELECT first_name, last_name, date_of_birth, current_city_id FROM candidate_profile
            WHERE date_of_birth IS NOT NULL GROUP BY first_name, last_name, date_of_birth, current_city_id HAVING COUNT(*) > 1) x"""),
        ("Candidate profiles with non-Latin (multilingual) names (info)",
         "SELECT COUNT(*) FROM candidate_profile WHERE first_name REGEXP '[^ -~]'"),
        ("Application status distribution (info)",
         "SELECT GROUP_CONCAT(CONCAT(application_status,'=',n) ORDER BY n DESC) FROM (SELECT application_status, COUNT(*) n FROM job_application GROUP BY application_status) x"),
    ]
    print("\nINTEGRITY CHECKS")
    for label, sql in checks:
        try:
            cur.execute(sql)
            print(f"  {label}: {cur.fetchone()[0]}")
        except Exception as exc:              # a check must never stop the run
            print(f"  {label}: could not run ({exc})")
    print("\nVerify finished." + ("" if not bad else f" {bad} table(s) are not complete yet; re-run with --resume."))


def main():
    p = argparse.ArgumentParser(description="Seed ALL Talentra tables with deterministic synthetic data")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=3306)
    p.add_argument("--user", default="talentra_seed")
    p.add_argument("--database", default="talentra")
    p.add_argument("--scale", type=float, default=1.0, help="1.0 = laptop-scale docket volumes; use 0.001 for a smoke test")
    p.add_argument("--batch-size", type=int, default=5000, help="Rows per commit (500-20000); default 5000")
    p.add_argument("--resume", action="store_true", help="Continue a stopped run (same --scale and --database)")
    p.add_argument("--preflight-only", action="store_true", help="Check connection, schema and plan; insert nothing")
    p.add_argument("--verify", action="store_true", help="Print row counts and integrity checks; insert nothing")
    args = p.parse_args()
    if not 0.0001 <= args.scale <= 1.0:
        p.error("--scale must be between 0.0001 and 1.0")
    if not 500 <= args.batch_size <= 20000:
        p.error("--batch-size must be between 500 and 20000")
    try:
        run(args)
    except KeyboardInterrupt:
        print("\nSTOPPED by Ctrl+C. Committed batches are kept. Re-run the same command with --resume.", file=sys.stderr)
        sys.exit(2)
    except Exception as exc:
        print(f"\nSTOPPED SAFELY: {exc}", file=sys.stderr)
        print("Committed batches remain in the database. Fix the message above, then re-run with --resume.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
