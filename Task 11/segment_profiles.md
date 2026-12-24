# Segment Profiles

Customer Segmentation & Prediction | K-Means, k = 4 | 500 customers | segments are defined by monthly spend, seniority, paperless billing and payment method. Tenure and contract were **not** used for clustering and act as predictors inside each segment.

> **Reading note.** The data has no strong natural clusters: segments mainly mirror payment and billing columns, they do not differ significantly in spend, tenure or age mix, and their churn rates are not significantly different (chi-square p = 0.11). Treat them as practical groupings for tailoring outreach.

## Overview

| Segment | Customers | Share | Avg monthly charge | Avg tenure (months) | Senior | Paperless | Churners | Churn rate (95% interval) | Share of lost revenue |
|---|---|---|---|---|---|---|---|---|---|
| Electronic-Check Payers | 163 | 33% | 117 | 36 | 47% | 46% | 18 | 11.0% (7.1% to 16.8%) | 36% |
| Bank-Transfer Regulars | 159 | 32% | 115 | 37 | 50% | 54% | 11 | 6.9% (3.9% to 12.0%) | 22% |
| Paper-Billed Card Users | 96 | 19% | 109 | 36 | 55% | 0% | 10 | 10.4% (5.8% to 18.1%) | 19% |
| Digital Card Users | 82 | 16% | 109 | 37 | 50% | 100% | 14 | 17.1% (10.5% to 26.6%) | 24% |

![Segment profiles](figures/05_segment_profiles.png)

## Electronic-Check Payers

**163 customers (33%)**. Pay manually by electronic cheque and carry the highest average bill. The largest segment and the largest source of lost revenue.

| Measure | Value |
|---|---|
| Average monthly charge | 117 |
| Average tenure (months) | 36 |
| Senior customers | 47% |
| Paperless billing | 46% |
| Month-to-month contracts | 33% |
| One-year contracts | 38% |
| Two-year contracts | 29% |
| Churn rate | 11.0% |
| Share of monthly revenue | 34% |
| Share of revenue lost to churn | 36% |

**Churn model (tuned Random Forest, nested cross-validation):** accuracy 97.3%, precision 0.91, recall 0.85, F1 0.87, ROC-AUC 0.99 (18 churners). Global model on the same customers: F1 0.90, ROC-AUC 1.00.

**Decision-tree rules (depth 3):**

```
|--- Tenure <= 10.50
|   |--- MonthlyCharges <= 47.50
|   |   |--- class: 0
|   |--- MonthlyCharges >  47.50
|   |   |--- MonthlyCharges <= 85.00
|   |   |   |--- class: 1
|   |   |--- MonthlyCharges >  85.00
|   |   |   |--- class: 1
|--- Tenure >  10.50
|   |--- PaperlessBilling_Yes <= 0.50
|   |   |--- class: 0
|   |--- PaperlessBilling_Yes >  0.50
|   |   |--- class: 0
```

**Priority:** Largest segment and largest share of lost revenue.

**Tailored actions:** Migrate to automatic payment with a switching incentive; first-year onboarding calls; convert month-to-month to 1-year contracts.

**Why:** Manual monthly payment is a decision point every month, so automatic payment removes a natural exit moment.

**Retention economics (global model targeting, assumptions in the report):** contact 19 customers, reach 17 of 18 churners, net benefit 5,591 a year (ROI 2.2x).

## Bank-Transfer Regulars

**159 customers (32%)**. Pay by bank transfer; paperless billing is split about half and half. The steadiest base and the lowest churn.

| Measure | Value |
|---|---|
| Average monthly charge | 115 |
| Average tenure (months) | 37 |
| Senior customers | 50% |
| Paperless billing | 54% |
| Month-to-month contracts | 32% |
| One-year contracts | 41% |
| Two-year contracts | 27% |
| Churn rate | 6.9% |
| Share of monthly revenue | 32% |
| Share of revenue lost to churn | 22% |

**Churn model (tuned Random Forest, nested cross-validation):** accuracy 96.4%, precision 0.84, recall 0.61, F1 0.70, ROC-AUC 0.97 (11 churners). Global model on the same customers: F1 0.74, ROC-AUC 0.99.

**Decision-tree rules (depth 3):**

```
|--- Tenure <= 12.00
|   |--- MonthlyCharges <= 52.00
|   |   |--- class: 0
|   |--- MonthlyCharges >  52.00
|   |   |--- Contract_One year <= 0.50
|   |   |   |--- class: 1
|   |   |--- Contract_One year >  0.50
|   |   |   |--- class: 1
|--- Tenure >  12.00
|   |--- PaperlessBilling_Yes <= 0.50
|   |   |--- class: 0
|   |--- PaperlessBilling_Yes >  0.50
|   |   |--- class: 0
```

**Priority:** Lowest churn; protect without over-spending.

**Tailored actions:** Light-touch contact; reserve incentives for new month-to-month customers; use contract conversion at renewal.

**Why:** Already on a stable payment channel; spending here has the lowest expected return.

**Retention economics (global model targeting, assumptions in the report):** contact 12 customers, reach 8 of 11 churners, net benefit 2,487 a year (ROI 1.5x).

## Paper-Billed Card Users

**96 customers (19%)**. Pay by credit card but still receive paper bills. Second-smallest segment, mid-level churn.

| Measure | Value |
|---|---|
| Average monthly charge | 109 |
| Average tenure (months) | 36 |
| Senior customers | 55% |
| Paperless billing | 0% |
| Month-to-month contracts | 39% |
| One-year contracts | 35% |
| Two-year contracts | 26% |
| Churn rate | 10.4% |
| Share of monthly revenue | 18% |
| Share of revenue lost to churn | 19% |

**Churn model (tuned Random Forest, nested cross-validation):** accuracy 92.4%, precision 0.64, recall 0.63, F1 0.63, ROC-AUC 0.97 (10 churners). Global model on the same customers: F1 0.84, ROC-AUC 0.99.

**Decision-tree rules (depth 3):**

```
|--- Tenure <= 12.00
|   |--- Contract_Month-to-month <= 0.50
|   |   |--- MonthlyCharges <= 96.50
|   |   |   |--- class: 0
|   |   |--- MonthlyCharges >  96.50
|   |   |   |--- class: 1
|   |--- Contract_Month-to-month >  0.50
|   |   |--- class: 1
|--- Tenure >  12.00
|   |--- class: 0
```

**Priority:** Mid churn; reachable by phone and mail.

**Tailored actions:** Phone or mail outreach in the first year; offer a move to e-billing with a small incentive; contract conversion.

**Why:** Paper billing suggests a customer who may not respond to email or in-app messages.

**Retention economics (global model targeting, assumptions in the report):** contact 12 customers, reach 9 of 10 churners, net benefit 2,744 a year (ROI 1.7x).

## Digital Card Users

**82 customers (16%)**. Pay by credit card with paperless billing. The smallest segment and the highest churn rate, though with a wide interval.

| Measure | Value |
|---|---|
| Average monthly charge | 109 |
| Average tenure (months) | 37 |
| Senior customers | 50% |
| Paperless billing | 100% |
| Month-to-month contracts | 34% |
| One-year contracts | 30% |
| Two-year contracts | 35% |
| Churn rate | 17.1% |
| Share of monthly revenue | 16% |
| Share of revenue lost to churn | 24% |

**Churn model (tuned Random Forest, nested cross-validation):** accuracy 93.9%, precision 0.85, recall 0.79, F1 0.81, ROC-AUC 0.98 (14 churners). Global model on the same customers: F1 0.86, ROC-AUC 0.99.

**Decision-tree rules (depth 3):**

```
|--- Tenure <= 12.00
|   |--- Contract_One year <= 0.50
|   |   |--- Tenure <= 6.50
|   |   |   |--- class: 1
|   |   |--- Tenure >  6.50
|   |   |   |--- class: 1
|   |--- Contract_One year >  0.50
|   |   |--- class: 1
|--- Tenure >  12.00
|   |--- Contract_Two year <= 0.50
|   |   |--- class: 0
|   |--- Contract_Two year >  0.50
|   |   |--- class: 0
```

**Priority:** Highest churn rate; smallest segment.

**Tailored actions:** Highest priority per customer: email and in-app messages at months 1, 3, 6 and 9, a proactive bill review, and a contract offer.

**Why:** Digital-first customers can be reached cheaply and quickly, which suits a high-touch early-life programme.

**Retention economics (global model targeting, assumptions in the report):** contact 15 customers, reach 13 of 14 churners, net benefit 3,535 a year (ROI 2.0x).

## What is the same in every segment

Tenure is by far the strongest predictor in all four segment models (shuffling it removes 0.37 to 0.47 of ROC-AUC; every other feature less than 0.03). Churn is a first-year phenomenon in all segments, and month-to-month contracts and higher bills add risk inside the first year. The core retention playbook (onboarding, contract conversion, early bill review) is therefore shared; the segments determine the delivery channel and incentive.

## Method notes

- K-Means on standardised monthly charge, senior flag, paperless billing and payment method; k = 4 chosen by stability, minimum churners per segment (10) and granularity (see report Section 4). Ward hierarchical clustering gives the identical partition; DBSCAN was unsuitable.
- Names are assigned automatically from each cluster's dominant payment method and paperless share (`name_segments` in `src/segmentation.py`).
- Segment membership for new customers: `SegmentAssigner` in `models/segmentation_bundle.joblib`.
