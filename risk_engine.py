"""
risk_engine.py
The "hybrid" fusion layer: combines the ML classifier's probability of
high risk with the rule engine's deterministic, citable score into one
final risk score, risk level, and human-readable explanation.

This is the central contribution referenced in the project title -
"context-aware" because the same data_type can score very differently
depending on recipient/purpose/location/retention/consent context.
"""
from config import ML_WEIGHT, RULE_WEIGHT, RISK_BANDS
from src.rules.policy_engine import PolicyEngine
from src.ml.classifier import RiskClassifier


class HybridRiskEngine:
    def __init__(self):
        self.policy_engine = PolicyEngine()
        self.classifier = RiskClassifier()

    def assess(self, scenario):
        rule_score, triggered_rules = self.policy_engine.evaluate(scenario)
        ml_label, ml_prob_high, class_probs = self.classifier.predict(scenario)

        ml_score = ml_prob_high * 100
        final_score = round(ML_WEIGHT * ml_score + RULE_WEIGHT * rule_score, 1)
        risk_level = self._band(final_score)

        explanation = self._build_explanation(
            final_score, risk_level, ml_label, class_probs, triggered_rules
        )

        return {
            "final_score": final_score,
            "risk_level": risk_level,
            "ml_score": round(ml_score, 1),
            "ml_predicted_label": ml_label,
            "ml_class_probabilities": {k: round(v * 100, 1) for k, v in class_probs.items()},
            "rule_score": rule_score,
            "triggered_rules": triggered_rules,
            "explanation": explanation,
        }

    def _band(self, score):
        # Bands are defined by their lower bounds so fractional scores such as
        # 33.4 or 66.2 cannot fall into a gap between (33, 34) and (66, 67).
        for low, _, label in reversed(RISK_BANDS):
            if score >= low:
                return label
        return RISK_BANDS[0][2]

    def _build_explanation(self, final_score, risk_level, ml_label, class_probs, triggered_rules):
        lines = [
            f"Overall risk: {risk_level} ({final_score}/100), blending the Logistic Regression "
            f"model's pattern-based estimate ({ml_label} most likely, "
            f"{class_probs.get('High', 0)*100:.0f}% probability of High risk) "
            f"with {len(triggered_rules)} principle-based rule(s)."
        ]
        for r in triggered_rules:
            lines.append(f"• {r['explanation']} [{r['regulation']}] (+{r['points']} pts)")
        if not triggered_rules:
            lines.append("• No explicit high-risk rule patterns were triggered for this context.")
        return lines
