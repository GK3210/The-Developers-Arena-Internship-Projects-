"""Model comparison, tuning, calibration, evaluation and subgroup analysis."""
import numpy as np
import pandas as pd
from scipy.stats import loguniform
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, confusion_matrix, f1_score, log_loss, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import RandomizedSearchCV, RepeatedStratifiedKFold, StratifiedKFold, cross_val_predict, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .config import SEED
from .features import ChurnFeatures


def make_pipeline(model):
    return Pipeline([("features", ChurnFeatures()), ("scale", StandardScaler()), ("model", model)])


def candidate_models():
    return {"Logistic regression": LogisticRegression(C=0.5, max_iter=3000),
            "Random forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=3, random_state=SEED, n_jobs=1),
            "Gradient boosting": GradientBoostingClassifier(n_estimators=150, learning_rate=0.05, max_depth=2, subsample=0.8, random_state=SEED)}


SEARCH_SPACES = {
    "Logistic regression": {"model__C": loguniform(0.02, 20)},
    "Random forest": {"model__n_estimators": [200, 300, 400], "model__max_depth": [3, 4, 6, 8, None], "model__min_samples_leaf": [1, 2, 3, 5, 8], "model__max_features": ["sqrt", 0.5, None]},
    "Gradient boosting": {"model__n_estimators": [100, 150, 250], "model__learning_rate": [0.02, 0.05, 0.1], "model__max_depth": [1, 2, 3], "model__subsample": [0.6, 0.8, 1.0], "model__min_samples_leaf": [1, 3, 5]}}


def compare_models(X, y, n_repeats=3):
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=n_repeats, random_state=SEED); rows = []
    for name, m in candidate_models().items():
        r = cross_validate(make_pipeline(m), X, y, cv=cv, scoring={"roc_auc": "roc_auc", "pr_auc": "average_precision", "brier": "neg_brier_score", "logloss": "neg_log_loss"}, n_jobs=1)
        rows.append({"Model": name, "ROC_AUC": r["test_roc_auc"].mean(), "ROC_AUC_sd": r["test_roc_auc"].std(), "PR_AUC": r["test_pr_auc"].mean(), "PR_AUC_sd": r["test_pr_auc"].std(), "Brier": -r["test_brier"].mean(), "LogLoss": -r["test_logloss"].mean()})
    return pd.DataFrame(rows).set_index("Model")


def tune(name, X, y, n_iter=15):
    base = make_pipeline(candidate_models()[name])
    rs = RandomizedSearchCV(base, SEARCH_SPACES[name], n_iter=n_iter, cv=StratifiedKFold(5, shuffle=True, random_state=SEED), scoring="average_precision", random_state=SEED, n_jobs=1, refit=True).fit(X, y)
    cv_tbl = pd.DataFrame(rs.cv_results_)[["params", "mean_test_score", "std_test_score", "rank_test_score"]].sort_values("rank_test_score")
    return rs.best_estimator_, rs.best_params_, float(rs.best_score_), cv_tbl


def expected_calibration_error(y, p, bins=8):
    y, p = np.asarray(y), np.asarray(p); edges = np.unique(np.quantile(p, np.linspace(0, 1, bins + 1))); idx = np.clip(np.digitize(p, edges[1:-1]), 0, len(edges) - 2); e = 0.0
    for b in np.unique(idx): m = idx == b; e += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(e)


def calibration_study(estimator, X, y):
    """Out-of-fold probabilities for the raw model and two calibrators; returns metrics and the OOF probabilities."""
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED); out = {}; probs = {}
    variants = {"Uncalibrated": estimator, "Sigmoid (Platt)": CalibratedClassifierCV(estimator, method="sigmoid", cv=5), "Isotonic": CalibratedClassifierCV(estimator, method="isotonic", cv=5)}
    for k, est in variants.items():
        p = cross_val_predict(est, X, y, cv=cv, method="predict_proba")[:, 1]; probs[k] = p
        out[k] = {"brier": brier_score_loss(y, p), "log_loss": log_loss(y, np.clip(p, 1e-4, 1 - 1e-4)), "ece": expected_calibration_error(y, p), "roc_auc": roc_auc_score(y, p), "pr_auc": average_precision_score(y, p)}
    return pd.DataFrame(out).T, probs


def binary_metrics(y, p, thr):
    y = np.asarray(y); p = np.asarray(p); pred = (p >= thr).astype(int); tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"roc_auc": roc_auc_score(y, p), "pr_auc": average_precision_score(y, p), "brier": brier_score_loss(y, p), "log_loss": log_loss(y, np.clip(p, 1e-4, 1 - 1e-4)), "threshold": float(thr), "accuracy": accuracy_score(y, pred),
            "precision": precision_score(y, pred, zero_division=0), "recall": recall_score(y, pred, zero_division=0), "f1": f1_score(y, pred, zero_division=0), "TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)}


def bootstrap_ci(y, p, n=1000, seed=SEED):
    rng = np.random.default_rng(seed); y, p = np.asarray(y), np.asarray(p); a, b = [], []
    for _ in range(n):
        i = rng.choice(len(y), len(y), replace=True)
        if y[i].min() != y[i].max(): a.append(roc_auc_score(y[i], p[i])); b.append(average_precision_score(y[i], p[i]))
    return {"roc_auc": [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))], "pr_auc": [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]}


def subgroup_table(df, y, p, thr, by):
    rows = []; y = np.asarray(y); p = np.asarray(p)
    for col in by:
        for val, idx in df.groupby(col).indices.items():
            yy, pp = y[idx], p[idx]; pred = pp >= thr
            rows.append({"group": col, "value": str(val), "customers": len(idx), "churners": int(yy.sum()), "churn_rate": yy.mean(), "mean_predicted": pp.mean(), "recall": recall_score(yy, pred, zero_division=0) if yy.sum() else np.nan,
                         "precision": precision_score(yy, pred, zero_division=0) if pred.sum() else np.nan, "roc_auc": roc_auc_score(yy, pp) if 0 < yy.sum() < len(yy) else np.nan})
    return pd.DataFrame(rows)
