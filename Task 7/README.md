# Statistical Business Analysis

Internship project: descriptive statistics, distribution analysis, correlation, hypothesis testing,
confidence intervals and regression on sales and customer data.

## Required submission files
| File | Description |
|---|---|
| `statistical_analysis.ipynb` | Executed notebook - Days 1-7 with outputs and charts |
| `business_data.csv` | Sales data (100 orders) incl. the **simulated** `Marketing_Spend` column |
| `statistical_report.pdf` | 24-page report |
| `requirements.txt` | Python dependencies |
| `hypothesis_tests_results.txt` | Full results of 8 hypothesis tests (raw + Holm-adjusted p-values) |

## Supporting files
`customer_churn.csv` (input for tests T5-T7 and churn intervals), `sales_data.csv` + `prepare_data.py`
(how `business_data.csv` was built), `generate_report.py` + `results.json` + `figures/` (report build).

## Important data note
The original sales file has no marketing-spend column. `Marketing_Spend` was simulated with seed 42
(see `prepare_data.py`). Replace it with real spend data and re-run the notebook to get real conclusions;
everything else uses the original data.

## How to run
```
pip install -r requirements.txt
jupyter notebook statistical_analysis.ipynb     # Run All (creates figures/, results.json, hypothesis_tests_results.txt)
python generate_report.py                       # rebuilds statistical_report.pdf
```
Developed and tested with Python 3.12, pandas 3.0, NumPy 2.5, SciPy 1.18, Matplotlib 3.11, Seaborn 0.13.
