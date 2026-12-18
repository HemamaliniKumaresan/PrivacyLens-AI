"""
space_gt.py
The full scenario space (16 x 10 x 8 x 6 x 6 x 4 = 147,456 scenarios) and a
HIDDEN ground-truth risk model used only to generate labels for experiments.

Design intent (important for the paper's validity section):
  * The ground truth contains interaction effects (e.g. sensitivity x consent,
    recipient x purpose) and legal-basis "relief" terms that the rule engine
    does NOT model, so the rules are a realistically MISSPECIFIED expert prior,
    not a copy of the labeller.
  * Observed labels = latent risk + annotator noise (sigma), thresholded into
    Low / Medium / High. `true_level` is the noise-free level, used to judge
    whether a recommended mitigation is *really* effective.
This is a controlled semi-synthetic benchmark; it is NOT a substitute for
expert-annotated data (see research/expert_validation.py).
"""
import numpy as np
import pandas as pd
from scipy.stats import norm
from config import (RESEARCH_DATA_TYPES as DATA_TYPES, RECIPIENT_TYPES, PURPOSES, LOCATIONS,
                    RETENTION_PERIODS, CONSENT_STATUS)

CONTEXT_ATTRS = ["recipient_type", "purpose", "location", "retention_period", "consent_status"]
ALL_ATTRS = ["data_type"] + CONTEXT_ATTRS
LISTS = {"data_type": DATA_TYPES, "recipient_type": RECIPIENT_TYPES, "purpose": PURPOSES,
         "location": LOCATIONS, "retention_period": RETENTION_PERIODS,
         "consent_status": CONSENT_STATUS}
NC = int(np.prod([len(LISTS[a]) for a in CONTEXT_ATTRS]))   # context combos per data type

SENS = {"Name": .05, "Email Address": .12, "Phone Number": .15, "Home Address": .30,
        "Aadhaar / National ID": .85, "PAN / Tax ID": .60, "Financial / Bank Details": .75,
        "Health / Medical Records": .85, "Biometric Data (fingerprint/face)": .95,
        "Location / GPS Data": .45, "Browsing History": .35, "Photos / Videos": .40,
        "Login Credentials": .90, "Sexual Orientation / Religion / Caste": .90,
        "Genetic Data": .98, "Children's Data": .80}
EXPO = {"Government Agency": .25, "Healthcare Provider": .15, "Bank / Financial Institution": .20,
        "Employer": .40, "E-commerce Platform": .35, "Social Media Platform": .55,
        "Advertising / Marketing Company": .80, "Third-Party Data Broker": .95,
        "Educational Institution": .20, "Unknown / Unspecified Third Party": .85}
PURP = {"Service Delivery": .05, "Legal Compliance": .10, "Fraud Prevention": .15,
        "Marketing / Advertising": .70, "Research / Analytics": .30,
        "Product Personalization": .50, "Reselling / Data Monetization": .95,
        "Undisclosed / Unclear Purpose": .80}
LOC = {"Within India": 0., "Within EU/EEA": .05, "United States": .35,
       "Other Country with Adequacy Agreement": .15, "Other Country (no adequacy)": .70,
       "Unknown Jurisdiction": .80}
RET = {"Single Use (deleted immediately)": 0., "< 30 days": .10, "30 days - 1 year": .30,
       "1 - 5 years": .55, "> 5 years": .80, "Indefinite / Not Specified": .95}
CONS = {"Explicit informed consent given": 0., "Consent given via long/unread T&Cs": .45,
        "Implied consent only": .70, "No consent obtained": 1.0}


def build_space():
    """Rows ordered so that row = data_type_index * NC + context_index."""
    idx = np.indices([len(LISTS[a]) for a in ALL_ATTRS]).reshape(len(ALL_ATTRS), -1)
    df = pd.DataFrame({a: np.array(LISTS[a], dtype=object)[idx[i]] for i, a in enumerate(ALL_ATTRS)})
    return df, idx


def latent_mean(df):
    s = df["data_type"].map(SENS).to_numpy(); e = df["recipient_type"].map(EXPO).to_numpy()
    p = df["purpose"].map(PURP).to_numpy(); l = df["location"].map(LOC).to_numpy()
    r = df["retention_period"].map(RET).to_numpy(); c = df["consent_status"].map(CONS).to_numpy()
    z = 2.2*s + 1.4*e + 1.2*p + 0.9*l + 0.8*r + 1.6*c
    z += 2.0*s*c + 1.5*s*e + 1.2*e*p + 1.0*s*l + 0.8*s*r
    z += 1.0 * (df["data_type"].eq("Children's Data").to_numpy() & (p > 0.4))
    z -= 1.0 * (df["purpose"].eq("Legal Compliance") & df["recipient_type"].eq("Government Agency")).to_numpy()
    z -= 0.8 * (df["purpose"].eq("Service Delivery") & df["consent_status"].eq(CONSENT_STATUS[0])
                & df["recipient_type"].eq("Healthcare Provider")).to_numpy()
    z -= 0.6 * (df["purpose"].eq("Fraud Prevention") & df["recipient_type"].eq("Bank / Financial Institution")).to_numpy()
    return z


_SPACE, _IDX = build_space()
_Z = latent_mean(_SPACE)
T1, T2 = np.quantile(_Z, [0.30, 0.68])        # fixed thresholds -> ~30/38/32 % classes


def true_level_from_z(z):
    return np.where(z < T1, 0, np.where(z < T2, 1, 2))


def sample_labels(z, sigma, rng):
    return true_level_from_z(z + rng.normal(0, sigma, size=len(z)))


def bayes_accuracy(z, sigma):
    """Best achievable accuracy given annotator noise (upper bound reference)."""
    p_low = norm.cdf((T1 - z) / sigma)
    p_high = 1 - norm.cdf((T2 - z) / sigma)
    p_med = np.clip(1 - p_low - p_high, 0, 1)
    return float(np.mean(np.max(np.vstack([p_low, p_med, p_high]), axis=0)))
