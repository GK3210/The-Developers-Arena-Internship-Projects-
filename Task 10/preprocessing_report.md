# Preprocessing Report: Customer Churn Prediction

**Author:** Gautam Kurpatwar | **Data:** `churn_data.csv` (500 customers, 9 columns) | **Code:** `churn_prediction_pipeline.ipynb`, `src/preprocessing.py` | **Detailed 15-page report:** `reports/preprocessing_pipeline_report.pdf`

## 1. Overview

Goal: convert raw customer records into model-ready features and predict churn (10.6% of customers). Every learned preprocessing step is fitted on the training split only (400 customers; test set 100) and chained in one scikit-learn pipeline. Seed: 42.

| Requirement | Done |
|---|---|
| 3+ encoding methods | 5 compared (label, ordinal, one-hot, frequency, target); pipeline uses one-hot, ordinal, label |
| 2 scaling techniques | 3 compared (Min-Max, Standard, Robust) |
| 5+ engineered features | 12 (see `feature_engineering_documentation.md`) |
| Complete preprocessing pipeline | `build_pipeline()` in `src/preprocessing.py`; saved to `models/churn_pipeline.joblib` |
| Document all steps | this file |

## 2. Step-by-step record

### Step 1: Data audit

- 500 rows, 9 columns; **0 missing values, 0 duplicates**; no type conversions needed.
- `CustomerID` is an identifier and is dropped inside the pipeline.
- Class balance: 53 churners (10.6%). Accuracy is therefore not used; ROC-AUC, average precision, recall, precision and F1 are.
- **Data issue:** `TotalCharges` matches `Tenure x MonthlyCharges` (within 10%) for only 6.4% of rows. It is kept, but features derived from it are treated with suspicion.
- Split: stratified 400/100 train/test (42 and 11 churners). Test set used once.

### Step 2: Categorical encoding

| Column | Type | Encoding used | Reason |
|---|---|---|---|
| Contract | Nominal (3) | One-hot | Beat ordinal in CV for logistic regression (churn is not monotone in contract length) |
| PaymentMethod | Nominal (3) | One-hot | No order; few categories |
| TenureGroup (engineered) | Ordinal (4) | Ordinal, order 0-12 < 13-24 < 25-48 < 49+ | Levels truly ordered |
| PaperlessBilling | Binary | Label (No=0, Yes=1) | Two categories |

Encodings compared on `Contract + MonthlyCharges` (cross-validated ROC-AUC, training set):

| Encoding | Logistic regression | Decision tree (depth 3) |
|---|---|---|
| Frequency | 0.6051 | 0.6929 |
| Label (arbitrary codes) | 0.5988 | 0.6932 |
| One-hot | 0.7469 | 0.6721 |
| Ordinal (explicit order) | 0.7043 | 0.6721 |
| Target (cross-fitted) | 0.7097 | 0.6865 |

Arbitrary label codes impose a false order and hurt the linear model; the tree is almost indifferent. Frequency and target encoding are documented alternatives for high-cardinality columns. Unseen categories are ignored safely (`handle_unknown='ignore'`).

![Encoding comparison](figures/03_encoding_comparison.png)

### Step 3: Feature scaling

| Scaler | Formula |
|---|---|
| Min-Max | (x - min) / (max - min) |
| Standard | (x - mean) / std |
| Robust | (x - median) / IQR |

Cross-validated ROC-AUC by scaler and algorithm:

| Algorithm | None | Min-Max | Standard | Robust |
|---|---|---|---|---|
| Logistic regression | 0.9877 | 0.9916 | 0.9907 | 0.9908 |
| KNN (k=15) | 0.8877 | 0.9930 | 0.9811 | 0.9865 |
| SVM (RBF) | 0.9142 | 0.9858 | 0.9846 | 0.9849 |
| Random forest | 0.9913 | 0.9914 | 0.9913 | 0.9915 |

Scaling is essential for KNN and SVM, helpful for logistic regression, irrelevant for forests. Differences among the three scalers are small. **Decision:** `StandardScaler` (default; configurable via `scaler=`). Fitted on training data only.

### Step 4: Outliers

Rules: **IQR** (outside Q1 - 1.5 IQR, Q3 + 1.5 IQR) and **Z-score** (|z| > 3).

| Feature | Origin | Skew | IQR outliers | Z>3 outliers |
|---|---|---|---|---|
| Tenure | raw | -0.10 | 0 | 0 |
| MonthlyCharges | raw | -0.09 | 0 | 0 |
| TotalCharges | raw | -0.04 | 0 | 0 |
| EstimatedLifetimeValue | engineered | 0.81 | 2 | 0 |
| PaymentEfficiency | engineered | 6.00 | 54 | 9 |
| BillingGap | engineered | -0.52 | 8 | 1 |
| ChargePerTenureMonth | engineered | 6.11 | 52 | 8 |
| AvgMonthlySpend | engineered | 6.34 | 49 | 10 |
| LogTotalCharges | engineered | -1.44 | 14 | 8 |

- Raw columns: **no outliers**. Detector sanity check (5 injected extreme bills): IQR 5/5, Z-score 5/5.
- Engineered ratios have outliers, but they are mostly brand-new customers: for `ChargePerTenureMonth`, 67% of outliers churn versus 2% of the rest, and they hold 83% of all churners.

| Strategy | CV ROC-AUC |
|---|---|
| Do nothing | 0.9888 |
| Cap at IQR fences (1.5) | 0.9907 |
| Cap at mean +/- 3 SD (Z-score) | 0.9902 |
| Remove outlier rows (drops 25% of rows, 97% of churners) | 0.8667 |

**Decision:** cap the five skewed engineered features at IQR fences (fitted on training data); never delete rows.

### Step 5: Feature engineering

12 features created (full catalogue in `feature_engineering_documentation.md`): `EstimatedLifetimeValue`, `PaymentEfficiency`, `AvgMonthlySpend`, `BillingGap`, `ChargePerTenureMonth`, `LogTotalCharges`, `IsNewCustomer`, `TenureGroup`, `IsHighCharge`, `IsAutoPay`, `SeniorMonthToMonth`, `NewMonthToMonth`.

Adding all twelve to a raw-feature logistic regression raises CV AUC from 0.9806 to 0.9908. Helpful: TenureGroup, IsNewCustomer, NewMonthToMonth. Slightly harmful: PaymentEfficiency, AvgMonthlySpend, LogTotalCharges (built from the unreliable `TotalCharges`).

### Step 6: Feature selection

23 candidate columns after encoding. Six methods (correlation, ANOVA F, mutual information, random-forest importance, L1 coefficients, RFE) were ranked and averaged.

| Consensus rank | Feature |
|---|---|
| 1 | TenureGroup |
| 2 | IsNewCustomer |
| 3 | NewMonthToMonth |
| 4 | ChargePerTenureMonth |
| 5 | Tenure |
| 6 | EstimatedLifetimeValue |

Redundancies: `Tenure` / `TenureGroup` (r = 0.95); `TotalCharges` / `LogTotalCharges` (r = 0.94); `PaymentMethod_Electronic Check` / `IsAutoPay` (r = -1.00). CV AUC is flat from 2 features upward. L1 selector keeps 5 (MonthlyCharges, ChargePerTenureMonth, TenureGroup, Contract_One year, NewMonthToMonth) at AUC 0.991 vs 0.991 for all features. The selector is an optional pipeline stage.

### Step 7: Pipeline

```
raw DataFrame
 -> FeatureEngineer          (drop CustomerID, add 12 features, learn high-bill cut-off)
 -> ColumnTransformer
      numeric (4)          StandardScaler
      skewed numeric (5)   OutlierCapper(IQR) -> StandardScaler
      TenureGroup          OrdinalEncoder
      PaperlessBilling     OrdinalEncoder (No=0, Yes=1)
      PaymentMethod, Contract  OneHotEncoder(handle_unknown='ignore')
      6 flags              passthrough
 -> [optional] SelectFromModel(L1 logistic)
 -> classifier -> churn probability
```

```python
import joblib, pandas as pd
pipe = joblib.load('models/churn_pipeline.joblib')
probs = pipe.predict_proba(pd.read_csv('churn_data.csv').drop(columns='Churn'))[:, 1]
```

End-to-end test passed: reloaded pipeline reproduces predictions, handles an unseen payment method and single rows.

## 3. Results

| Model (5-fold x 3 repeats, training set) | ROC-AUC | Avg precision | Recall | Precision |
|---|---|---|---|---|
| Logistic regression (L2) | 0.9908 | 0.932 | 0.970 | 0.691 |
| Logistic regression + L1 selector | 0.9908 | 0.924 | 0.985 | 0.698 |
| Random forest | 0.9932 | 0.951 | 0.788 | 0.855 |
| Gradient boosting | 0.9838 | 0.935 | 0.797 | 0.856 |
| Baseline: raw features only (logistic) | 0.9808 | 0.876 | 0.947 | 0.538 |

Selected by CV: **Random forest**. Test set (11 churners): ROC-AUC 0.998, average precision 0.986. At threshold 0.5: precision 1.000, recall 0.636. With the threshold tuned on training out-of-fold predictions (0.33): precision 0.909, recall 0.909, F1 0.909. Raw-feature baseline on test: ROC-AUC 0.982, precision 0.611.

![Test evaluation](figures/14_test_evaluation.png)

## 4. Limitations

- **Tenure dominates.** Without tenure-derived features CV AUC falls from 0.991 to 0.725.
- Only 53 churners (11 in the test set): small differences are noise.
- Two features were suggested by earlier exploration of this dataset (small hindsight effect).
- `TotalCharges` is unreliable; the data looks synthetic.
