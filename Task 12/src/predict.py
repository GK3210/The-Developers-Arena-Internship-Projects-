"""Inference: validate input, score customers, explain the score and recommend an action. Shared by the notebook and the web API."""
import datetime as dt
import joblib
import pandas as pd
from .config import MODEL_PATH, SAVE_RATE, INCENTIVE_MONTHS, HORIZON_MONTHS
from .data import INPUT_COLUMNS, validate_frame
from .economics import expected_net_benefit
from .explain import risk_drivers

TIER_MONITOR = 0.10


class ValidationError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(errors)); self.errors = errors


def recommend(record, p, threshold):
    r = record.iloc[0]
    if p >= threshold:
        acts = ["Add to this week's retention call list."]
        if r.Contract == "Month-to-month": acts.append("Offer a 1-year contract with a first-year incentive.")
        if r.Tenure <= 12: acts.append("Schedule an onboarding check-in (months 1, 3, 6 and 9).")
        if r.PaymentMethod == "Electronic Check": acts.append("Test an offer to switch to automatic payment.")
        if r.MonthlyCharges > 100 and r.Tenure <= 12: acts.append("Review the bill and plan fit.")
        return acts
    if p >= TIER_MONITOR: return ["Monitor: include in the next routine engagement touch; no incentive."]
    return ["No retention action needed."]


class ChurnScorer:
    def __init__(self, bundle):
        self.model, self.background, self.threshold, self.metadata = bundle["model"], bundle["background"], bundle["threshold"], bundle["metadata"]

    @classmethod
    def load(cls, path=MODEL_PATH):
        return cls(joblib.load(path))

    def to_frame(self, records):
        df = pd.DataFrame(records)
        if df.empty: raise ValidationError(["no customers supplied"])
        issues = validate_frame(df)
        if issues: raise ValidationError(issues)
        return df

    def tier(self, p):
        return "High" if p >= self.threshold else ("Medium" if p >= TIER_MONITOR else "Low")

    def score(self, records, explain=True):
        df = self.to_frame(records); probs = self.model.predict_proba(df[INPUT_COLUMNS])[:, 1]; out = []
        for i, p in enumerate(probs):
            rec = df[INPUT_COLUMNS].iloc[[i]]; p = float(p)
            item = {"customer_id": str(df["CustomerID"].iloc[i]) if "CustomerID" in df.columns else None, "churn_probability": round(p, 4), "risk_tier": self.tier(p), "contact": bool(p >= self.threshold),
                    "expected_net_benefit_if_contacted": round(expected_net_benefit(p, float(rec.MonthlyCharges.iloc[0])), 1), "recommended_actions": recommend(rec, p, self.threshold)}
            if explain: item["top_risk_drivers"] = risk_drivers(self.model, rec, self.background)
            out.append(item)
        return out

    def info(self):
        return {**self.metadata, "decision_threshold": round(self.threshold, 4), "assumptions": {"save_rate": SAVE_RATE, "incentive_months": INCENTIVE_MONTHS, "horizon_months": HORIZON_MONTHS}, "loaded_at": dt.datetime.utcnow().isoformat() + "Z"}
