# House Price Prediction

Machine-learning project that predicts house prices from area, bedrooms, bathrooms, age, location and property type using scikit-learn, with linear regression also implemented from scratch.

## Results (test set, 60 houses)

```
HOUSE PRICE PREDICTION MODEL
Baseline (Linear Regression)   MAE: 2,188,736   R² Score: 0.94
Final (Polynomial degree 2)    MAE: 0           R² Score: 1.00
Best Features: Area, Location
```

| Model | MAE | R² | 5-fold CV R² |
|---|---|---|---|
| Linear Regression | 2,188,736 | 0.941 | 0.953 |
| Polynomial (degree 2) | ~0 | 1.000 | 1.000 |
| Decision Tree (tuned) | 2,280,000 | 0.936 | 0.942 |
| Random Forest | 1,479,948 | 0.971 | 0.969 |
| Gradient Boosting | 1,374,522 | 0.969 | 0.983 |

**Insight:** price follows `M(location) × (5000·Area + 1,000,000·Bedrooms + 500,000·Bathrooms − 50,000·Age)` with M = 1.0 / 1.5 / 2.0 for Rural / Suburb / City Center. Location multiplies the other features, so a plain linear model leaves systematic error while degree-2 polynomial features capture it exactly. A perfect fit means the dataset is **synthetic**; real data will score lower (Random Forest / Gradient Boosting, R² ≈ 0.97, are a more realistic benchmark).

## Files

| File | Purpose |
|---|---|
| `house_price_prediction.ipynb` | Full analysis, Days 1-7, executed with outputs |
| `house_data.csv` | Dataset (300 houses) |
| `model_evaluation_report.md` | Written model evaluation |
| `requirements.txt` | Dependencies |
| `predictions_vs_actual.png` | Predicted vs actual plot (baseline and final model) |
| `reports/model_evaluation_report.pdf` | 15-page detailed report |
| `figures/` | 12 charts; `src/` scripts that build the notebook and report |

## Run

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace house_price_prediction.ipynb
python src/build_report.py   # optional: rebuild the PDF and markdown report
```
Author: Gautam Kurpatwar (github.com/GK3210)
