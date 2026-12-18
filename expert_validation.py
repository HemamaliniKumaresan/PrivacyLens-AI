"""
expert_validation.py
Real-world validation kit (the part that turns a simulation study into evidence).

Step 1  python -m research.expert_validation make-sheet --n 60
        -> results/expert_sheet.csv : stratified scenarios for 3+ raters to fill
           (Low / Medium / High in columns rater_1..rater_k). Raters never see
           the framework's output or the hidden labels.
Step 2  python -m research.expert_validation score --sheet results/expert_sheet.csv
        -> inter-rater agreement (mean pairwise quadratic-weighted Cohen's kappa,
           Fleiss' kappa) and framework-vs-expert-consensus agreement (median
           rating), with bootstrap 95% CI. Report all of it, including bad news.
"""
import argparse, os, sys
import numpy as np
import pandas as pd
from itertools import combinations
from sklearn.metrics import cohen_kappa_score

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
LEVELS = {"Low": 0, "Medium": 1, "High": 2}


def make_sheet(n, raters, out):
    from research import space_gt as G
    from research.models import rule_features
    rng = np.random.default_rng(2026)
    _, s = rule_features(G._SPACE)
    strat = np.digitize(G._Z, [G.T1, G.T2])
    take = []
    for k in range(3):
        pool = np.where(strat == k)[0]
        take += list(rng.choice(pool, n // 3, replace=False))
    rng.shuffle(take)
    df = G._SPACE.iloc[take].reset_index(drop=True)
    df.insert(0, "scenario_id", range(1, len(df) + 1))
    for r in range(1, raters + 1):
        df[f"rater_{r}"] = ""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Wrote {out} ({len(df)} scenarios). Fill rater columns with Low / Medium / High.")


def fleiss_kappa(M, k=3):
    n, N = M.shape[1], M.shape[0]
    counts = np.array([[np.sum(row == c) for c in range(k)] for row in M])
    p_j = counts.sum(0) / (N * n)
    P_i = ((counts ** 2).sum(1) - n) / (n * (n - 1))
    Pe = (p_j ** 2).sum()
    return float((P_i.mean() - Pe) / (1 - Pe)) if Pe < 1 else float("nan")


def score(sheet):
    from research.models import rule_features, rule_level
    from src.core.risk_engine import HybridRiskEngine
    from src.utils.schema import Scenario
    df = pd.read_csv(sheet)
    rcols = [c for c in df.columns if c.startswith("rater_")]
    R = df[rcols].replace(LEVELS).apply(pd.to_numeric, errors="coerce").dropna().astype(int)
    df = df.loc[R.index]; M = R.to_numpy()
    pair = [cohen_kappa_score(M[:, i], M[:, j], weights="quadratic") for i, j in combinations(range(M.shape[1]), 2)]
    print(f"Raters: {M.shape[1]} | scenarios: {len(M)}")
    print(f"Mean pairwise quadratic-weighted kappa: {np.mean(pair):.3f}")
    print(f"Fleiss' kappa: {fleiss_kappa(M):.3f}")
    consensus = np.median(M, axis=1).round().astype(int)
    eng = HybridRiskEngine()
    fw = np.array([LEVELS[eng.assess(Scenario(r.data_type, r.recipient_type, r.purpose, r.location,
                                              r.retention_period, r.consent_status))["risk_level"]]
                   for r in df.itertuples()])
    _, sc = rule_features(df); rl = rule_level(sc)
    rng = np.random.default_rng(0)
    for name, pred in [("Framework (current hybrid engine)", fw), ("Rules-only", rl)]:
        k = cohen_kappa_score(consensus, pred, weights="quadratic")
        boots = [cohen_kappa_score(consensus[i], pred[i], weights="quadratic")
                 for i in (rng.integers(0, len(M), len(M)) for _ in range(500))]
        print(f"{name} vs expert consensus: QW-kappa {k:.3f} "
              f"(95% CI {np.nanpercentile(boots, 2.5):.3f} to {np.nanpercentile(boots, 97.5):.3f}), "
              f"accuracy {np.mean(pred == consensus):.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make-sheet"); m.add_argument("--n", type=int, default=60)
    m.add_argument("--raters", type=int, default=3); m.add_argument("--out", default="results/expert_sheet.csv")
    s = sub.add_parser("score"); s.add_argument("--sheet", required=True)
    a = ap.parse_args()
    make_sheet(a.n, a.raters, a.out) if a.cmd == "make-sheet" else score(a.sheet)
