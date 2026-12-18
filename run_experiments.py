"""
run_experiments.py
Reproduces every table/figure in the paper. Usage (from project root):
    python -m research.run_experiments --seeds 5 --n 20000 --sigma 0.5
Outputs -> results/*.csv, results/tables.md, results/figures/*.png
"""
import argparse, os, sys, time, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from research import space_gt as G
from research.models import build_models, metrics, rule_features, rule_level, DisagreementFusion
from research.conformal import conformal_sets, evaluate_sets, maxprob_abstention_curve
from research import counterfactual as CF

PROPOSED = "Hybrid (stacked + disagreement) [proposed]"
OUT = "results"; FIG = os.path.join(OUT, "figures")
os.makedirs(FIG, exist_ok=True)


def draw(n, sigma, rng):
    idx = rng.integers(0, len(G._SPACE), size=n)
    df = G._SPACE.iloc[idx].reset_index(drop=True)
    z = G._Z[idx]
    y = G.sample_labels(z, sigma, rng)
    a, b = int(n * .6), int(n * .8)
    sl = lambda s: (df.iloc[s].reset_index(drop=True), y[s], idx[s], z[s])
    return sl(slice(0, a)), sl(slice(a, b)), sl(slice(b, n))


def msd(df_list):
    d = pd.concat(df_list)
    g = d.groupby(level=0, sort=False)
    m, s = g.mean(), g.std(ddof=1).fillna(0)
    return m, s


def fmt(m, s, dec=3):
    return m.combine(s, lambda a, b: a.round(dec).astype(str) + " ± " + b.round(dec).astype(str)) if False else \
        pd.DataFrame({c: [f"{m.loc[i, c]:.{dec}f} ± {s.loc[i, c]:.{dec}f}" for i in m.index] for c in m.columns}, index=m.index)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--sigma", type=float, default=0.5)
    ap.add_argument("--alpha", type=float, default=0.10)
    a = ap.parse_args()
    t0 = time.time()
    md = []
    z_all = G._Z
    bayes = G.bayes_accuracy(z_all, a.sigma)

    # ---------- E1: model comparison + E2: conformal ----------
    perf, conf_rows, cf_rows = [], {}, []
    curve_cp, curve_mp = [], []
    for seed in range(a.seeds):
        rng = np.random.default_rng(seed)
        (dtr, ytr, _, _), (dca, yca, _, _), (dte, yte, ite, zte) = draw(a.n, a.sigma, rng)
        models = build_models(seed)
        rows, probs = {}, {}
        for name, m in models.items():
            m.fit(dtr, ytr)
            P = m.predict_proba(dte); probs[name] = (m, P)
            rows[name] = metrics(P, yte)
        perf.append(pd.DataFrame(rows).T)

        # conformal on proposed vs plain gradient boosting
        _, s_te = rule_features(dte); rl_te = rule_level(s_te)
        for name in [PROPOSED, "Gradient Boosting"]:
            m, P_te = probs[name]; P_ca = m.predict_proba(dca)
            for mond in (False, True):
                for gate in (False, True):
                    sets = conformal_sets(P_ca, yca, P_te, a.alpha, mondrian=mond)
                    key = f"{name.split(' [')[0]} | {'Mondrian' if mond else 'LAC'}{' + rule gate' if gate else ''}"
                    conf_rows.setdefault(key, []).append(evaluate_sets(sets, yte, P_te, rl_te, use_gate=gate))
        m, P_te = probs[PROPOSED]; P_ca = m.predict_proba(dca)
        for al in np.linspace(0.02, 0.40, 14):
            r = evaluate_sets(conformal_sets(P_ca, yca, P_te, al), yte, P_te)
            curve_cp.append((seed, r["Abstention rate"], r["Selective accuracy"]))
        for ab, acc in maxprob_abstention_curve(P_te, yte, np.linspace(0.34, 0.98, 20)):
            curve_mp.append((seed, ab, acc))

        # counterfactual mitigation (model over the entire space)
        space_P = m.predict_proba(G._SPACE)
        p_high = space_P[:, 2]
        true_lvl = G.true_level_from_z(G._Z)
        hi_rows = np.unique(ite[(G.true_level_from_z(zte) == 2)])
        hi_rows = rng.choice(hi_rows, size=min(300, len(hi_rows)), replace=False)
        for prof, w in CF.COST_PROFILES.items():
            for tau in (0.10, 0.20):
                res = CF.evaluate(p_high, true_lvl, hi_rows, w, tau, rng)
                for meth, v in res.items():
                    cf_rows.append({"seed": seed, "profile": prof, "tau": tau, "method": meth, **v})
        if seed == 0:
            save_pareto(m, p_high, hi_rows[0], CF.COST_PROFILES["organisational"])
        print(f"[seed {seed}] done ({time.time()-t0:.0f}s)", flush=True)

    perf_m, perf_s = msd(perf)
    tab1 = fmt(perf_m, perf_s)
    tab1.to_csv(f"{OUT}/table1_model_comparison.csv")
    md += [f"## Table 1. Model comparison (test, sigma={a.sigma}, {a.seeds} seeds, mean ± sd)",
           f"Bayes-optimal accuracy ceiling at this noise level: {bayes:.3f}\n", tab1.to_markdown(), ""]

    crows = {k: pd.DataFrame(v).mean().to_dict() for k, v in conf_rows.items()}
    csd = {k: pd.DataFrame(v).std(ddof=1).fillna(0).to_dict() for k, v in conf_rows.items()}
    tab2 = pd.DataFrame({k: {c: f"{crows[k][c]:.3f} ± {csd[k][c]:.3f}" for c in crows[k]} for k in crows}).T
    tab2.to_csv(f"{OUT}/table2_conformal.csv")
    md += [f"## Table 2. Conformal risk sets (alpha={a.alpha}; target coverage {1-a.alpha:.2f})", tab2.to_markdown(), ""]

    cf = pd.DataFrame(cf_rows)
    g = cf.groupby(["profile", "tau", "method"])[["Model success", "True validity", "Mean cost", "Mean #changes"]]
    tab3 = pd.DataFrame({c: [f"{m:.3f} ± {s:.3f}" for m, s in zip(g.mean()[c], g.std(ddof=1).fillna(0)[c])]
                         for c in g.mean().columns}, index=g.mean().index)
    tab3.to_csv(f"{OUT}/table3_counterfactual.csv")
    md += ["## Table 3. Mitigation search on true-High scenarios (validity judged on hidden ground truth)",
           tab3.to_markdown(), ""]

    # ---------- E4: noise sweep, E5: learning curve (3 seeds, subset) ----------
    subset = ["Rules-only (tuned thresholds)", "Gradient Boosting",
              "Hybrid (fixed 55/45 blend, original)", "Hybrid (feature injection)", PROPOSED]
    sweep = []
    for sg in (0.25, 0.5, 0.75, 1.0):
        for seed in range(2):
            rng = np.random.default_rng(100 + seed)
            (dtr, ytr, _, _), _, (dte, yte, _, _) = draw(a.n, sg, rng)
            ms = build_models(seed)
            for nm in subset:
                ms[nm].fit(dtr, ytr)
                sweep.append({"sigma": sg, "model": nm, "acc": metrics(ms[nm].predict_proba(dte), yte)["Accuracy"]})
    lc = []
    for n in (500, 1000, 2000, 5000, 20000):
        for seed in range(2):
            rng = np.random.default_rng(200 + seed)
            (dtr, ytr, _, _), _, (dte, yte, _, _) = draw(max(n, 1000) if n < 1000 else n, a.sigma, rng)
            ms = build_models(seed)
            for nm in subset:
                ms[nm].fit(dtr, ytr)
                lc.append({"n_train": len(dtr), "model": nm, "acc": metrics(ms[nm].predict_proba(dte), yte)["Accuracy"]})
    sw = pd.DataFrame(sweep).groupby(["model", "sigma"])["acc"].mean().unstack().round(3)
    lcd = pd.DataFrame(lc).groupby(["model", "n_train"])["acc"].mean().unstack().round(3)
    sw.to_csv(f"{OUT}/table4_noise_sweep.csv"); lcd.to_csv(f"{OUT}/table5_learning_curve.csv")
    md += ["## Table 4. Accuracy vs annotator noise sigma", sw.to_markdown(), "",
           "## Table 5. Accuracy vs training-set size (low-data regime)", lcd.to_markdown(), ""]

    make_figures(sw, lcd, curve_cp, curve_mp)
    open(f"{OUT}/tables.md", "w").write("\n".join(md))
    print("\n".join(md)); print(f"\nTotal time {time.time()-t0:.0f}s")


def save_pareto(model, p_high, row, w):
    d, c0 = divmod(int(row), G.NC)
    ph = p_high[d * G.NC:(d + 1) * G.NC]
    front, cost = CF.pareto_front(ph, c0, w)
    plt.figure(figsize=(5.2, 3.6))
    plt.scatter(cost, ph, s=4, alpha=.15, color="#9fb0be", label="all candidate contexts")
    plt.step(cost[front], ph[front], where="post", color="#158577", lw=2, marker="o", ms=4, label="Pareto front")
    plt.axhline(0.10, ls="--", color="#C4453D", lw=1); plt.text(0.2, 0.12, "tau = 0.10", color="#C4453D", fontsize=8)
    plt.scatter([0], [ph[c0]], color="#101B2E", zorder=5, label="current scenario")
    plt.xlabel("Mitigation cost (organisational profile)"); plt.ylabel("Model P(High)")
    plt.legend(fontsize=7); plt.tight_layout(); plt.savefig(f"{FIG}/fig_pareto.png", dpi=200); plt.close()


def make_figures(sw, lcd, curve_cp, curve_mp):
    cols = {"Rules-only (tuned thresholds)": "#9fb0be", "Gradient Boosting": "#C98A1B",
            "Hybrid (fixed 55/45 blend, original)": "#C4453D", "Hybrid (feature injection)": "#2F8F5B",
            PROPOSED: "#101B2E"}
    for df, xl, fn in [(sw, "Annotator noise sigma", "fig_noise.png"), (lcd, "Training samples", "fig_learning_curve.png")]:
        plt.figure(figsize=(5.2, 3.6))
        for m in df.index:
            plt.plot(df.columns, df.loc[m], marker="o", ms=4, label=m.replace(" [proposed]", "*"), color=cols[m], lw=1.6)
        if "sigma" in xl.lower():
            pass
        else:
            plt.xscale("log")
        plt.xlabel(xl); plt.ylabel("Test accuracy"); plt.legend(fontsize=6); plt.tight_layout()
        plt.savefig(f"{FIG}/{fn}", dpi=200); plt.close()
    plt.figure(figsize=(5.2, 3.6))
    for data, lab, c in [(curve_mp, "Max-probability threshold", "#C98A1B"), (curve_cp, "Conformal set-size abstention", "#101B2E")]:
        d = pd.DataFrame(data, columns=["seed", "abst", "acc"]).groupby(
            pd.cut(pd.DataFrame(data, columns=["seed", "abst", "acc"])["abst"], np.linspace(0, 1, 21))).mean(numeric_only=True).dropna()
        plt.plot(d["abst"], d["acc"], marker="o", ms=3, label=lab, color=c)
    plt.xlabel("Abstention rate (escalated to human review)"); plt.ylabel("Accuracy on non-escalated")
    plt.legend(fontsize=7); plt.tight_layout(); plt.savefig(f"{FIG}/fig_selective.png", dpi=200); plt.close()


if __name__ == "__main__":
    main()
