"""
models.py
Feature construction, baselines, and the proposed neuro-symbolic models.

Symbolic side : vectorised re-implementation of src/rules/policy_engine.py
                (equivalence checked in tests) -> 8 rule flags + rule score.
Neural/ML side: one-hot context -> Random Forest / HistGradientBoosting / LR.

Proposed models
  * FeatureInjection : gradient boosting on [one-hot, rule flags, rule score]
  * DisagreementFusion (stacked): meta-learner over
        [out-of-fold ML class probabilities, rule flags, rule score,
         |E_ml - E_rule|]   <- the rule/ML disagreement signal
    where E_* is the expected risk in [0,1] from each source.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import f1_score, cohen_kappa_score, log_loss
from config import (SPECIAL_CATEGORY_DATA, HIGH_RISK_RECIPIENTS, HIGH_RISK_PURPOSES,
                    CROSS_BORDER_RISK_LOCATIONS, LONG_RETENTION, LOW_CONSENT)
from research.space_gt import ALL_ATTRS, LISTS

RULE_NAMES = ["special_category", "high_risk_recipient", "high_risk_purpose", "cross_border",
              "long_retention", "low_consent", "special_x_marketing", "children"]
RULE_POINTS = np.array([30, 20, 15, 18, 10, 20, 12, 15])


def rule_features(df):
    f = np.column_stack([
        df["data_type"].isin(SPECIAL_CATEGORY_DATA),
        df["recipient_type"].isin(HIGH_RISK_RECIPIENTS),
        df["purpose"].isin(HIGH_RISK_PURPOSES),
        df["location"].isin(CROSS_BORDER_RISK_LOCATIONS),
        df["retention_period"].isin(LONG_RETENTION),
        df["consent_status"].isin(LOW_CONSENT),
        df["data_type"].isin(SPECIAL_CATEGORY_DATA) & df["purpose"].eq("Marketing / Advertising"),
        df["data_type"].eq("Children's Data"),
    ]).astype(float)
    score = np.clip(f @ RULE_POINTS, 0, 100)
    return f, score


def rule_level(score):
    return np.where(score <= 33, 0, np.where(score <= 66, 1, 2))


_OHE = OneHotEncoder(handle_unknown="ignore", sparse_output=False,
                     categories=[LISTS[a] for a in ALL_ATTRS])
_OHE.fit(pd.DataFrame({a: LISTS[a][:1] * 1 for a in ALL_ATTRS}))


def onehot(df):
    return _OHE.transform(df[ALL_ATTRS])


def expected_risk(P):
    return P[:, 1] * 0.5 + P[:, 2]


class RulesOnly:
    def __init__(self, tuned=False): self.tuned = tuned; self.t = (33, 66)
    def fit(self, df, y):
        if self.tuned:
            _, s = rule_features(df); best = (-1, self.t)
            vals = np.unique(s)
            for t1 in vals:
                for t2 in vals[vals >= t1]:
                    pred = np.where(s <= t1, 0, np.where(s <= t2, 1, 2))
                    acc = np.mean(pred == y)
                    if acc > best[0]: best = (acc, (t1, t2))
            self.t = best[1]
        return self
    def predict_proba(self, df):
        _, s = rule_features(df)
        lvl = np.where(s <= self.t[0], 0, np.where(s <= self.t[1], 1, 2))
        return np.eye(3)[lvl]


class SkModel:
    def __init__(self, est): self.est = est
    def fit(self, df, y): self.est.fit(onehot(df), y); return self
    def predict_proba(self, df): return self.est.predict_proba(onehot(df))


class HybridFixedBlend:
    """The system as originally built: 0.55*ML P(High) + 0.45*rule score -> bands."""
    def __init__(self, seed): self.rf = RandomForestClassifier(200, max_depth=10, random_state=seed,
                                                              class_weight="balanced", n_jobs=-1)
    def fit(self, df, y): self.rf.fit(onehot(df), y); return self
    def predict_proba(self, df):
        _, s = rule_features(df)
        score = 0.55 * self.rf.predict_proba(onehot(df))[:, 2] * 100 + 0.45 * s
        return np.eye(3)[np.where(score <= 33, 0, np.where(score <= 66, 1, 2))]


class FeatureInjection:
    def __init__(self, seed): self.est = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=seed)
    def _x(self, df):
        f, s = rule_features(df); return np.hstack([onehot(df), f, s[:, None] / 100])
    def fit(self, df, y): self.est.fit(self._x(df), y); return self
    def predict_proba(self, df): return self.est.predict_proba(self._x(df))


class DisagreementFusion:
    """Proposed: stacked meta-learner with an explicit rule/ML disagreement feature."""
    def __init__(self, seed, use_disagreement=True):
        self.seed = seed; self.use_dis = use_disagreement
        self.base = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=seed)
        self.meta = LogisticRegression(max_iter=3000, C=2.0)
    def _meta_x(self, df, P):
        f, s = rule_features(df)
        cols = [P, f, s[:, None] / 100]
        if self.use_dis:
            cols.append(np.abs(expected_risk(P) - s / 100)[:, None])
        return np.hstack(cols)
    def fit(self, df, y):
        X = onehot(df)
        oof = cross_val_predict(self.base, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=self.seed),
                                method="predict_proba")
        self.base.fit(X, y)
        self.meta.fit(self._meta_x(df, oof), y)
        return self
    def base_proba(self, df): return self.base.predict_proba(onehot(df))
    def predict_proba(self, df): return self.meta.predict_proba(self._meta_x(df, self.base_proba(df)))


def build_models(seed):
    return {
        "Rules-only (expert bands)": RulesOnly(False),
        "Rules-only (tuned thresholds)": RulesOnly(True),
        "Logistic Regression": SkModel(LogisticRegression(max_iter=3000)),
        "Random Forest": SkModel(RandomForestClassifier(200, max_depth=12, random_state=seed, n_jobs=-1)),
        "Gradient Boosting": SkModel(HistGradientBoostingClassifier(max_iter=200, random_state=seed)),
        "Hybrid (fixed 55/45 blend, original)": HybridFixedBlend(seed),
        "Hybrid (feature injection)": FeatureInjection(seed),
        "Hybrid (stacked, no disagreement)": DisagreementFusion(seed, use_disagreement=False),
        "Hybrid (stacked + disagreement) [proposed]": DisagreementFusion(seed, use_disagreement=True),
    }


def ece(P, y, bins=10):
    conf, pred = P.max(1), P.argmax(1)
    edges = np.linspace(0, 1, bins + 1); e = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any(): e += m.mean() * abs((pred[m] == y[m]).mean() - conf[m].mean())
    return float(e)


def metrics(P, y):
    pred = P.argmax(1)
    Pc = np.clip(P, 1e-6, 1)
    return {
        "Accuracy": float(np.mean(pred == y)),
        "Macro-F1": float(f1_score(y, pred, average="macro")),
        "QW-Kappa": float(cohen_kappa_score(y, pred, weights="quadratic")),
        "High recall": float(np.mean(pred[y == 2] == 2)),
        "Severe-error rate": float(np.mean(np.abs(pred - y) == 2)),
        "ECE": ece(P, y),
        "NLL": float(log_loss(y, Pc / Pc.sum(1, keepdims=True), labels=[0, 1, 2])),
    }
