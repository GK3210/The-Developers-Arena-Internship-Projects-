"""End-to-end training pipeline: compare models -> tune -> calibrate -> pick decision threshold -> evaluate once on the locked test set -> refit and export.
Run:  python -m src.train        (slow stages are cached in cache/; delete the folder to recompute)"""
import datetime as dt, json, pickle, sys
import numpy as np, pandas as pd, joblib
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from .config import ROOT, SEED, MODEL_PATH, MODEL_CARD_PATH, SAVE_RATE, INCENTIVE_MONTHS, HORIZON_MONTHS, analytic_threshold
from .data import INPUT_COLUMNS, load_raw, split, quality_report
from .economics import campaign_outcome, threshold_sweep, best_threshold
from .features import ChurnFeatures, FEATURE_COLUMNS
from .modeling import (bootstrap_ci, binary_metrics, calibration_study, candidate_models, compare_models, make_pipeline, subgroup_table, tune)

CACHE = ROOT / "cache"; TENURE_FEATURES = ["Tenure", "TenureGroup", "IsNewCustomer", "LogChargePerTenureMonth", "NewMonthToMonth"]


def cached(name, fn):
    CACHE.mkdir(exist_ok=True); path = CACHE / f"{name}.pkl"
    if path.exists(): return pickle.load(open(path, "rb"))
    out = fn(); pickle.dump(out, open(path, "wb")); return out


def log(msg, verbose=True):
    if verbose: print(msg, flush=True)


def run_all(verbose=True):
    df = load_raw(); train, test = split(df); Xtr, ytr, Xte, yte = train[INPUT_COLUMNS], train.Churn, test[INPUT_COLUMNS], test.Churn; R = {"quality": quality_report(df), "n_train": len(train), "n_test": len(test), "train_churners": int(ytr.sum()), "test_churners": int(yte.sum())}
    R["compare"] = cached("compare", lambda: compare_models(Xtr, ytr)); R["best_family"] = R["compare"].PR_AUC.idxmax(); log(f"[1/5] model comparison done; best family by PR-AUC: {R['best_family']}", verbose)
    tuned = cached("tune", lambda: tune(R["best_family"], Xtr, ytr)); est, R["best_params"], R["tuned_cv_pr_auc"], R["tune_table"] = tuned; log(f"[2/5] tuning done: CV PR-AUC {R['tuned_cv_pr_auc']:.3f}", verbose)
    cal_tbl, oof = cached("calibration", lambda: calibration_study(est, Xtr, ytr)); R["calibration"] = cal_tbl; R["calibration_oof"] = oof; R["calibration_choice"] = cal_tbl.brier.idxmin(); log(f"[3/5] calibration done; lowest Brier: {R['calibration_choice']}", verbose)
    final = clone(est) if R["calibration_choice"] == "Uncalibrated" else CalibratedClassifierCV(clone(est), method="sigmoid" if "Sigmoid" in R["calibration_choice"] else "isotonic", cv=5)
    p_oof = oof[R["calibration_choice"]]; m_tr = train.MonthlyCharges.to_numpy()
    sweep = threshold_sweep(ytr, p_oof, m_tr); R["sweep_train_oof"] = sweep; R["thr_empirical"] = best_threshold(sweep); R["thr_analytic"] = analytic_threshold(); thr = R["thr_analytic"]
    R["oof_train"] = p_oof; R["subgroups"] = subgroup_table(train.reset_index(drop=True), ytr.to_numpy(), p_oof, thr, ["SeniorCitizen", "Contract", "PaymentMethod", "PaperlessBilling"])

    def evaluate():
        fitted = clone(final).fit(Xtr, ytr); p = fitted.predict_proba(Xte)[:, 1]; m_te = test.MonthlyCharges.to_numpy()
        econ = pd.DataFrame([{"strategy": "Model, analytic threshold", **campaign_outcome(yte, p, m_te, thr)}, {"strategy": "Model, empirical threshold", **campaign_outcome(yte, p, m_te, R["thr_empirical"])},
                             {"strategy": "Contact everyone", **campaign_outcome(yte, np.ones(len(yte)), m_te, 0.5)}, {"strategy": "Contact no one", **campaign_outcome(yte, np.zeros(len(yte)), m_te, 0.5)}])
        return {"p_test": p, "metrics": binary_metrics(yte, p, thr), "ci": bootstrap_ci(yte, p), "economics": econ, "fitted": fitted}
    T = cached("test_eval", evaluate); R.update(test_probs=T["p_test"], test_metrics=T["metrics"], test_ci=T["ci"], test_economics=T["economics"]); R["sweep_test"] = threshold_sweep(yte, T["p_test"], test.MonthlyCharges.to_numpy())
    R["test_y"] = yte.to_numpy(); log(f"[4/5] locked test set evaluated once: ROC-AUC {T['metrics']['roc_auc']:.3f}", verbose)

    def ablation():
        keep = [c for c in FEATURE_COLUMNS if c not in TENURE_FEATURES]
        base = clone(est); steps = [("features", ChurnFeatures()), ("select", FunctionTransformer(lambda d: d[keep])), ("scale", StandardScaler()), ("model", base.named_steps["model"])]
        cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
        return {"with_tenure_roc_auc": float(cross_val_score(est, Xtr, ytr, cv=cv, scoring="roc_auc").mean()), "without_tenure_roc_auc": float(cross_val_score(Pipeline(steps), Xtr, ytr, cv=cv, scoring="roc_auc").mean()),
                "with_tenure_pr_auc": float(cross_val_score(est, Xtr, ytr, cv=cv, scoring="average_precision").mean()), "without_tenure_pr_auc": float(cross_val_score(Pipeline(steps), Xtr, ytr, cv=cv, scoring="average_precision").mean())}
    R["ablation"] = cached("ablation", ablation)

    # refit on ALL labelled data and export the deployable bundle
    deploy = clone(final).fit(df[INPUT_COLUMNS], df.Churn); background = df[INPUT_COLUMNS].sample(40, random_state=SEED).reset_index(drop=True)
    meta = {"model_name": "Customer churn risk scorer", "version": "1.0.0", "trained_at": dt.datetime.utcnow().strftime("%Y-%m-%d"), "algorithm": R["best_family"], "calibration": R["calibration_choice"], "best_params": {k.replace("model__", ""): (None if v is None else (v if isinstance(v, (str, int, float)) else float(v))) for k, v in R["best_params"].items()},
            "training_rows": len(df), "churners": int(df.Churn.sum()), "input_features": INPUT_COLUMNS, "engineered_features": FEATURE_COLUMNS,
            "test_metrics_train_only_fit": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in T["metrics"].items()}, "test_confidence_intervals": T["ci"],
            "cv_pr_auc_tuned": round(R["tuned_cv_pr_auc"], 4), "intended_use": "Rank customers by churn risk and decide who receives a retention offer.", "not_for": "Automated decisions without human review; populations different from the training data; regulated credit or employment decisions.",
            "known_limitations": ["Trained on 500 customers with only 53 churners; estimates are uncertain.", "Every churner in the training data has tenure of 11 months or less; the model has not seen churn among long-tenure customers.", "Data appears synthetic; re-validate on real data before relying on it."]}
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True); joblib.dump({"model": deploy, "background": background, "threshold": thr, "metadata": meta}, MODEL_PATH)
    MODEL_CARD_PATH.write_text(json.dumps(meta, indent=2)); R["metadata"] = meta; log(f"[5/5] model exported to {MODEL_PATH.relative_to(ROOT)}", verbose)
    return R


if __name__ == "__main__":
    run_all()
