"""Feature engineering as a stateless scikit-learn transformer (nothing is learned, so nothing can leak)."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from .data import CONTRACTS, PAYMENTS

FEATURE_COLUMNS = (["Tenure", "MonthlyCharges", "SeniorCitizen", "PaperlessBilling"] + [f"Contract_{c}" for c in CONTRACTS] + [f"PaymentMethod_{p}" for p in PAYMENTS]
                   + ["TenureGroup", "IsNewCustomer", "LogChargePerTenureMonth", "IsAutoPay", "NewMonthToMonth"])
ENGINEERED = ["TenureGroup", "IsNewCustomer", "LogChargePerTenureMonth", "IsAutoPay", "NewMonthToMonth"]
FEATURE_NOTES = {
    "TenureGroup": "Lifecycle stage: 0 = first year (0-12 months), 1 = 13-24, 2 = 25-48, 3 = 49+",
    "IsNewCustomer": "1 if tenure is 12 months or less",
    "LogChargePerTenureMonth": "log(1 + MonthlyCharges / max(Tenure, 1)): bill intensity relative to relationship length, log-scaled to tame extreme values for brand-new customers",
    "IsAutoPay": "1 if the customer pays by credit card or bank transfer (automatic) rather than electronic cheque",
    "NewMonthToMonth": "1 if the customer is in their first year and on a month-to-month contract (no commitment yet)"}


class ChurnFeatures(BaseEstimator, TransformerMixin):
    """Raw customer columns -> numeric model matrix with a fixed column order. Unseen categories become all-zero indicators."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = pd.DataFrame(X).copy(); out = pd.DataFrame(index=X.index)
        out["Tenure"] = X["Tenure"].astype(float); out["MonthlyCharges"] = X["MonthlyCharges"].astype(float); out["SeniorCitizen"] = X["SeniorCitizen"].astype(float)
        out["PaperlessBilling"] = (X["PaperlessBilling"] == "Yes").astype(float)
        for c in CONTRACTS: out[f"Contract_{c}"] = (X["Contract"] == c).astype(float)
        for p in PAYMENTS: out[f"PaymentMethod_{p}"] = (X["PaymentMethod"] == p).astype(float)
        out["TenureGroup"] = pd.cut(X["Tenure"].astype(float), [-np.inf, 12, 24, 48, np.inf], labels=[0, 1, 2, 3]).astype(float)
        out["IsNewCustomer"] = (X["Tenure"] <= 12).astype(float)
        out["LogChargePerTenureMonth"] = np.log1p(X["MonthlyCharges"].astype(float) / X["Tenure"].astype(float).clip(lower=1))
        out["IsAutoPay"] = X["PaymentMethod"].isin(["Credit Card", "Bank Transfer"]).astype(float)
        out["NewMonthToMonth"] = out["IsNewCustomer"] * out["Contract_Month-to-month"]
        return out[FEATURE_COLUMNS]
