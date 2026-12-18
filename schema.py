"""
schema.py
Defines the Scenario dataclass: the single structured representation of
a "data-sharing situation" that flows through the rule engine, the ML
classifier, and the Streamlit UI. Keeping one shared schema avoids the
three components drifting out of sync.
"""
from dataclasses import dataclass, asdict


@dataclass
class Scenario:
    data_type: str
    recipient_type: str
    purpose: str
    location: str
    retention_period: str
    consent_status: str

    def to_dict(self):
        return asdict(self)

    def to_feature_row(self):
        """Return the dict shape expected by the ML feature pipeline."""
        return {
            "data_type": self.data_type,
            "recipient_type": self.recipient_type,
            "purpose": self.purpose,
            "location": self.location,
            "retention_period": self.retention_period,
            "consent_status": self.consent_status,
        }
