"""
config.py
Central configuration: controlled vocabularies, weights, and thresholds
used across the rule engine, ML pipeline, and Streamlit UI.
Keeping these in one place makes the system easy to extend for the
dissertation write-up (e.g. adding new data types or regulations).
"""

# ---- Controlled vocabularies (drive the Streamlit dropdowns) ----

DATA_TYPES = [
    "Name", "Email Address", "Phone Number", "Home Address",
    "Aadhaar / National ID", "Passport / Travel ID", "PAN / Tax ID",
    "Financial / Bank Details",
    "Health / Medical Records", "Biometric Data (fingerprint/face)",
    "Location / GPS Data", "Browsing History", "Photos / Videos",
    "Login Credentials", "Sexual Orientation / Religion / Caste",
    "Genetic Data", "Children's Data",
]

# Frozen 16-type vocabulary used by the research benchmark (research/space_gt.py).
# The deployed prototype's DATA_TYPES grew by one entry ("Passport / Travel ID");
# the research scenario space (and the numbers in results/) deliberately did not,
# so the published experiments stay exactly reproducible.
RESEARCH_DATA_TYPES = [t for t in DATA_TYPES if t != "Passport / Travel ID"]

# Data types this PROTOTYPE treats as high-sensitivity when scoring. This is an
# author-defined grouping, not a legal classification. It is loosely inspired by
# the idea of "special categories" in GDPR Art.9, but it also includes items
# (national IDs, financial details) that Art.9 does not list, and India's DPDP
# Act, 2023 does not use an Art.9-style special-category scheme.
HIGH_SENSITIVITY_DATA = {
    "Health / Medical Records", "Biometric Data (fingerprint/face)",
    "Aadhaar / National ID", "Passport / Travel ID", "Genetic Data",
    "Sexual Orientation / Religion / Caste", "Children's Data",
    "Financial / Bank Details",
}
# Backwards-compatible alias (the research/ package imports this name).
SPECIAL_CATEGORY_DATA = HIGH_SENSITIVITY_DATA

RECIPIENT_TYPES = [
    "Government Agency", "Healthcare Provider", "Bank / Financial Institution",
    "Employer", "E-commerce Platform", "Social Media Platform",
    "Advertising / Marketing Company", "Third-Party Data Broker",
    "Educational Institution", "Unknown / Unspecified Third Party",
]

# Recipients considered inherently higher-risk once data leaves the
# original controller's hands.
HIGH_RISK_RECIPIENTS = {
    "Third-Party Data Broker", "Advertising / Marketing Company",
    "Unknown / Unspecified Third Party",
}

PURPOSES = [
    "Service Delivery", "Legal Compliance", "Fraud Prevention",
    "Marketing / Advertising", "Research / Analytics",
    "Product Personalization", "Reselling / Data Monetization",
    "Undisclosed / Unclear Purpose",
]

HIGH_RISK_PURPOSES = {
    "Marketing / Advertising", "Reselling / Data Monetization",
    "Undisclosed / Unclear Purpose", "Product Personalization",
}

LOCATIONS = [
    "Within India", "Within EU/EEA", "United States",
    "Other Country with Adequacy Agreement", "Other Country (no adequacy)",
    "Unknown Jurisdiction",
]

CROSS_BORDER_RISK_LOCATIONS = {
    "Other Country (no adequacy)", "Unknown Jurisdiction",
}

RETENTION_PERIODS = [
    "Single Use (deleted immediately)", "< 30 days", "30 days - 1 year",
    "1 - 5 years", "> 5 years", "Indefinite / Not Specified",
]

LONG_RETENTION = {"> 5 years", "Indefinite / Not Specified"}

CONSENT_STATUS = [
    "Explicit informed consent given",
    "Consent given via long/unread T&Cs",
    "Implied consent only",
    "No consent obtained",
]

LOW_CONSENT = {"Implied consent only", "No consent obtained"}

# ---- Scoring configuration ----

# Final score is a weighted blend of the ML model's predicted probability
# of high risk and the rule engine's deterministic score, both on 0-100.
ML_WEIGHT = 0.55
RULE_WEIGHT = 0.45

RISK_BANDS = [
    (0, 33, "Low"),
    (34, 66, "Medium"),
    (67, 100, "High"),
]

MODEL_PATH = "models/risk_classifier.joblib"
ENCODERS_PATH = "models/encoders.joblib"
SYNTHETIC_DATA_PATH = "data/synthetic_privacy_scenarios.csv"
LOG_PATH = "data/assessment_log.csv"

RANDOM_STATE = 42
