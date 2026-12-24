# Technical Documentation

## 1. Methodology

1. **Validation:** schema, range and category checks (`src/data.py`); `TotalCharges` flagged (matches Tenure x MonthlyCharges within 10% for 6.4% of rows) and excluded.
2. **Split:** stratified 80/20 (seed 42): 400 train / 100 test, test locked until final evaluation.
3. **Features:** stateless `ChurnFeatures` transformer, 15 model columns (5 engineered).
4. **Model selection:** logistic regression, random forest, gradient boosting; 5-fold CV x 3 repeats; PR-AUC primary, Brier/log-loss secondary; simplest model within noise wins.
5. **Tuning:** randomised search, 15 settings, 5-fold CV, PR-AUC.
6. **Calibration:** raw vs Platt vs isotonic on out-of-fold predictions; raw model kept (lowest Brier).
7. **Decision threshold:** analytic break-even 0.278 (empirical optimum on training OOF: 0.22).
8. **Evaluation:** locked test set once; bootstrap intervals; subgroup and ablation analyses.
9. **Export:** model refit on all labelled data; bundle = pipeline + threshold + background sample + metadata.

## 2. Results

| Model (CV, training data) | PR-AUC | ROC-AUC | Brier | Log-loss |
|---|---|---|---|---|
| Logistic regression | 0.951 ± 0.034 | 0.993 ± 0.005 | 0.0240 | 0.072 |
| Random forest | 0.951 ± 0.029 | 0.993 ± 0.004 | 0.0224 | 0.070 |
| Gradient boosting | 0.943 ± 0.041 | 0.987 ± 0.020 | 0.0241 | 0.083 |

Tuned logistic regression: C = 0.0588, CV PR-AUC 0.958.

| Test metric (train-only fit) | Value |
|---|---|
| roc_auc | 0.9939 |
| pr_auc | 0.9517 |
| brier | 0.0289 |
| precision | 0.9000 |
| recall | 0.8182 |
| f1 | 0.8571 |
| accuracy | 0.9700 |
| 95% interval ROC-AUC | 0.980 to 1.000 |
| 95% interval PR-AUC | 0.849 to 1.000 |
| Confusion (TN/FP/FN/TP) | 88/1/2/9 |

Subgroup recall (out-of-fold, training data):

| Group | Value | Customers | Churners | Recall |
|---|---|---|---|---|
| SeniorCitizen | 0 | 198 | 23 | 0.83 |
| SeniorCitizen | 1 | 202 | 19 | 0.89 |
| Contract | Month-to-month | 132 | 29 | 1.00 |
| Contract | One year | 149 | 5 | 0.20 |
| Contract | Two year | 119 | 8 | 0.75 |
| PaymentMethod | Bank Transfer | 124 | 8 | 0.75 |
| PaymentMethod | Credit Card | 139 | 18 | 0.89 |
| PaymentMethod | Electronic Check | 137 | 16 | 0.88 |
| PaperlessBilling | No | 214 | 22 | 0.86 |
| PaperlessBilling | Yes | 186 | 20 | 0.85 |

Ablation: without tenure-based features, CV ROC-AUC 0.743 (vs 0.994); PR-AUC 0.333 (vs 0.958).

## 3. Code structure

```
src/config.py      constants and economics assumptions
src/data.py        loading, dictionary, validation, quality report, split
src/features.py    ChurnFeatures (stateless)
src/modeling.py    compare, tune, calibrate, metrics, bootstrap, subgroups
src/economics.py   campaign outcome, threshold sweep
src/explain.py     per-customer risk drivers (occlusion)
src/predict.py     ChurnScorer (validate -> score -> explain -> recommend)
src/monitoring.py  PSI drift report
src/train.py       end-to-end training and export
deployment/app.py  Flask API + frontend
tests/             19 pytest cases
```

## 4. API reference

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Web frontend |
| `/health` | GET | Liveness and model version |
| `/api/model` | GET | Model card summary, decision threshold, assumptions |
| `/api/schema` | GET | Field definitions and examples |
| `/api/predict` | POST | One customer (JSON) with drivers and actions |
| `/api/predict_batch` | POST | `{"customers": [...]}`, up to 1,000; `?explain=true` adds drivers |
| `/api/score_csv` | POST | CSV upload (`file`) or raw CSV body, up to 1,000 rows |

Fields: `Tenure` (0-120), `MonthlyCharges` (0-1000), `Contract` (Month-to-month / One year / Two year), `PaymentMethod` (Bank Transfer / Credit Card / Electronic Check), `PaperlessBilling` (Yes / No), `SeniorCitizen` (0 / 1), optional `CustomerID`. Errors: HTTP 422 `{"error": "validation_failed", "details": [...]}`.

Example response (abridged):

```json
{
  "customer_id": "A",
  "churn_probability": 0.9514,
  "risk_tier": "High",
  "contact": true,
  "expected_net_benefit_if_contacted": 291.0,
  "top_risk_drivers": [
    {
      "feature": "Tenure",
      "value": "4 months",
      "effect_points": 69.9,
      "direction": "raises risk"
    },
    {
      "feature": "Contract",
      "value": "Month-to-month",
      "effect_points": 33.7,
      "direction": "raises risk"
    },
    {
      "feature": "Monthly charge",
      "value": "120",
      "effect_points": 1.9,
      "direction": "raises risk"
    }
  ]
}
```

Measured latency: median 22 ms, p95 32 ms.

## 5. Running it

```bash
pip install -r requirements.txt
python -m src.train
python -m pytest -q
python deployment/app.py          # http://127.0.0.1:5000
gunicorn --bind 0.0.0.0:5000 "deployment.app:create_app()"
docker build -f deployment/Dockerfile -t churn-scorer .   # Dockerfile provided; image not built in the authoring environment
```

## 6. Monitoring

PSI per input feature (`src/monitoring.py`): < 0.10 stable, 0.10-0.25 watch, > 0.25 act. Use at least a few hundred recent customers (100 test rows show sampling noise of 0.1-0.15). Retrain quarterly or on an alert.

## 7. Limitations

Small sample (53 churners); probably synthetic data; tenure does nearly all the work; weak recall on one-year contracts; two features suggested by earlier exploration of the same data; assumption-based economics; one-feature-at-a-time risk drivers; no authentication/HTTPS in the demo service.
