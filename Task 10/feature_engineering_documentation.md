# Feature Engineering Documentation

Customer churn project | 12 engineered features | implemented in `FeatureEngineer` (`src/preprocessing.py`) | descriptive statistics below use all 500 customers; value tests use training-set cross-validation.

## 1. Summary

| # | Feature | Type | Formula | Added AUC* | Consensus rank (of 23) |
|---|---|---|---|---|---|
| 1 | `EstimatedLifetimeValue` | Combination | Tenure x MonthlyCharges | +0.0004 | 6.0 |
| 2 | `PaymentEfficiency` | Ratio | TotalCharges / (Tenure x MonthlyCharges) | -0.0029 | 8.3 |
| 3 | `AvgMonthlySpend` | Ratio | TotalCharges / Tenure | -0.0035 | 7.0 |
| 4 | `BillingGap` | Difference | TotalCharges - Tenure x MonthlyCharges | -0.0002 | 7.8 |
| 5 | `ChargePerTenureMonth` | Ratio | MonthlyCharges / Tenure | +0.0010 | 3.2 |
| 6 | `LogTotalCharges` | Transformation | log(1 + TotalCharges) | -0.0006 | 13.7 |
| 7 | `IsNewCustomer` | Flag | Tenure <= 12 | +0.0106 | 2.5 |
| 8 | `TenureGroup` | Binning | 0-12 / 13-24 / 25-48 / 49+ months | +0.0111 | 2.3 |
| 9 | `IsHighCharge` | Flag | MonthlyCharges > 75th percentile of training data | +0.0008 | 13.3 |
| 10 | `IsAutoPay` | Flag | PaymentMethod in {Credit Card, Bank Transfer} | +0.0002 | 15.3 |
| 11 | `SeniorMonthToMonth` | Interaction | SeniorCitizen x (Contract == Month-to-month) | -0.0006 | 13.7 |
| 12 | `NewMonthToMonth` | Interaction | IsNewCustomer x (Contract == Month-to-month) | +0.0071 | 2.7 |

*AUC change when the feature is added to a logistic regression on the raw columns (baseline CV AUC 0.9806; all twelve together: 0.9908). Positive = helpful.

## 2. Feature catalogue

### `EstimatedLifetimeValue`

- **Type:** Combination
- **Formula:** Tenure x MonthlyCharges
- **Rationale:** Customer Lifetime Value proxy: revenue the customer should have generated so far.
- **Note:** Customer Lifetime Value proxy. Large for long-tenure, high-bill customers.
- **Median (stayed / churned):** 3,844.00 / 690.00; skew 0.80; range 30.00 to 13,124.00; scaled (Standard)
- **Added AUC:** +0.0004

### `PaymentEfficiency`

- **Type:** Ratio
- **Formula:** TotalCharges / (Tenure x MonthlyCharges)
- **Rationale:** Billed amount relative to what the plan implies; flags billing irregularities (note: TotalCharges is unreliable in this dataset).
- **Note:** Ratio near 1 would mean billing matches the plan. Here it is erratic because `TotalCharges` is unreliable.
- **Median (stayed / churned):** 0.98 / 5.61; skew 10.86; range 0.02 to 208.07; **capped at IQR fences in the pipeline**
- **Added AUC:** -0.0029

### `AvgMonthlySpend`

- **Type:** Ratio
- **Formula:** TotalCharges / Tenure
- **Rationale:** Average amount actually paid per month of tenure.
- **Note:** Another view of spend per month; inherits the TotalCharges problem.
- **Median (stayed / churned):** 104.47 / 666.50; skew 6.47; range 3.11 to 7,217.00; **capped at IQR fences in the pipeline**
- **Added AUC:** -0.0035

### `BillingGap`

- **Type:** Difference
- **Formula:** TotalCharges - Tenure x MonthlyCharges
- **Rationale:** Absolute under- or over-billing in currency units.
- **Note:** Signed difference; negative = billed less than expected.
- **Median (stayed / churned):** -85.00 / 3,255.00; skew -0.51; range -11,796.00 to 7,620.00; **capped at IQR fences in the pipeline**
- **Added AUC:** -0.0002

### `ChargePerTenureMonth`

- **Type:** Ratio
- **Formula:** MonthlyCharges / Tenure
- **Rationale:** Bill intensity relative to relationship length: high for new customers on expensive plans.
- **Note:** Explodes for customers in their first months; captures 'expensive plan, new relationship'.
- **Median (stayed / churned):** 2.77 / 20.29; skew 6.64; range 0.31 to 188.00; **capped at IQR fences in the pipeline**
- **Added AUC:** +0.0010

### `LogTotalCharges`

- **Type:** Transformation
- **Formula:** log(1 + TotalCharges)
- **Rationale:** Reduces skew of the cumulative amount.
- **Note:** Compresses the range of the cumulative amount.
- **Median (stayed / churned):** 8.32 / 8.42; skew -1.33; range 5.08 to 8.99; **capped at IQR fences in the pipeline**
- **Added AUC:** -0.0006

### `IsNewCustomer`

- **Type:** Flag
- **Formula:** Tenure <= 12
- **Rationale:** First-year customers are the high-risk group.
- **Note:** First-year flag; no customer past month 12 churned in this data.
- **Churn rate:** 0.0% when 0, 63.1% when 1 (84 customers have the flag)
- **Added AUC:** +0.0106

### `TenureGroup`

- **Type:** Binning
- **Formula:** 0-12 / 13-24 / 25-48 / 49+ months
- **Rationale:** Lifecycle stage; captures non-linear tenure effects.
- **Note:** Lifecycle bin; encoded ordinally.
- **Churn rate by level:** 0-12: 63.1%, 13-24: 0.0%, 25-48: 0.0%, 49+: 0.0%
- **Added AUC:** +0.0111

### `IsHighCharge`

- **Type:** Flag
- **Formula:** MonthlyCharges > 75th percentile of training data
- **Rationale:** High-bill customers; threshold learned on training data only.
- **Note:** Top-quartile bill. Cut-off learned on training data only.
- **Churn rate:** 10.1% when 0, 12.2% when 1 (123 customers have the flag)
- **Added AUC:** +0.0008

### `IsAutoPay`

- **Type:** Flag
- **Formula:** PaymentMethod in {Credit Card, Bank Transfer}
- **Rationale:** Automatic payment vs manual electronic cheque.
- **Note:** Automatic vs manual payment. **Redundant**: exactly the mirror of the Electronic Check indicator (r = -1.0).
- **Churn rate:** 11.0% when 0, 10.4% when 1 (337 customers have the flag)
- **Added AUC:** +0.0002

### `SeniorMonthToMonth`

- **Type:** Interaction
- **Formula:** SeniorCitizen x (Contract == Month-to-month)
- **Rationale:** Senior customers without a commitment.
- **Note:** Senior x month-to-month interaction.
- **Churn rate:** 8.5% when 0, 20.5% when 1 (88 customers have the flag)
- **Added AUC:** -0.0006

### `NewMonthToMonth`

- **Type:** Interaction
- **Formula:** IsNewCustomer x (Contract == Month-to-month)
- **Rationale:** New customer with no commitment: the strongest risk pocket seen in exploration.
- **Note:** New customer x month-to-month interaction; strongest single signal found.
- **Churn rate:** 3.9% when 0, 100.0% when 1 (35 customers have the flag)
- **Added AUC:** +0.0071

## 3. Pipeline treatment by group

| Group | Columns | Treatment |
|---|---|---|
| Numeric | Tenure, MonthlyCharges, TotalCharges, EstimatedLifetimeValue | StandardScaler |
| Skewed numeric | PaymentEfficiency, BillingGap, ChargePerTenureMonth, AvgMonthlySpend, LogTotalCharges | IQR capping, then StandardScaler |
| Ordinal | TenureGroup | OrdinalEncoder (0-12 < 13-24 < 25-48 < 49+) |
| Binary | PaperlessBilling | 0/1 |
| Nominal | PaymentMethod, Contract | One-hot |
| Flags | SeniorCitizen, IsNewCustomer, IsHighCharge, IsAutoPay, SeniorMonthToMonth, NewMonthToMonth | passthrough |

## 4. Leakage safeguards

- The only statistic `FeatureEngineer` learns is the 75th percentile of `MonthlyCharges` (`IsHighCharge`), computed in `fit()` on the training fold.
- Capping fences, scaler means and standard deviations, encoder categories and the selector are all fitted inside the pipeline, so cross-validation refits them per fold.
- No feature uses the target (`Churn`). Target encoding was only *compared* (cross-fitted) and is not in the pipeline.
- **Hindsight caveat:** `NewMonthToMonth` and `IsNewCustomer` were suggested by earlier exploratory analysis of this dataset.

## 5. Known issues and recommendations

1. **Fix `TotalCharges` at the source.** Four features depend on it (`PaymentEfficiency`, `BillingGap`, `AvgMonthlySpend`, `LogTotalCharges`) and all four slightly reduce accuracy.
2. **Drop `IsAutoPay`** in a production version: it duplicates the Electronic Check indicator.
3. **Retest on new data.** Tenure-based features dominate here because every churner is in their first year; that may not hold elsewhere.
4. **Adding a feature:** edit `FeatureEngineer.transform` and list the column in the matching group in `src/preprocessing.py`.
