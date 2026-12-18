"""
enforcement_validation.py
External validation: does the system's risk score track REAL regulatory
severity? Runs every case in enforcement_cases.py through (a) the shipped
hybrid engine (src/core/risk_engine.py) and (b) the rules-only engine alone,
then reports Spearman rank correlation against log(fine amount).

This is a small-N (13), single-regulator (GDPR), non-random sample of
famous/well-documented cases — a plausibility check, not a statistical
proof. Report it as such.

Run:  python -m research.enforcement_validation
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from research.enforcement_cases import CASES
from src.core.risk_engine import HybridRiskEngine
from src.rules.policy_engine import PolicyEngine

OUT = "results"
os.makedirs(f"{OUT}/figures", exist_ok=True)


def main():
    engine = HybridRiskEngine()
    rules = PolicyEngine()
    rows = []
    for c in CASES:
        s = c["scenario"]
        hybrid = engine.assess(s)
        rule_score, _ = rules.evaluate(s)
        rows.append({
            "case": c["name"], "year": c["year"], "fine_eur_m": c["fine_eur_m"],
            "log10_fine": np.log10(c["fine_eur_m"]), "violation": c["violation"],
            "hybrid_score": hybrid["final_score"], "hybrid_level": hybrid["risk_level"],
            "rules_only_score": rule_score, "source": c["source"],
        })
    df = pd.DataFrame(rows).sort_values("fine_eur_m", ascending=False)
    df.to_csv(f"{OUT}/table6_enforcement_validation.csv", index=False)

    rho_h, p_h = spearmanr(df["hybrid_score"], df["log10_fine"])
    rho_r, p_r = spearmanr(df["rules_only_score"], df["log10_fine"])

    lines = [
        "## Table 6. External validation against real GDPR enforcement fines "
        f"(N={len(df)}, GDPR-only; see research/enforcement_cases.py for scope limits)",
        "",
        f"Spearman rho, hybrid engine score vs log10(fine): {rho_h:.3f} (p={p_h:.3f})",
        f"Spearman rho, rules-only score vs log10(fine): {rho_r:.3f} (p={p_r:.3f})",
        "",
        df[["case", "year", "fine_eur_m", "hybrid_score", "hybrid_level", "rules_only_score"]]
        .to_markdown(index=False),
    ]
    report = "\n".join(lines)
    open(f"{OUT}/table6_enforcement_validation.md", "w").write(report)
    print(report)

    plt.figure(figsize=(5.4, 4.0))
    plt.scatter(df["hybrid_score"], df["log10_fine"], color="#101B2E", s=32, label="cases")
    for _, r in df.iterrows():
        plt.annotate(r["case"].split(" —")[0], (r["hybrid_score"], r["log10_fine"]),
                    fontsize=6, xytext=(3, 3), textcoords="offset points")
    plt.xlabel("System hybrid risk score (0-100)")
    plt.ylabel("log10(reported fine, EUR millions)")
    plt.title(f"Score vs real fine severity (Spearman rho={rho_h:.2f})")
    plt.tight_layout(); plt.savefig(f"{OUT}/figures/fig_enforcement.png", dpi=200); plt.close()
    return df, rho_h, rho_r


if __name__ == "__main__":
    main()
