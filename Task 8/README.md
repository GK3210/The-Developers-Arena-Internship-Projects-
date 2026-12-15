# Customer Churn & Retention: Complete Business Analysis Project

**Capstone project** | End-to-end data analysis: business problem → data preparation → EDA → statistical testing & modelling → recommendations → implementation plan.

> **Headline finding:** Every customer who churned left in the **first 12 months** (63% first-year churn, 0% afterwards), and **all 35 first-year month-to-month customers churned**. Fixing early-life retention is the single biggest lever on revenue.

---

## 1. Business problem

A subscription business bills customers monthly and is losing about one in nine of them. Leadership wants to know **who leaves, when, why, and what to do about it**.

| Objective | Success metric |
|---|---|
| Quantify churn and revenue lost | Churn rate; MRR (monthly recurring revenue) lost |
| Identify real drivers | Statistically significant differences (α = 0.05) |
| Predict at-risk customers | Hold-out ROC-AUC ≥ 0.80 |
| Recommend actions with ROI | Cut first-year churn 25–30% within two quarters |

## 2. Data

| Item | Detail |
|---|---|
| Source file | `data/raw_data.csv` (originally `customer_churn.csv`) |
| Size | 500 customers × 9 columns (meets the 500-row minimum) |
| Target | `Churn` (1 = churned; 53 customers, 10.6%) |
| Features | Tenure, MonthlyCharges, TotalCharges, Contract, PaymentMethod, PaperlessBilling, SeniorCitizen |

**Data-quality finding:** `TotalCharges` does not reconcile with `Tenure × MonthlyCharges` (only 6.4% of rows within ±10%; correlation ≈ 0), so it was **excluded from modelling**. No missing values, duplicates or outliers were found.

> The values look very regular (e.g. zero churn after month 12), which suggests the file may be simulated. Treat results as a demonstration of method on this data and re-validate on live data.

## 3. Key results

| Finding | Evidence |
|---|---|
| Overall churn 10.6% = 12.1% of MRR lost | 53 of 500 customers; 6,878 of 56,818 monthly revenue |
| Churn is a first-year problem | 63% in months 0–12 (53/84); **0 of 416** afterwards |
| Month-to-month is the trigger | 35/35 first-year month-to-month churned vs 37% on contracts; χ² p < 0.001 |
| Higher bills raise risk | Churners pay 129.8 vs 111.7 per month; Mann–Whitney p = 0.018 |
| Not drivers | Payment method (p = 0.14), paperless billing (p = 0.83), senior status (p = 0.80) |
| Predictable | Logistic regression: hold-out AUC 0.99, recall 100%, precision 59% |
| Business case (illustrative) | 30% churn cut ≈ 24,917 annual revenue saved vs ≈ 11,803 cost (ROI ≈ 1.1×) |

## 4. Recommendations (summary)

1. 12-month onboarding programme (day-7 call; check-ins at months 1, 3, 6, 9)
2. Convert new month-to-month customers to 1-year contracts with an incentive
3. Month-2 bill-fit review for new customers on high plans
4. Deploy the churn-risk score weekly for retention agents
5. Do **not** target payment method / paperless / senior status
6. Fix the `TotalCharges` billing feed

Full implementation plan, KPIs and risk register are in `reports/technical_report.pdf` (Section 10).

## 5. Repository structure

```
capstone/
├── README.md
├── capstone_analysis.ipynb        # consolidated notebook (Parts 1-3 in one file)
├── requirements.txt
├── run_all.sh                     # re-run everything
├── data/
│   ├── raw_data.csv               # original data, untouched
│   ├── cleaned_data.csv           # after cleaning + engineered features
│   ├── scored_customers.csv       # risk score, risk tier, action segment per customer
│   └── results.json               # every number used in the reports/slides
├── notebooks/
│   ├── 1_data_cleaning.ipynb      # Phases 1-2: plan, audit, clean, engineer
│   ├── 2_eda.ipynb                # Phase 3: exploratory analysis
│   └── 3_analysis.ipynb           # Phases 4-5: tests, models, segments, ROI, recommendations
├── figures/                       # 12 charts (PNG) used in notebooks, reports and slides
├── reports/
│   ├── executive_summary.pdf      # 1 page
│   └── technical_report.pdf       # 15 pages
├── presentation/
│   └── business_presentation.pptx # 14 slides with speaker notes
├── portfolio/
│   └── index.html                 # portfolio page (open in a browser / host on GitHub Pages)
└── src/
    ├── build_notebooks.py         # source for the notebook cells
    ├── build_reports.py           # builds both PDFs from data/results.json
    └── build_presentation.js      # builds the PPTX from data/results.json
```

## 6. How to reproduce

```bash
pip install -r requirements.txt
bash run_all.sh                    # executes all notebooks and rebuilds the PDFs
# or open notebooks in Jupyter and run them in order: 1 → 2 → 3
```
To rebuild the slides: `npm install pptxgenjs` then `node src/build_presentation.js`.
Random seeds are fixed (`42`) for the train/test split, cross-validation, bootstrap and decision tree.

## 7. Methods used

| # | Technique | Purpose |
|---|---|---|
| 1 | Data-quality audit & logic checks | Decide which fields can be trusted |
| 2 | Exploratory analysis (12 visualisations) | Find patterns in tenure, contract, price |
| 3 | Hypothesis tests: χ², Mann–Whitney U, effect sizes, bootstrap & Wilson CIs | Separate real drivers from noise |
| 4 | Logistic regression + decision tree (5-fold CV, hold-out test) | Predict churn, extract rules |
| 5 | Segmentation & ROI scenario modelling | Prioritise action, size the payoff |

## 8. Limitations

- Single snapshot (no sign-up/churn dates), so no survival analysis.
- Only 53 churners; test set contains 13. Model AUC (~0.99) is inflated because tenure nearly separates the classes.
- Cost and ROI inputs are illustrative assumptions, not finance-approved numbers.
- Correlation is not causation: pilot the interventions with a control group.

## 9. Author

**Gautam Kurpatwar** | [GitHub](https://github.com/GK3210) | [LinkedIn](https://linkedin.com/in/gautam-kurpatwar-98268138a)
