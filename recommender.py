"""
recommender.py
Actionable-output layer. For a scenario, it tries realistic mitigations one
at a time (stronger consent, shorter retention, keep data in India, narrower
purpose), re-scores each with the SAME hybrid engine, and ranks them by how
much risk they remove. Also returns a "apply all" what-if and a few static,
principle-based advice items that can't be re-scored.
"""
from dataclasses import replace

MITIGATIONS = [
    ("consent_status", "Explicit informed consent given",
     "Obtain explicit, informed consent before sharing (not implied or buried in T&Cs)."),
    ("retention_period", "< 30 days",
     "Cut the retention period to under 30 days, or delete after single use."),
    ("location", "Within India",
     "Keep the data inside India, or use a jurisdiction with an adequacy safeguard."),
    ("purpose", "Service Delivery",
     "Limit use to the service the person signed up for; drop marketing or resale use."),
]


def recommend(engine, scenario, base_result=None):
    base = base_result or engine.assess(scenario)
    base_score = base["final_score"]

    single = []
    for field, new_value, text in MITIGATIONS:
        if getattr(scenario, field) == new_value:
            continue
        new_result = engine.assess(replace(scenario, **{field: new_value}))
        drop = round(base_score - new_result["final_score"], 1)
        if drop >= 1:
            single.append({
                "field": field, "change_to": new_value, "advice": text,
                "new_score": new_result["final_score"],
                "new_level": new_result["risk_level"], "reduction": drop,
            })
    single.sort(key=lambda r: r["reduction"], reverse=True)

    combined = None
    if single:
        changes = {r["field"]: r["change_to"] for r in single}
        c = engine.assess(replace(scenario, **changes))
        combined = {"changes": changes, "new_score": c["final_score"],
                    "new_level": c["risk_level"],
                    "reduction": round(base_score - c["final_score"], 1)}

    return {"base_score": base_score, "base_level": base["risk_level"],
            "steps": single, "combined": combined,
            "static_advice": _static_advice(scenario)}


def _static_advice(s):
    from config import HIGH_SENSITIVITY_DATA, HIGH_RISK_RECIPIENTS
    tips = []
    if s.recipient_type in HIGH_RISK_RECIPIENTS:
        tips.append("Replace this recipient with a vetted processor under a written data "
                    "processing agreement (a common safeguard; cf. GDPR Art.28).")
    if s.data_type == "Aadhaar / National ID":
        tips.append("Share only a masked Aadhaar (last 4 digits) unless the full number is legally required.")
    if s.data_type == "Passport / Travel ID":
        tips.append("Share passport details only where a travel, visa or identity check needs them, "
                    "and prefer a redacted copy with the number and MRZ lines covered.")
    if s.data_type == "PAN / Tax ID":
        tips.append("Collect PAN only where a tax or KYC rule requires it, and store it encrypted.")
    if s.data_type in HIGH_SENSITIVITY_DATA:
        tips.append("Apply data minimisation: share only the fields the purpose needs, and tokenise or mask the rest.")
    return tips
