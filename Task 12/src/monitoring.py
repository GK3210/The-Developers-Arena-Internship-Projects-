"""Data-drift monitoring with the Population Stability Index (PSI)."""
import numpy as np
import pandas as pd

PSI_WARN, PSI_ALERT = 0.10, 0.25


def psi_numeric(expected, actual, bins=10):
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1))); edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected); a = np.histogram(actual, edges)[0] / len(actual)
    e, a = np.clip(e, 1e-4, None), np.clip(a, 1e-4, None); return float(np.sum((a - e) * np.log(a / e)))


def psi_categorical(expected, actual):
    cats = sorted(set(pd.Series(expected).unique()) | set(pd.Series(actual).unique()))
    e = pd.Series(expected).value_counts(normalize=True).reindex(cats).fillna(0).clip(lower=1e-4); a = pd.Series(actual).value_counts(normalize=True).reindex(cats).fillna(0).clip(lower=1e-4)
    return float(((a - e) * np.log(a / e)).sum())


def drift_report(reference, current, numeric=("Tenure", "MonthlyCharges"), categorical=("Contract", "PaymentMethod", "PaperlessBilling", "SeniorCitizen")):
    rows = [{"feature": c, "psi": psi_numeric(reference[c], current[c])} for c in numeric] + [{"feature": c, "psi": psi_categorical(reference[c], current[c])} for c in categorical]
    out = pd.DataFrame(rows); out["status"] = np.where(out.psi >= PSI_ALERT, "ALERT", np.where(out.psi >= PSI_WARN, "WARN", "ok")); return out
