"""Data loading, data dictionary, validation and quality reporting."""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from .config import RAW_CHURN, SEED

CONTRACTS = ["Month-to-month", "One year", "Two year"]
PAYMENTS = ["Bank Transfer", "Credit Card", "Electronic Check"]
CATEGORIES = {"Contract": CONTRACTS, "PaymentMethod": PAYMENTS, "PaperlessBilling": ["No", "Yes"]}
RANGES = {"Tenure": (0, 120), "MonthlyCharges": (0, 1000), "SeniorCitizen": (0, 1)}
INPUT_COLUMNS = ["Tenure", "MonthlyCharges", "Contract", "PaymentMethod", "PaperlessBilling", "SeniorCitizen"]   # what the model needs at prediction time

DATA_DICTIONARY = [
    {"column": "CustomerID", "type": "text", "role": "identifier", "description": "Unique customer id (C00001 to C00500)", "valid_values": "unique", "used_by_model": "no"},
    {"column": "Tenure", "type": "integer", "role": "predictor", "description": "Months the customer has been subscribed", "valid_values": "0 to 120", "used_by_model": "yes"},
    {"column": "MonthlyCharges", "type": "integer", "role": "predictor", "description": "Current monthly bill (currency units)", "valid_values": "0 to 1000", "used_by_model": "yes"},
    {"column": "TotalCharges", "type": "integer", "role": "excluded", "description": "Cumulative amount billed as recorded. Does not reconcile with Tenure x MonthlyCharges (see quality report)", "valid_values": ">= 0", "used_by_model": "no"},
    {"column": "Contract", "type": "category", "role": "predictor", "description": "Contract type", "valid_values": ", ".join(CONTRACTS), "used_by_model": "yes"},
    {"column": "PaymentMethod", "type": "category", "role": "predictor", "description": "How the customer pays", "valid_values": ", ".join(PAYMENTS), "used_by_model": "yes"},
    {"column": "PaperlessBilling", "type": "category", "role": "predictor", "description": "Enrolled in paperless billing", "valid_values": "Yes, No", "used_by_model": "yes"},
    {"column": "SeniorCitizen", "type": "binary", "role": "predictor", "description": "1 if the customer is a senior citizen", "valid_values": "0, 1", "used_by_model": "yes"},
    {"column": "Churn", "type": "binary", "role": "target", "description": "1 if the customer left (the value to predict)", "valid_values": "0, 1", "used_by_model": "target"},
]


def load_raw(path=RAW_CHURN):
    return pd.read_csv(path)


def validate_frame(df, require_target=False):
    """Return a list of human-readable problems found in a dataframe of customers (empty list = valid)."""
    issues = []; need = INPUT_COLUMNS + (["Churn"] if require_target else [])
    missing = [c for c in need if c not in df.columns]
    if missing: return [f"missing columns: {missing}"]
    for c in need:
        n = int(df[c].isna().sum())
        if n: issues.append(f"{c}: {n} missing value(s)")
    for c, (lo, hi) in RANGES.items():
        bad = df[c].notna() & ~pd.to_numeric(df[c], errors="coerce").between(lo, hi)
        if bad.any(): issues.append(f"{c}: {int(bad.sum())} value(s) outside [{lo}, {hi}] or not numeric")
    for c, allowed in CATEGORIES.items():
        bad = df[c].notna() & ~df[c].isin(allowed)
        if bad.any(): issues.append(f"{c}: {int(bad.sum())} value(s) not in {allowed}")
    if require_target and df["Churn"].notna().any() and not df["Churn"].dropna().isin([0, 1]).all(): issues.append("Churn: values other than 0/1")
    if "CustomerID" in df.columns and df["CustomerID"].duplicated().any(): issues.append(f"CustomerID: {int(df['CustomerID'].duplicated().sum())} duplicate id(s)")
    return issues


def quality_report(df):
    exp = df.Tenure * df.MonthlyCharges
    return {"rows": int(len(df)), "columns": int(df.shape[1]), "missing_cells": int(df.isna().sum().sum()), "duplicate_rows": int(df.duplicated().sum()), "duplicate_ids": int(df.CustomerID.duplicated().sum()),
            "validation_issues": validate_frame(df, require_target=True), "churn_rate": float(df.Churn.mean()), "n_churned": int(df.Churn.sum()),
            "totalcharges_within_10pct": float(((df.TotalCharges - exp).abs() <= 0.1 * exp).mean()), "max_churn_tenure": int(df.loc[df.Churn == 1, "Tenure"].max())}


def split(df, test_size=0.2):
    """One stratified train/test split, made once. The test set stays locked until the final evaluation."""
    return train_test_split(df, test_size=test_size, stratify=df.Churn, random_state=SEED)
