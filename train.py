"""
train.py
Trains a scikit-learn classifier (one-hot + Logistic Regression) to predict a risk
category (Low/Medium/High) from scenario attributes, then saves the
model and the fitted categorical encoders for reuse at inference time.

Run:  python -m src.ml.train   (from the project root)
"""
import sys
import os
import pandas as pd
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from config import (
    SYNTHETIC_DATA_PATH, MODEL_PATH, ENCODERS_PATH, RANDOM_STATE,
)

FEATURE_COLUMNS = [
    "data_type", "recipient_type", "purpose", "location",
    "retention_period", "consent_status",
]


def load_or_generate_data():
    if not os.path.exists(SYNTHETIC_DATA_PATH):
        from data.generate_data import generate
        df = generate()
        os.makedirs(os.path.dirname(SYNTHETIC_DATA_PATH), exist_ok=True)
        df.to_csv(SYNTHETIC_DATA_PATH, index=False)
    return pd.read_csv(SYNTHETIC_DATA_PATH)


def main():
    df = load_or_generate_data()

    encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    X = encoder.fit_transform(df[FEATURE_COLUMNS])
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )

    clf = LogisticRegression(C=0.1, max_iter=5000, random_state=RANDOM_STATE)
    clf.fit(X_train, y_train)

    preds = clf.predict(X_test)
    print("Accuracy:", accuracy_score(y_test, preds))
    print(classification_report(y_test, preds))

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(clf, MODEL_PATH)
    joblib.dump(encoder, ENCODERS_PATH)
    print(f"Saved model to {MODEL_PATH}")
    print(f"Saved encoder to {ENCODERS_PATH}")


if __name__ == "__main__":
    main()
