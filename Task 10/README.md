# Customer Churn Prediction: Preprocessing, Feature Engineering and Pipeline

Builds a documented, leakage-safe scikit-learn pipeline that turns raw customer records into a churn probability, and tests every preprocessing choice with cross-validation.

## What is covered

| Requirement | Delivered |
|---|---|
| 3+ encoding methods | 5 compared: label, ordinal, one-hot, frequency, target (pipeline uses one-hot, ordinal, label) |
| 2 scaling techniques | 3 compared: Min-Max, Standard, Robust, across 4 algorithms |
| Outlier handling | IQR and Z-score detection; capping vs removal vs log transform compared |
| 5+ engineered features | 12, each tested for added value |
| Feature selection | Correlation, ANOVA F, mutual information, forest importance, L1, RFE + consensus |
| Complete pipeline | One `Pipeline`: raw row in, churn probability out; saved with joblib and re-tested |
| Documentation | `preprocessing_report.md`, `feature_engineering_documentation.md`, 15-page PDF |

## Key results

- Cross-validated ROC-AUC: raw-feature baseline **0.981** -> engineered logistic regression **0.991** -> selected random forest **0.993**.
- Test set (11 churners): ROC-AUC **0.998**; with a threshold tuned on training data (0.33) recall 0.91, precision 0.91.
- Outliers in the engineered ratio features are mostly brand-new customers who churn: **removing them destroys the model** (AUC 0.87); capping keeps every row.
- `Contract` is better **one-hot** than ordinal for linear models (churn is not monotone in contract length).
- **Honest caveat:** tenure nearly separates churners in this dataset. Without tenure-derived features CV AUC falls to 0.72, so feature engineering has limited headroom; billing features built from the unreliable `TotalCharges` slightly hurt.

## Files

| File | Purpose |
|---|---|
| `churn_prediction_pipeline.ipynb` | Days 1-7, executed with outputs |
| `churn_data.csv` | Raw data (500 customers) |
| `preprocessing_report.md` | Every preprocessing step and decision |
| `feature_engineering_documentation.md` | Catalogue of the 12 engineered features |
| `requirements.txt` | Dependencies |
| `src/preprocessing.py` | `FeatureEngineer`, `OutlierCapper`, `FrequencyEncoder`, `build_pipeline` |
| `reports/preprocessing_pipeline_report.pdf` | 15-page detailed report |
| `models/churn_pipeline.joblib` | Fitted pipeline |
| `data/` | `churn_processed.csv` (preprocessed matrix), `churn_risk_scores.csv` (in-sample scores) |
| `figures/` | 14 charts; `reports/results.json` holds every quoted number |

## Use

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace churn_prediction_pipeline.ipynb
python src/build_docs.py        # rebuild the markdown docs and PDF
```
```python
import sys, joblib, pandas as pd
sys.path.insert(0, "src")                      # lets joblib find the custom transformers
pipe = joblib.load("models/churn_pipeline.joblib")
new = pd.read_csv("churn_data.csv").drop(columns="Churn")
new["churn_probability"] = pipe.predict_proba(new)[:, 1]
```
Author: Gautam Kurpatwar (github.com/GK3210)
