"""Per-customer risk drivers ("reason codes") using a model-agnostic occlusion approach.

For each input feature we swap that customer's value for values seen in a background sample and measure how the predicted churn probability changes.
effect = p(customer) - mean p(customer with the feature replaced by typical values). Positive = this feature value pushes the risk up versus a typical customer.
This is a one-feature-at-a-time approximation (it ignores interactions between features), simpler than SHAP but dependency-free and fast.
"""
import pandas as pd
from .data import INPUT_COLUMNS

LABELS = {"Tenure": "Tenure", "MonthlyCharges": "Monthly charge", "Contract": "Contract", "PaymentMethod": "Payment method", "PaperlessBilling": "Paperless billing", "SeniorCitizen": "Senior citizen"}


def _fmt(col, v):
    if col == "Tenure": return f"{int(v)} months"
    if col == "MonthlyCharges": return f"{v:,.0f}"
    if col == "SeniorCitizen": return "yes" if int(v) == 1 else "no"
    return str(v)


def risk_drivers(model, record, background, top_k=3):
    """record: one-row DataFrame of raw input columns. Returns the top_k features by absolute effect, in percentage points of churn probability."""
    base = float(model.predict_proba(record)[0, 1]); n = len(background); frames = []
    for col in INPUT_COLUMNS:
        alt = pd.concat([record] * n, ignore_index=True); alt[col] = background[col].to_numpy(); frames.append(alt)
    probs = model.predict_proba(pd.concat(frames, ignore_index=True))[:, 1].reshape(len(INPUT_COLUMNS), n).mean(axis=1)
    out = [{"feature": LABELS[c], "value": _fmt(c, record[c].iloc[0]), "effect_points": round((base - float(pr)) * 100, 1), "direction": "raises risk" if base - pr > 0 else "lowers risk"} for c, pr in zip(INPUT_COLUMNS, probs)]
    return sorted(out, key=lambda d: -abs(d["effect_points"]))[:top_k]
