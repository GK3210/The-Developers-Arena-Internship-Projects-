"""Reusable preprocessing components for the customer-churn pipeline.

Everything that learns from data (thresholds, fences, encoders, scalers) is *fitted on the
training split only* and then re-applied, so no information leaks from the test set.
"""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, OrdinalEncoder, RobustScaler, StandardScaler

# --------------------------------------------------------------------------- column groups
CONTRACT_ORDER = ["Month-to-month", "One year", "Two year"]
TENURE_GROUP_ORDER = ["0-12", "13-24", "25-48", "49+"]
RAW_NUMERIC = ["Tenure", "MonthlyCharges", "TotalCharges"]

NUM_PLAIN = ["Tenure", "MonthlyCharges", "TotalCharges", "EstimatedLifetimeValue"]
NUM_SKEWED = ["PaymentEfficiency", "BillingGap", "ChargePerTenureMonth", "AvgMonthlySpend", "LogTotalCharges"]   # heavy-tailed / skewed: capped, then scaled
ORDINAL_COLS = ["TenureGroup"]
BINARY_COLS = ["PaperlessBilling"]
NOMINAL_COLS = ["PaymentMethod", "Contract"]      # Contract: one-hot beat ordinal in cross-validation (see notebook, Day 2)
FLAG_COLS = ["SeniorCitizen", "IsNewCustomer", "IsHighCharge", "IsAutoPay", "SeniorMonthToMonth", "NewMonthToMonth"]
ENGINEERED = ["EstimatedLifetimeValue", "PaymentEfficiency", "AvgMonthlySpend", "BillingGap", "ChargePerTenureMonth", "LogTotalCharges",
              "IsNewCustomer", "TenureGroup", "IsHighCharge", "IsAutoPay", "SeniorMonthToMonth", "NewMonthToMonth"]

SCALERS = {"standard": StandardScaler, "minmax": MinMaxScaler, "robust": RobustScaler, "none": None}


# --------------------------------------------------------------------------- transformers
class FeatureEngineer(BaseEstimator, TransformerMixin):
    """Raw customer table -> table with 12 engineered columns (CustomerID dropped)."""

    def __init__(self, high_charge_quantile=0.75):
        self.high_charge_quantile = high_charge_quantile

    def fit(self, X, y=None):
        # the only learned quantity: the "high bill" cut-off (taken from training data only)
        self.high_charge_threshold_ = float(np.quantile(X["MonthlyCharges"], self.high_charge_quantile))
        return self

    def transform(self, X):
        out = X.drop(columns=["CustomerID"], errors="ignore").copy()
        tenure = X["Tenure"].clip(lower=1)                       # guard against division by zero
        expected = X["Tenure"] * X["MonthlyCharges"]
        is_mtm = (X["Contract"] == "Month-to-month").astype(int)
        out["EstimatedLifetimeValue"] = expected                                          # revenue a customer should have generated
        out["PaymentEfficiency"] = (X["TotalCharges"] / expected.replace(0, np.nan)).fillna(1.0)  # billed / expected
        out["AvgMonthlySpend"] = X["TotalCharges"] / tenure
        out["BillingGap"] = X["TotalCharges"] - expected
        out["ChargePerTenureMonth"] = X["MonthlyCharges"] / tenure                        # bill intensity early in life
        out["LogTotalCharges"] = np.log1p(X["TotalCharges"])
        out["IsNewCustomer"] = (X["Tenure"] <= 12).astype(int)
        out["TenureGroup"] = pd.cut(X["Tenure"], [-np.inf, 12, 24, 48, np.inf], labels=TENURE_GROUP_ORDER).astype(str)
        out["IsHighCharge"] = (X["MonthlyCharges"] > self.high_charge_threshold_).astype(int)
        out["IsAutoPay"] = X["PaymentMethod"].isin(["Credit Card", "Bank Transfer"]).astype(int)
        out["SeniorMonthToMonth"] = X["SeniorCitizen"] * is_mtm
        out["NewMonthToMonth"] = out["IsNewCustomer"] * is_mtm
        return out



class FrequencyEncoder(BaseEstimator, TransformerMixin):
    """Replaces each category by its relative frequency in the training data (unseen categories -> 0)."""

    def fit(self, X, y=None):
        X = pd.DataFrame(X)
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.freq_ = [X[c].value_counts(normalize=True).to_dict() for c in X.columns]
        return self

    def transform(self, X):
        X = pd.DataFrame(X, columns=self.feature_names_in_)
        return np.column_stack([X[c].map(f).fillna(0.0).to_numpy(float) for c, f in zip(X.columns, self.freq_)])

    def get_feature_names_out(self, input_features=None):
        return self.feature_names_in_ if input_features is None else np.asarray(input_features, dtype=object)


class OutlierCapper(BaseEstimator, TransformerMixin):
    """Winsorises numeric columns. method='iqr' -> [Q1-k*IQR, Q3+k*IQR]; method='zscore' -> mean +/- k*std. Bounds learned in fit()."""

    def __init__(self, method="iqr", factor=1.5):
        self.method, self.factor = method, factor

    def fit(self, X, y=None):
        self.feature_names_in_ = np.asarray(getattr(X, "columns", [f"x{i}" for i in range(np.asarray(X).shape[1])]), dtype=object)
        A = np.asarray(X, float)
        if self.method == "iqr":
            q1, q3 = np.percentile(A, [25, 75], axis=0); iqr = q3 - q1
            self.lower_, self.upper_ = q1 - self.factor * iqr, q3 + self.factor * iqr
        elif self.method == "zscore":
            m, s = A.mean(0), A.std(0)
            self.lower_, self.upper_ = m - self.factor * s, m + self.factor * s
        else:
            raise ValueError("method must be 'iqr' or 'zscore'")
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, float), self.lower_, self.upper_)

    def get_feature_names_out(self, input_features=None):
        return self.feature_names_in_ if input_features is None else np.asarray(input_features, dtype=object)


# --------------------------------------------------------------------------- pipeline builders
def _scaler(name):
    cls = SCALERS[name]
    return "passthrough" if cls is None else cls()


def build_preprocessor(engineered=True, scaler="standard", cap_method="iqr", cap_factor=1.5):
    """ColumnTransformer: ordinal (TenureGroup) + binary label encoding (PaperlessBilling), one-hot (PaymentMethod, Contract), capped+scaled numerics, passthrough flags."""
    if engineered:
        plain, skewed, ordinal, flags = NUM_PLAIN, NUM_SKEWED, ORDINAL_COLS, FLAG_COLS
        cats = [TENURE_GROUP_ORDER]
    else:                                                   # baseline: raw columns only
        plain, skewed, ordinal, flags = RAW_NUMERIC, [], [], ["SeniorCitizen"]
        cats = []
    steps = [("num", Pipeline([("scale", _scaler(scaler))]), plain)]
    if skewed:
        steps.append(("num_capped", Pipeline([("cap", OutlierCapper(cap_method, cap_factor)), ("scale", _scaler(scaler))]), skewed))
    if ordinal:
        steps.append(("ordinal", OrdinalEncoder(categories=cats), ordinal))
    steps += [("binary", OrdinalEncoder(categories=[["No", "Yes"]]), BINARY_COLS),
              ("nominal", OneHotEncoder(handle_unknown="ignore", sparse_output=False), NOMINAL_COLS),
              ("flags", "passthrough", flags)]
    return ColumnTransformer(steps, verbose_feature_names_out=False).set_output(transform="pandas")


def build_pipeline(model, engineered=True, scaler="standard", cap_method="iqr", selector=None):
    """Raw dataframe in -> churn probability out. Optional `selector` is an sklearn feature selector."""
    # The baseline (engineered=False) also runs FeatureEngineer so both variants share the same input format;
    # its ColumnTransformer simply ignores the engineered columns.
    steps = [("engineer", FeatureEngineer()), ("preprocess", build_preprocessor(engineered, scaler, cap_method))]
    if selector is not None:
        steps.append(("select", selector))
    steps.append(("model", model))
    return Pipeline(steps)
