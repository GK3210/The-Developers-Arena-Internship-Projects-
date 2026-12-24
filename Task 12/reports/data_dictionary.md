# Data Dictionary

Source: `data/raw/customer_churn.csv` (500 rows). Validation: `src/data.py: validate_frame`.

| Column | Type | Role | Description | Valid values | Used by model |
|---|---|---|---|---|---|
| CustomerID | text | identifier | Unique customer id (C00001 to C00500) | unique | no |
| Tenure | integer | predictor | Months the customer has been subscribed | 0 to 120 | yes |
| MonthlyCharges | integer | predictor | Current monthly bill (currency units) | 0 to 1000 | yes |
| TotalCharges | integer | excluded | Cumulative amount billed as recorded. Does not reconcile with Tenure x MonthlyCharges (see quality report) | >= 0 | no |
| Contract | category | predictor | Contract type | Month-to-month, One year, Two year | yes |
| PaymentMethod | category | predictor | How the customer pays | Bank Transfer, Credit Card, Electronic Check | yes |
| PaperlessBilling | category | predictor | Enrolled in paperless billing | Yes, No | yes |
| SeniorCitizen | binary | predictor | 1 if the customer is a senior citizen | 0, 1 | yes |
| Churn | binary | target | 1 if the customer left (the value to predict) | 0, 1 | target |

## Quality report

| Check | Result |
|---|---|
| Rows / columns | 500 / 9 |
| Missing cells | 0 |
| Duplicate rows / IDs | 0 / 0 |
| Validation issues | 0 |
| Churn rate | 10.6% (53 churners) |
| TotalCharges within 10% of Tenure x MonthlyCharges | 6.4% |
| Longest tenure among churners | 11 months |

## Other provided files

| File | Rows | Note |
|---|---|---|
| house_prices.csv | 300 | Price is an exact function of area, bedrooms, bathrooms, age and location (max gap 0); not used |
| sales_data.csv | 100 | Total_Sales = Quantity x Price; 100 one-time buyers, IDs not linkable to churn customers; not used |
