"""
classifier.py
Loads the trained model + encoder and exposes a simple predict_proba-style
API used by the hybrid risk engine.

Self-healing: if the saved model files are missing, or were created with a
different scikit-learn version and cannot be used on this computer, the
model is retrained automatically from the synthetic dataset and saved again.
"""
import os
import pandas as pd
import joblib

from config import MODEL_PATH, ENCODERS_PATH

FEATURE_COLUMNS = [
    "data_type", "recipient_type", "purpose", "location",
    "retention_period", "consent_status",
]


class RiskClassifier:
    def __init__(self):
        if not (os.path.exists(MODEL_PATH) and os.path.exists(ENCODERS_PATH)):
            self._train()
        try:
            self._load()
        except Exception:
            # Old / incompatible model files: retrain on this machine.
            self._train()
            self._load()

    def _train(self):
        from src.ml.train import main as train_main
        train_main()

    def _load(self):
        self.model = joblib.load(MODEL_PATH)
        self.encoder = joblib.load(ENCODERS_PATH)
        self.classes_ = list(self.model.classes_)
        # Sanity check: make one real prediction so a version mismatch fails now.
        sample = pd.DataFrame(
            [[cats[0] for cats in self.encoder.categories_]],
            columns=FEATURE_COLUMNS,
        )
        self.model.predict_proba(self.encoder.transform(sample))

    def predict(self, scenario):
        """Returns (predicted_label, prob_high, class_probabilities dict)."""
        row = pd.DataFrame([scenario.to_feature_row()])[FEATURE_COLUMNS]
        X = self.encoder.transform(row)
        proba = self.model.predict_proba(X)[0]
        class_probs = dict(zip(self.classes_, proba))
        predicted_label = self.classes_[proba.argmax()]
        prob_high = class_probs.get("High", 0.0)
        return predicted_label, prob_high, class_probs