# Customer Churn Risk Scorer: a comprehensive data science project

An end-to-end solution to one business question: **which customers should the retention team contact each week, and what is the outreach worth?** It covers problem framing, data validation, EDA, model development, calibration, an economics-based decision rule, a deployed web application and API, drift monitoring, automated tests, documentation, slides and career materials.

## Results at a glance
| | |
|---|---|
| Data | 500 customers, 53 churners (10.6%); all churn happens in the first 12 months |
| Model | Logistic regression (tied with forests, so the simplest model wins), well calibrated |
| Locked test set | ROC-AUC **0.994** (95% interval 0.98 to 1.00), PR-AUC **0.952**, recall 82%, precision 90% (only 11 test churners) |
| Decision rule | Contact when churn probability > **0.278** (= 1 / (30% save rate x 12 months)) |
| Business case | Contacting the 58 flagged customers earns about **13,489** a year (ROI 1.8x at an *assumed* 30% save rate); contacting everyone loses money; break-even save rate about 11% |
| Service | Flask API + web form + CSV batch scoring, ~22 ms per prediction, 19 passing tests, Dockerfile |

![Threshold economics](figures/08_threshold_economics.png)

## Honest limitations
Only 53 churners; the data looks synthetic (independent columns, no churn after month 12); tenure does almost all the work (without it ROC-AUC falls to about 0.74); recall on one-year contracts is only 0.2; the save rate and offer cost are assumptions to be measured in a pilot. The other two supplied files (house prices, sales) were profiled and not used: price is an exact formula, and the sales IDs cannot be linked to churn customers.

## Repository structure
```
README.md                    this file
capstone_project.ipynb       main analysis (phases 1-6), executed with outputs
src/                         source modules (config, data, features, modeling, economics, explain, predict, monitoring, train)
data/raw/                    the three provided datasets (churn is used); data dictionary in reports/
reports/                     project_report.pdf (15 pages), business_report.md, technical_documentation.md, data_dictionary.md, results.json
deployment/                  Flask app, frontend template, Dockerfile, model bundle + model card, demo script and recorded outputs
presentation/                business_presentation.pptx (14 slides)
tests/                       19 pytest tests
career/                      resume content, LinkedIn, interview prep, networking, learning path, GitHub checklist
figures/                     charts used in the notebook, report and slides
```

## Quick start
```bash
pip install -r requirements.txt
python -m src.train                  # trains, evaluates once on the locked test set, exports deployment/model/
python -m pytest -q                  # 19 tests
python deployment/app.py             # open http://127.0.0.1:5000
```
Production server: `gunicorn --bind 0.0.0.0:5000 "deployment.app:create_app()"`. Container: `docker build -f deployment/Dockerfile -t churn-scorer .` (the Dockerfile uses the same command that was tested; the image itself was not built in the authoring environment).

### API example
```bash
curl -s -X POST http://127.0.0.1:5000/api/predict -H "Content-Type: application/json" \
  -d '{"Tenure":4,"MonthlyCharges":120,"Contract":"Month-to-month","PaymentMethod":"Electronic Check","PaperlessBilling":"Yes","SeniorCitizen":0}'
```
Returns the churn probability, risk tier, contact decision, expected net benefit, the top 3 risk drivers and recommended actions. Other endpoints: `/api/predict_batch`, `/api/score_csv`, `/api/schema`, `/api/model`, `/health`. Recorded runs: `deployment/demo_output_flask.txt` and `deployment/demo_output_gunicorn.txt`.

## Phases and deliverables
| Phase | Where |
|---|---|
| 1 Setup | notebook section 1; report sections 1-2 |
| 2 Data collection | notebook section 2; `reports/data_dictionary.md` |
| 3 EDA | notebook section 3; report section 4 |
| 4 Model development | notebook section 4; `src/`; report sections 5-6, 9-10 |
| 5 Deployment | `deployment/`; notebook section 5; report sections 11-12 |
| 6 Documentation | `reports/`, `presentation/` |
| 7 Career preparation | `career/` |

Author: Gautam Kurpatwar (github.com/GK3210)
