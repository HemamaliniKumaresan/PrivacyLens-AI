"""
policy_engine.py
Deterministic, explainable rule-based component of the hybrid framework.

These rules are a simplified, author-defined set INSPIRED BY widely used privacy
principles, such as those reflected in:
  - GDPR Art.5 (purpose limitation, data minimisation, storage limitation),
    Art.6-7 (lawful basis, consent), Art.8 (children), Art.9 (special categories),
    Art.28 (processors) and Ch.V (international transfers)
  - India's Digital Personal Data Protection (DPDP) Act, 2023
    (consent, children's data under s.9, cross-border provisions)

IMPORTANT: a triggered rule is a RISK FACTOR in a research prototype. It is not a
finding that any law has been breached, and it is not legal advice or a compliance
determination. The DPDP Act does not use GDPR Art.9's "special category" scheme; the
"high-sensitivity" grouping here (config.HIGH_SENSITIVITY_DATA) is the author's own.
"""
from config import (
    HIGH_SENSITIVITY_DATA, HIGH_RISK_RECIPIENTS, HIGH_RISK_PURPOSES,
    CROSS_BORDER_RISK_LOCATIONS, LONG_RETENTION, LOW_CONSENT,
)


class PolicyEngine:
    """Applies weighted, explainable rules to a Scenario and returns a
    score in [0, 100] plus the list of triggered rules (for the
    explanation panel in the UI)."""

    # Each rule: (condition_fn, points, explanation_template, regulation_ref)
    def __init__(self):
        self.rules = [
            self._rule_high_sensitivity,
            self._rule_high_risk_recipient,
            self._rule_high_risk_purpose,
            self._rule_cross_border,
            self._rule_long_retention,
            self._rule_low_consent,
            self._rule_sensitive_and_marketing_combo,
            self._rule_children_data,
        ]

    def evaluate(self, scenario):
        triggered = []
        total_points = 0
        for rule in self.rules:
            result = rule(scenario)
            if result is not None:
                points, explanation, ref = result
                total_points += points
                triggered.append({
                    "points": points,
                    "explanation": explanation,
                    "regulation": ref,
                })
        score = max(0, min(100, total_points))
        return score, triggered

    # ---- individual rules ----

    def _rule_high_sensitivity(self, s):
        if s.data_type in HIGH_SENSITIVITY_DATA:
            return (30,
                    f"'{s.data_type}' is grouped as high-sensitivity data in "
                    f"this prototype, which raises the baseline privacy "
                    f"exposure when it is shared.",
                    "Inspired by GDPR Art.9 (special categories); not a legal classification")
        return None

    def _rule_high_risk_recipient(self, s):
        if s.recipient_type in HIGH_RISK_RECIPIENTS:
            return (20,
                    f"Sharing with '{s.recipient_type}' reduces the sender's "
                    f"visibility into downstream use, which is an exposure factor.",
                    "Inspired by GDPR Art.28 (processor arrangements)")
        return None

    def _rule_high_risk_purpose(self, s):
        if s.purpose in HIGH_RISK_PURPOSES:
            return (15,
                    f"Purpose '{s.purpose}' may go beyond the data's likely "
                    f"original collection purpose (a purpose-limitation risk factor).",
                    "Inspired by GDPR Art.5(1)(b) - purpose limitation")
        return None

    def _rule_cross_border(self, s):
        if s.location in CROSS_BORDER_RISK_LOCATIONS:
            return (18,
                    f"Transfer to '{s.location}' has no assessed safeguard in "
                    f"this prototype's jurisdiction list (a cross-border risk factor).",
                    "Inspired by GDPR Ch.V (Arts.44-49) and DPDP Act, 2023 cross-border provisions")
        return None

    def _rule_long_retention(self, s):
        if s.retention_period in LONG_RETENTION:
            return (10,
                    f"Retention period '{s.retention_period}' is long relative "
                    f"to a storage-limitation principle.",
                    "Inspired by GDPR Art.5(1)(e) - storage limitation")
        return None

    def _rule_low_consent(self, s):
        if s.consent_status in LOW_CONSENT:
            return (20,
                    f"Consent basis ('{s.consent_status}') is weak or "
                    f"absent, which raises exposure for this disclosure.",
                    "Inspired by GDPR Art.6-7 and DPDP Act, 2023 consent provisions")
        return None

    def _rule_sensitive_and_marketing_combo(self, s):
        if s.data_type in HIGH_SENSITIVITY_DATA and s.purpose == "Marketing / Advertising":
            return (12,
                    "Combining high-sensitivity data with a marketing purpose "
                    "is a higher-exposure pattern than either alone.",
                    "Prototype combination rule (loosely inspired by GDPR Art.9 + Art.5(1)(b))")
        return None

    def _rule_children_data(self, s):
        if s.data_type == "Children's Data":
            return (15,
                    "Data about a minor is given extra weight in this "
                    "prototype, whatever the other context.",
                    "Inspired by GDPR Art.8 and DPDP Act, 2023 s.9 (children's data)")
        return None
