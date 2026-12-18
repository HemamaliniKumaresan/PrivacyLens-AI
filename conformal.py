"""
conformal.py
Split conformal prediction over the ordinal risk levels {Low, Medium, High}.

  * LAC   : marginal coverage >= 1 - alpha (finite-sample, exchangeable data)
  * Mondrian (class-conditional): coverage >= 1 - alpha *within each true class*
            -> in particular the guarantee for the TRUE-High class, i.e. the
            probability of not flagging a genuinely high-risk scenario.

Escalation policy ("send to human DPO review"): abstain when the prediction set
is not a singleton, or when the symbolic rule level and the model level are two
bands apart (Low vs High), i.e. the two knowledge sources flatly contradict.
"""
import numpy as np


def _qhat(scores, alpha):
    n = len(scores)
    k = min(int(np.ceil((n + 1) * (1 - alpha))), n)
    return np.sort(scores)[k - 1]


def conformal_sets(P_cal, y_cal, P_test, alpha, mondrian=False):
    if not mondrian:
        q = _qhat(1 - P_cal[np.arange(len(y_cal)), y_cal], alpha)
        return (1 - P_test) <= q
    sets = np.zeros_like(P_test, dtype=bool)
    for k in range(P_test.shape[1]):
        m = y_cal == k
        q = _qhat(1 - P_cal[m, k], alpha)
        sets[:, k] = (1 - P_test[:, k]) <= q
    return sets


def evaluate_sets(sets, y, P, rule_lvl=None, use_gate=False):
    n = len(y)
    covered = sets[np.arange(n), y]
    size = sets.sum(1)
    abstain = size != 1
    if use_gate and rule_lvl is not None:
        abstain = abstain | (np.abs(P.argmax(1) - rule_lvl) == 2)
    keep = ~abstain
    pred = P.argmax(1)
    return {
        "Coverage": float(covered.mean()),
        "Coverage (true High)": float(covered[y == 2].mean()),
        "Avg set size": float(size.mean()),
        "Abstention rate": float(abstain.mean()),
        "Selective accuracy": float((pred[keep] == y[keep]).mean()) if keep.any() else float("nan"),
        "Severe errors kept": float(np.mean((np.abs(pred - y) == 2)[keep])) if keep.any() else 0.0,
    }


def maxprob_abstention_curve(P, y, thresholds):
    """Baseline selective classifier: abstain when max probability < t."""
    conf, pred = P.max(1), P.argmax(1)
    out = []
    for t in thresholds:
        keep = conf >= t
        if keep.any():
            out.append((1 - keep.mean(), (pred[keep] == y[keep]).mean()))
    return out
