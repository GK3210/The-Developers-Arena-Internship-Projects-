# Customer Segmentation & Prediction

Clusters 500 customers into segments, builds and tunes a churn-prediction model for each segment, compares them with one global model, and turns the results into business recommendations.

## Customer segments
**Electronic-Check Payers** (33%), **Bank-Transfer Regulars** (32%), **Paper-Billed Card Users** (19%), **Digital Card Users** (16%)

Segments are defined by monthly spend, seniority, paperless billing and payment method (tenure and contract are predictors, not clustering inputs, because every churner has tenure of 11 months or less and clustering on tenure would put all churners in one cluster).

## Model performance (tuned Random Forest per segment, nested cross-validation)

| Segment | Accuracy | Precision | Recall | F1 | ROC-AUC | Global model F1 / AUC |
|---|---|---|---|---|---|---|
| Electronic-Check Payers | 97.3% | 0.91 | 0.85 | 0.87 | 0.99 | 0.90 / 1.00 |
| Bank-Transfer Regulars | 96.4% | 0.84 | 0.61 | 0.70 | 0.97 | 0.74 / 0.99 |
| Paper-Billed Card Users | 92.4% | 0.64 | 0.63 | 0.63 | 0.97 | 0.84 / 0.99 |
| Digital Card Users | 93.9% | 0.85 | 0.79 | 0.81 | 0.98 | 0.86 / 0.99 |
| All customers | 95.5% | 0.82 | 0.74 | 0.78 | 0.98 | 0.84 / 0.99 |

## Findings you should know about
- **The data has no strong natural clusters.** Silhouette is modest (0.34 for k = 4), and the segments mainly mirror payment and billing columns. They do not differ significantly in spend, tenure or age, and their churn rates are not significantly different (chi-square p = 0.11).
- **Ward hierarchical clustering gives the identical partition; DBSCAN is unsuitable** (mostly 0/1 inputs).
- **A single global model is as good as or better than the segment models** (each segment has only 10-18 churners). Use the global model for scoring and the segments to choose the retention channel.
- **Tenure drives churn in every segment**; payment/billing columns carry almost no predictive weight.
- Targeted outreach returns about 1.9x (net 14,358 a year) under stated assumptions (30% save rate, 1-month offer); contacting everyone loses money. A pilot is needed to measure the real save rate.
- The data looks synthetic; treat results as a demonstration of method.

## Files

| File | Purpose |
|---|---|
| `customer_segmentation.ipynb` | Days 1-7, executed with outputs |
| `segmentation_data.csv` | Original data + segment, hierarchical and DBSCAN labels, out-of-fold churn risk, risk tier |
| `segment_profiles.md` | Profile, rules, strategy and economics for each segment |
| `model_evaluation_results.csv` | All metrics, every model x segment (mean and sd over repeats) |
| `business_recommendations.pdf` | 15-page report with methodology, results and recommendations |
| `requirements.txt` | Dependencies |
| `src/` | `segmentation.py` helpers, nested-CV runner, report builder |
| `models/segmentation_bundle.joblib` | Segment assigner + tuned segment and global models |
| `cache/`, `figures/`, `data/`, `reports/results.json` | Cached heavy computations, charts, raw copy, all quoted numbers |

## Run
```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace customer_segmentation.ipynb   # ~1 min with cache/, ~20 min without
python src/build_docs.py                                                            # rebuild PDF and segment_profiles.md
```
```python
import sys, joblib, pandas as pd; sys.path.insert(0, "src")
b = joblib.load("models/segmentation_bundle.joblib")
new = pd.read_csv("data/raw_customer_data.csv").drop(columns="Churn").head(5)
seg = b["assigner"].predict_name(new)
from segmentation import model_matrix; X = model_matrix(new)
print(pd.DataFrame({"segment": seg, "churn_probability": b["global_model"].predict_proba(X)[:, 1]}))
```
Author: Gautam Kurpatwar (github.com/GK3210)
