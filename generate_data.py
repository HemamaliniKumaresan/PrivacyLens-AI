"""
generate_data.py
Generates a synthetic labelled dataset of privacy data-sharing scenarios.

Why synthetic data: real-world scenario-level privacy incident data with
ground-truth risk labels is not publicly available at scale, so for a
dissertation-stage system we synthesise scenarios by (a) sampling
combinations of context attributes and (b) deriving a noisy risk label
from domain heuristics loosely aligned with the rule engine, plus random
label noise, so the ML model learns a *generalisable pattern* rather than
just memorising the rule engine (which would defeat the point of a
hybrid system). Document this limitation in your Review-2 report.
"""
import sys
import os
import random
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import (
    DATA_TYPES, RECIPIENT_TYPES, PURPOSES, LOCATIONS, RETENTION_PERIODS,
    CONSENT_STATUS, HIGH_SENSITIVITY_DATA, HIGH_RISK_RECIPIENTS,
    HIGH_RISK_PURPOSES, CROSS_BORDER_RISK_LOCATIONS, LONG_RETENTION,
    LOW_CONSENT, SYNTHETIC_DATA_PATH, RANDOM_STATE,
)

random.seed(RANDOM_STATE)


def heuristic_risk_probability(row):
    """Loosely-correlated ground truth generator (not identical to the
    rule engine's exact weights) so the ML model has genuine signal to
    learn rather than a perfect copy of the deterministic rules."""
    p = 0.08
    if row["data_type"] in HIGH_SENSITIVITY_DATA:
        p += 0.28
    if row["recipient_type"] in HIGH_RISK_RECIPIENTS:
        p += 0.22
    if row["purpose"] in HIGH_RISK_PURPOSES:
        p += 0.16
    if row["location"] in CROSS_BORDER_RISK_LOCATIONS:
        p += 0.14
    if row["retention_period"] in LONG_RETENTION:
        p += 0.10
    if row["consent_status"] in LOW_CONSENT:
        p += 0.20
    if row["data_type"] == "Children's Data":
        p += 0.15
    # random noise so it isn't a deterministic mirror of the rules
    p += random.uniform(-0.08, 0.08)
    return max(0.0, min(1.0, p))


def generate(n_rows: int = 12000) -> pd.DataFrame:
    rows = []
    for _ in range(n_rows):
        row = {
            "data_type": random.choice(DATA_TYPES),
            "recipient_type": random.choice(RECIPIENT_TYPES),
            "purpose": random.choice(PURPOSES),
            "location": random.choice(LOCATIONS),
            "retention_period": random.choice(RETENTION_PERIODS),
            "consent_status": random.choice(CONSENT_STATUS),
        }
        prob_high = heuristic_risk_probability(row)
        row["label"] = "High" if random.random() < prob_high else (
            "Medium" if random.random() < 0.5 else "Low"
        )
        # sharpen the boundary a bit: recompute properly with 3 classes
        if prob_high > 0.55:
            row["label"] = "High"
        elif prob_high > 0.28:
            row["label"] = "Medium"
        else:
            row["label"] = "Low"
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = generate()
    os.makedirs(os.path.dirname(SYNTHETIC_DATA_PATH), exist_ok=True)
    df.to_csv(SYNTHETIC_DATA_PATH, index=False)
    print(f"Wrote {len(df)} rows to {SYNTHETIC_DATA_PATH}")
    print(df["label"].value_counts())
