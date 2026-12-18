"""
enforcement_cases.py
Real, publicly reported GDPR enforcement actions, hand-mapped into the
framework's Scenario schema. Used to check whether the system's risk score
tracks REAL regulatory severity (fine size) — external validation that does
not depend on synthetic labels or human raters.

Mapping rule: each case is reduced to 6 categorical fields, so nuance is
lost. When a case involved multiple data types, we map to the single MOST
SENSITIVE type reported (stated as a policy, not decided per-case), which
likely UNDERSTATES true exposure. Where a fact (e.g. retention) was not
publicly reported, we use "Indefinite / Not Specified" rather than guess.
Amounts are as commonly reported in secondary sources (see `source`); verify
against the regulator's own decision before citing in a submission.

Scope limit: this set is GDPR-only. India's DPDP Act (2023) reached full
enforcement readiness only in 2026-2027 (Rules notified Nov 2025, Data
Protection Board operational, full enforcement 13 May 2027) and has, as of
this writing, no published penalty decisions with comparable case detail —
so no DPDP cases could be included. State this explicitly as a scope limit,
not a gap to paper over.

Excluded on purpose: pure security-breach cases (e.g. unauthorised access,
credential leaks) with no data-SHARING decision to model — out of scope for
a framework about scenario/context risk, not incident risk.
"""
from src.utils.schema import Scenario

# fields: data_type, recipient_type, purpose, location, retention_period, consent_status
CASES = [
    dict(name="Meta Platforms Ireland — EU-US transfers", year=2023, fine_eur_m=1200.0,
         violation="Cross-border transfer without adequate safeguards (post-Schrems II)",
         source="Irish DPC decision; widely reported e.g. gdprlocal.com, securiti.ai",
         scenario=Scenario("Browsing History", "Social Media Platform", "Service Delivery",
                            "Other Country (no adequacy)", "Indefinite / Not Specified",
                            "Consent given via long/unread T&Cs"),
         note="Broad platform/user data; mapped to closest single category (Browsing History)."),
    dict(name="TikTok Technology — EU-China transfers", year=2025, fine_eur_m=530.0,
         violation="Cross-border transfer to China without adequate safeguards",
         source="Irish DPC decision, May 2025; gdprlocal.com",
         scenario=Scenario("Browsing History", "Social Media Platform", "Service Delivery",
                            "Other Country (no adequacy)", "Indefinite / Not Specified",
                            "Consent given via long/unread T&Cs"),
         note="Largest cross-border transfer fine to date at time of writing."),
    dict(name="Amazon Europe Core — behavioural ads", year=2021, fine_eur_m=746.0,
         violation="Behavioural advertising without valid consent basis",
         source="Luxembourg CNPD; complydog.com summary",
         scenario=Scenario("Browsing History", "E-commerce Platform", "Marketing / Advertising",
                            "Within EU/EEA", "Indefinite / Not Specified", "Implied consent only"),
         note=""),
    dict(name="Meta Platforms Ireland — ads legal basis", year=2023, fine_eur_m=390.0,
         violation="Invalid legal basis (contract/consent) for behavioural advertising",
         source="Irish DPC, Jan 2023",
         scenario=Scenario("Browsing History", "Social Media Platform", "Marketing / Advertising",
                            "Within EU/EEA", "Indefinite / Not Specified", "Implied consent only"),
         note=""),
    dict(name="Instagram (Meta) — children's accounts", year=2022, fine_eur_m=405.0,
         violation="Public-by-default settings exposing children's contact info",
         source="Irish DPC, Sept 2022",
         scenario=Scenario("Children's Data", "Social Media Platform", "Product Personalization",
                            "Within EU/EEA", "Indefinite / Not Specified", "No consent obtained"),
         note=""),
    dict(name="TikTok Technology — children's accounts", year=2023, fine_eur_m=345.0,
         violation="Child accounts public by default; inadequate parental verification",
         source="Irish DPC, Sept 2023",
         scenario=Scenario("Children's Data", "Social Media Platform", "Product Personalization",
                            "Within EU/EEA", "Indefinite / Not Specified", "No consent obtained"),
         note=""),
    dict(name="WhatsApp Ireland — transparency", year=2021, fine_eur_m=225.0,
         violation="Insufficient transparency on data shared with other Meta companies",
         source="Irish DPC, Sept 2021",
         scenario=Scenario("Phone Number", "Social Media Platform", "Product Personalization",
                            "Within EU/EEA", "Indefinite / Not Specified",
                            "Consent given via long/unread T&Cs"),
         note="Core identifier for WhatsApp accounts; case centred on inter-company sharing."),
    dict(name="LinkedIn Ireland — ad profiling", year=2024, fine_eur_m=310.0,
         violation="Invalid legal basis for behavioural-analysis-based ad targeting",
         source="Irish DPC, Oct 2024",
         scenario=Scenario("Browsing History", "Social Media Platform", "Marketing / Advertising",
                            "Within EU/EEA", "Indefinite / Not Specified", "Implied consent only"),
         note=""),
    dict(name="Uber — driver data transfer to US", year=2024, fine_eur_m=290.0,
         violation="Cross-border transfer of driver data (incl. sensitive categories) without safeguards",
         source="Dutch DPA, Jan 2024",
         scenario=Scenario("Health / Medical Records", "Employer", "Service Delivery",
                            "Other Country (no adequacy)", "> 5 years",
                            "Consent given via long/unread T&Cs"),
         note="Reporting cites license, payment, location, medical and criminal records; "
              "mapped to the most sensitive category reported."),
    dict(name="Google — cookie consent", year=2021, fine_eur_m=150.0,
         violation="Cookie banners without an equally easy 'refuse' option",
         source="CNIL (France); reported in multiple fine-tracker summaries",
         scenario=Scenario("Browsing History", "Advertising / Marketing Company", "Marketing / Advertising",
                            "Within EU/EEA", "Indefinite / Not Specified", "Implied consent only"),
         note="Date as commonly reported; confirm exact CNIL decision date before citing."),
    dict(name="Shein (Infinite Styles) — cookie consent", year=2025, fine_eur_m=150.0,
         violation="Cookie consent failures",
         source="CNIL (France), 2025",
         scenario=Scenario("Browsing History", "E-commerce Platform", "Marketing / Advertising",
                            "Within EU/EEA", "Indefinite / Not Specified", "Implied consent only"),
         note=""),
    dict(name="H&M — employee data (Nuremberg)", year=2020, fine_eur_m=35.25,
         violation="Excessive, informally recorded employee data incl. health/personal details",
         source="Hamburg DPA, Oct 2020",
         scenario=Scenario("Health / Medical Records", "Employer", "Service Delivery",
                            "Within EU/EEA", "Indefinite / Not Specified", "No consent obtained"),
         note="Long-running informal retention was a specific aggravating finding."),
    dict(name="Criteo — ad-tech consent", year=2023, fine_eur_m=40.0,
         violation="Failures in obtaining valid consent for ad tracking as a data broker/processor",
         source="CNIL (France), 2023",
         scenario=Scenario("Browsing History", "Third-Party Data Broker", "Marketing / Advertising",
                            "Within EU/EEA", "Indefinite / Not Specified", "Implied consent only"),
         note=""),
]
