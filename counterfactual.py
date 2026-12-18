"""
counterfactual.py
Cost-constrained counterfactual mitigation search.

Problem: given a scenario the model flags as High risk, find the CHEAPEST set of
changes to the *mutable* context (recipient, purpose, location, retention,
consent; the data type itself is fixed) so that the model's P(High) <= tau.

Because the context space is small (11,520 combinations per data type), the
optimum is found EXACTLY by scoring every candidate from a precomputed table
of model outputs over the whole space -> no heuristic, provably minimum cost
under the chosen cost profile. Compared against:
  * Greedy       : repeatedly applies the best single-attribute change
                    (the strategy of the first version of this project)
  * Random search: best of 200 random candidates
  * Oracle       : exact optimum w.r.t. the hidden TRUE risk (upper bound)
Effectiveness is judged on the hidden ground truth (true validity), not only on
the model's own opinion.
"""
import numpy as np
from research.space_gt import CONTEXT_ATTRS, LISTS, NC

DIMS = [len(LISTS[a]) for a in CONTEXT_ATTRS]
CTX_IDX = np.indices(DIMS).reshape(len(DIMS), -1)          # (5, NC)
COST_PROFILES = {
    "organisational": np.array([5., 4., 3., 1., 1.]),       # recipient, purpose, location, retention, consent
    "uniform": np.ones(5),
}


def _cost_row(c0, w):
    return ((CTX_IDX != CTX_IDX[:, [c0]]) * w[:, None]).sum(0)


def _nchanges(c0):
    return (CTX_IDX != CTX_IDX[:, [c0]]).sum(0)


def exact_min_cost(p_high_d, c0, w, tau, extra_ok=None):
    cost = _cost_row(c0, w)
    ok = p_high_d <= tau
    if extra_ok is not None:
        ok = extra_ok
    if not ok.any():
        return None
    nch = _nchanges(c0)
    key = cost + 1e-3 * nch + 1e-6 * p_high_d
    key = np.where(ok, key, np.inf)
    j = int(np.argmin(key))
    return j


def greedy(p_high_d, c0, w, tau, max_steps=5):
    cur = c0
    for _ in range(max_steps):
        if p_high_d[cur] <= tau:
            return cur
        best, best_ratio = None, 0.0
        cur_vec = CTX_IDX[:, cur]
        for a in range(len(DIMS)):
            for v in range(DIMS[a]):
                if v == cur_vec[a]:
                    continue
                cand_vec = cur_vec.copy(); cand_vec[a] = v
                j = int(np.ravel_multi_index(cand_vec, DIMS))
                gain = p_high_d[cur] - p_high_d[j]
                ratio = gain / w[a]
                if gain > 0 and ratio > best_ratio:
                    best, best_ratio = j, ratio
        if best is None:
            return None
        cur = best
    return cur if p_high_d[cur] <= tau else None


def random_search(p_high_d, c0, w, tau, rng, n=200):
    cand = rng.integers(0, NC, size=n)
    cost = _cost_row(c0, w)
    ok = cand[p_high_d[cand] <= tau]
    if len(ok) == 0:
        return None
    return int(ok[np.argmin(cost[ok])])


def pareto_front(p_high_d, c0, w):
    cost = _cost_row(c0, w)
    order = np.lexsort((p_high_d, cost))
    front, best_p = [], np.inf
    for j in order:
        if p_high_d[j] < best_p - 1e-9:
            front.append(j); best_p = p_high_d[j]
    return np.array(front), cost


def evaluate(p_high_space, true_level_space, scenario_rows, w, tau, rng):
    """p_high_space: model P(High) for every scenario in the space (flat, data-type major)."""
    res = {k: {"succ_model": [], "succ_true": [], "cost": [], "nchg": []}
           for k in ["Exact (proposed)", "Greedy", "Random search", "Oracle (true risk)"]}
    for r in scenario_rows:
        d, c0 = divmod(int(r), NC)
        ph = p_high_space[d * NC:(d + 1) * NC]
        tl = true_level_space[d * NC:(d + 1) * NC]
        cost = _cost_row(c0, w); nch = _nchanges(c0)
        picks = {
            "Exact (proposed)": exact_min_cost(ph, c0, w, tau),
            "Greedy": greedy(ph, c0, w, tau),
            "Random search": random_search(ph, c0, w, tau, rng),
            "Oracle (true risk)": exact_min_cost(ph, c0, w, tau, extra_ok=(tl <= 1)),
        }
        for k, j in picks.items():
            ok_model = j is not None
            res[k]["succ_model"].append(ok_model)
            if ok_model:
                res[k]["succ_true"].append(bool(tl[j] <= 1))
                res[k]["cost"].append(float(cost[j])); res[k]["nchg"].append(float(nch[j]))
            else:
                res[k]["succ_true"].append(False)
    out = {}
    for k, v in res.items():
        out[k] = {"Model success": float(np.mean(v["succ_model"])),
                  "True validity": float(np.mean(v["succ_true"])),
                  "Mean cost": float(np.mean(v["cost"])) if v["cost"] else float("nan"),
                  "Mean #changes": float(np.mean(v["nchg"])) if v["nchg"] else float("nan")}
    return out
