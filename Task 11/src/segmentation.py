"""Helpers for the customer segmentation and per-segment prediction project (kept out of the notebook for readability)."""
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix)

SEED = 42
CLUSTER_NUM = ["MonthlyCharges", "SeniorCitizen"]
CLUSTER_CAT = ["PaperlessBilling", "PaymentMethod"]
MODEL_NUM = ["Tenure", "MonthlyCharges", "SeniorCitizen"]
MODEL_CAT = ["Contract", "PaymentMethod", "PaperlessBilling"]
GRID = {"n_estimators": [100, 250], "max_depth": [3, 6, None], "min_samples_leaf": [1, 3], "max_features": ["sqrt"]}
MODELS = ["Global RF (default)", "Segment RF (default)", "Segment Decision Tree (depth 3)", "Segment RF (tuned)", "Global RF (tuned)"]


def cluster_matrix(df):
    """Standardised matrix used for clustering: spend, seniority and billing/payment channel (one-hot). Tenure, TotalCharges and Contract are deliberately excluded."""
    X = pd.concat([df[CLUSTER_NUM], pd.get_dummies(df[CLUSTER_CAT], dtype=float)], axis=1)
    return StandardScaler().fit_transform(X), list(X.columns)


def model_matrix(df):
    """Features for the churn models: tenure, spend, seniority, contract, payment and billing (fixed column set)."""
    X = pd.concat([df[MODEL_NUM], pd.get_dummies(df[MODEL_CAT], dtype=float)], axis=1)
    cols = MODEL_NUM + [f"Contract_{c}" for c in ["Month-to-month", "One year", "Two year"]] + [f"PaymentMethod_{c}" for c in ["Bank Transfer", "Credit Card", "Electronic Check"]] + ["PaperlessBilling_No", "PaperlessBilling_Yes"]
    return X.reindex(columns=cols, fill_value=0.0)


def name_segments(df, labels):
    """Deterministic, data-driven names (independent of the arbitrary 0..k-1 label order)."""
    d = df.assign(_l=labels); names = {}
    for l, g in d.groupby("_l"):
        pay = g.PaymentMethod.value_counts(normalize=True); top = pay.index[0]; paperless = (g.PaperlessBilling == "Yes").mean()
        if top == "Bank Transfer": names[l] = "Bank-Transfer Regulars"
        elif top == "Electronic Check": names[l] = "Electronic-Check Payers"
        else: names[l] = "Digital Card Users" if paperless > 0.5 else "Paper-Billed Card Users"
    assert len(set(names.values())) == len(names), "segment names must be unique"
    return names


def metrics(y, p, thr=0.5):
    y = np.asarray(y); p = np.asarray(p); pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel(); both = len(np.unique(y)) == 2
    return {"n": len(y), "churners": int(y.sum()), "accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred, zero_division=0), "recall": recall_score(y, pred, zero_division=0),
            "f1": f1_score(y, pred, zero_division=0), "roc_auc": roc_auc_score(y, p) if both else np.nan, "avg_precision": average_precision_score(y, p) if both else np.nan, "TN": tn, "FP": fp, "FN": fn, "TP": tp}


def rf(**kw):
    base = dict(n_estimators=200, class_weight="balanced_subsample", random_state=SEED, n_jobs=1); base.update(kw); return RandomForestClassifier(**base)


def tuned_rf(X, y, inner_seed, grid=GRID, cv=3):
    gs = GridSearchCV(rf(), grid, cv=StratifiedKFold(cv, shuffle=True, random_state=inner_seed), scoring="roc_auc", n_jobs=1, refit=True).fit(X, y)
    return gs.best_estimator_, gs.best_params_


def fold_indices(X, y, seg, r, n_splits=5, seed=SEED):
    """Outer CV splits for repeat r, stratified on segment x churn so every fold holds every segment's churners."""
    strat = (seg * 2 + y).to_numpy()
    return list(StratifiedKFold(n_splits, shuffle=True, random_state=seed + r).split(X, strat))


def run_fold(X, y, seg, r, fold, tr, te, seed=SEED):
    """Fit and predict all five model variants for one outer fold. Returns {model: probabilities for te} and the tuned parameters chosen."""
    segs = sorted(seg.unique()); Xtr, ytr, Xte = X.iloc[tr], y.iloc[tr], X.iloc[te]
    out = {m: np.full(len(te), np.nan) for m in MODELS}; chosen = []
    out["Global RF (default)"][:] = rf().fit(Xtr, ytr).predict_proba(Xte)[:, 1]
    g, gp = tuned_rf(Xtr, ytr, seed + 100*r + fold); out["Global RF (tuned)"][:] = g.predict_proba(Xte)[:, 1]; chosen.append({"repeat": r, "fold": fold, "segment": "GLOBAL", **gp})
    seg_te = seg.iloc[te].to_numpy()
    for s in segs:
        a = tr[seg.iloc[tr].to_numpy() == s]; pos = np.where(seg_te == s)[0]
        Xa, ya, Xb = X.iloc[a], y.iloc[a], Xte.iloc[pos]
        out["Segment RF (default)"][pos] = rf().fit(Xa, ya).predict_proba(Xb)[:, 1]
        out["Segment Decision Tree (depth 3)"][pos] = DecisionTreeClassifier(max_depth=3, min_samples_leaf=3, class_weight="balanced", random_state=SEED).fit(Xa, ya).predict_proba(Xb)[:, 1]
        m, p = tuned_rf(Xa, ya, seed + 100*r + fold + 7*int(s)); out["Segment RF (tuned)"][pos] = m.predict_proba(Xb)[:, 1]; chosen.append({"repeat": r, "fold": fold, "segment": int(s), **p})
    return out, chosen


def business_impact(df_seg, proba, monthly, y, thr=0.5, save_rate=0.30, incentive_months=1.0, months=12):
    """Retention economics for flagged customers: cost = incentive_months x monthly bill for every flagged customer; benefit = save_rate x months x monthly bill for flagged customers who truly churn."""
    flag = np.asarray(proba) >= thr; y = np.asarray(y); monthly = np.asarray(monthly, float)
    cost = float((monthly[flag] * incentive_months).sum()); gain = float((save_rate * months * monthly[flag & (y == 1)]).sum())
    return {"flagged": int(flag.sum()), "true_churners_flagged": int((flag & (y == 1)).sum()), "cost": cost, "revenue_saved": gain, "net_benefit": gain - cost, "roi": (gain - cost) / cost if cost else np.nan}


# ----------------------------------------------------------------------------- cached heavy jobs
import pickle, pathlib
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score, adjusted_rand_score
from sklearn.model_selection import validation_curve
from sklearn.inspection import permutation_importance
CACHE = pathlib.Path(__file__).resolve().parent.parent / "cache"


def cached(name, fn):
    """Compute once, then reuse (keeps the notebook fast; delete cache/ to recompute everything)."""
    CACHE.mkdir(exist_ok=True); path = CACHE / f"{name}.pkl"
    if path.exists(): return pickle.load(open(path, "rb"))
    out = fn(); pickle.dump(out, open(path, "wb")); return out


def job_cluster_selection(Z, churn, ks=range(2, 9), n_boot=30):
    rng = np.random.default_rng(SEED); rows = []; churn = np.asarray(churn)
    for k in ks:
        km = KMeans(k, n_init=20, random_state=SEED).fit(Z); l = km.labels_; aris = []
        for _ in range(n_boot):
            idx = rng.choice(len(Z), len(Z), replace=True); kb = KMeans(k, n_init=5, random_state=int(rng.integers(1_000_000))).fit(Z[idx]); aris.append(adjusted_rand_score(l, kb.predict(Z)))
        rows.append({"k": k, "inertia": km.inertia_, "silhouette": silhouette_score(Z, l), "davies_bouldin": davies_bouldin_score(Z, l), "calinski_harabasz": calinski_harabasz_score(Z, l), "stability_ARI": float(np.mean(aris)),
                     "min_size": int(np.bincount(l).min()), "min_churners": int(pd.Series(churn).groupby(l).sum().min()), "sizes": np.bincount(l).tolist()})
    return pd.DataFrame(rows)


def job_tuning(X, y, seg):
    out = {}
    for s in [*sorted(seg.unique()), "GLOBAL"]:
        idx = np.arange(len(X)) if s == "GLOBAL" else np.where(seg.to_numpy() == s)[0]
        gs = GridSearchCV(rf(), GRID, cv=StratifiedKFold(5, shuffle=True, random_state=SEED), scoring="roc_auc", n_jobs=1, refit=False, return_train_score=True).fit(X.iloc[idx], y.iloc[idx])
        res = pd.DataFrame(gs.cv_results_)[["param_n_estimators", "param_max_depth", "param_min_samples_leaf", "mean_train_score", "mean_test_score", "std_test_score", "rank_test_score"]]
        out[s] = {"results": res, "best_params": gs.best_params_, "best_score": float(gs.best_score_)}
    return out


def job_validation_curve(X, y, seg, depths=(1, 2, 3, 4, 6, 8, 12)):
    out = {}
    for s in [*sorted(seg.unique()), "GLOBAL"]:
        idx = np.arange(len(X)) if s == "GLOBAL" else np.where(seg.to_numpy() == s)[0]
        tr, va = validation_curve(rf(n_estimators=100), X.iloc[idx], y.iloc[idx], param_name="max_depth", param_range=list(depths), cv=StratifiedKFold(5, shuffle=True, random_state=SEED), scoring="roc_auc", n_jobs=1)
        out[s] = {"depths": list(depths), "train": tr.mean(1), "val": va.mean(1), "val_sd": va.std(1)}
    return out


def job_permutation(X, y, seg, best):
    out = {}
    for s in [*sorted(seg.unique()), "GLOBAL"]:
        idx = np.arange(len(X)) if s == "GLOBAL" else np.where(seg.to_numpy() == s)[0]; Xs, ys = X.iloc[idx], y.iloc[idx]; imps = []
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED).split(Xs, ys):
            m = rf(**best[s]).fit(Xs.iloc[tr], ys.iloc[tr]); pi = permutation_importance(m, Xs.iloc[te], ys.iloc[te], n_repeats=5, scoring="roc_auc", random_state=SEED); imps.append(pi.importances_mean)
        imps = np.array(imps); fin = rf(**best[s]).fit(Xs, ys)
        out[s] = {"perm_mean": dict(zip(X.columns, imps.mean(0))), "perm_sd": dict(zip(X.columns, imps.std(0))), "impurity": dict(zip(X.columns, fin.feature_importances_))}
    return out


# ----------------------------------------------------------------------------- deployable segment assigner
CLUSTER_COLS = ["MonthlyCharges", "SeniorCitizen", "PaperlessBilling_No", "PaperlessBilling_Yes", "PaymentMethod_Bank Transfer", "PaymentMethod_Credit Card", "PaymentMethod_Electronic Check"]


class SegmentAssigner:
    """Fits scaler + K-Means on customer profile features and assigns new customers to a named segment."""

    def __init__(self, k=4, seed=SEED):
        self.k, self.seed = k, seed

    def _matrix(self, df):
        X = pd.concat([df[CLUSTER_NUM], pd.get_dummies(df[CLUSTER_CAT], dtype=float)], axis=1)
        return X.reindex(columns=CLUSTER_COLS, fill_value=0.0)

    def fit(self, df):
        self.scaler_ = StandardScaler().fit(self._matrix(df)); self.km_ = KMeans(self.k, n_init=20, random_state=self.seed).fit(self.scaler_.transform(self._matrix(df)))
        self.names_ = name_segments(df, self.km_.labels_); return self

    def predict_id(self, df):
        return self.km_.predict(self.scaler_.transform(self._matrix(df)))

    def predict_name(self, df):
        return pd.Series(self.predict_id(df), index=df.index).map(self.names_)
