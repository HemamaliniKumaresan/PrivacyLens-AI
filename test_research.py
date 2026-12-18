import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import numpy as np
from research import space_gt as G
from research.models import rule_features
from research.conformal import conformal_sets, evaluate_sets
from research import counterfactual as CF
from src.rules.policy_engine import PolicyEngine
from src.utils.schema import Scenario


def test_vectorised_rules_match_policy_engine():
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(G._SPACE), 300)
    df = G._SPACE.iloc[idx].reset_index(drop=True)
    _, score = rule_features(df)
    eng = PolicyEngine()
    for i, row in df.iterrows():
        s = Scenario(row.data_type, row.recipient_type, row.purpose, row.location,
                     row.retention_period, row.consent_status)
        assert eng.evaluate(s)[0] == score[i]


def test_ground_truth_is_not_the_rule_engine():
    _, score = rule_features(G._SPACE)
    lvl_rules = np.where(score <= 33, 0, np.where(score <= 66, 1, 2))
    lvl_true = G.true_level_from_z(G._Z)
    agree = np.mean(lvl_rules == lvl_true)
    assert 0.4 < agree < 0.95          # informative but misspecified


def _sim(n, rng):
    P = rng.dirichlet([1.2, 1.0, 1.4], size=n)
    y = np.array([rng.choice(3, p=p) for p in P])
    return P, y


def test_conformal_marginal_and_class_conditional_coverage():
    rng = np.random.default_rng(1)
    Pc, yc = _sim(3000, rng); Pt, yt = _sim(6000, rng)
    a = 0.1
    r = evaluate_sets(conformal_sets(Pc, yc, Pt, a), yt, Pt)
    assert r["Coverage"] >= 1 - a - 0.02
    r2 = evaluate_sets(conformal_sets(Pc, yc, Pt, a, mondrian=True), yt, Pt)
    assert r2["Coverage (true High)"] >= 1 - a - 0.03


def test_exact_counterfactual_never_costlier_than_greedy():
    rng = np.random.default_rng(2)
    w = CF.COST_PROFILES["uniform"]
    checked = 0
    for _ in range(25):
        ph = rng.random(G.NC) ** 2
        c0 = int(rng.integers(0, G.NC))
        ex = CF.exact_min_cost(ph, c0, w, 0.2)
        gr = CF.greedy(ph, c0, w, 0.2)
        if gr is not None:
            assert ex is not None
            assert CF._cost_row(c0, w)[ex] <= CF._cost_row(c0, w)[gr] + 1e-9
            checked += 1
    assert checked > 0


def test_enforcement_validation_runs_and_produces_scores():
    from research.enforcement_cases import CASES
    from src.core.risk_engine import HybridRiskEngine
    engine = HybridRiskEngine()
    assert len(CASES) >= 10
    scores = [engine.assess(c["scenario"])["final_score"] for c in CASES]
    assert all(0 <= s <= 100 for s in scores)
    assert len(set(scores)) > 1   # cases are not all mapped to an identical scenario
