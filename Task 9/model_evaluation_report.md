# Model Evaluation Report: House Price Prediction

**Author:** Gautam Kurpatwar | **Dataset:** `house_data.csv` (300 houses, 8 columns) | **Notebook:** `house_price_prediction.ipynb` | **Full 15-page version:** `reports/model_evaluation_report.pdf`

## 1. Summary

- A baseline **Linear Regression** explains **94.1%** of price variation on unseen houses (R² = 0.941, MAE = 2,188,736).
- **Polynomial regression (degree 2)** reaches **R² = 1.000** with essentially zero error, because price follows an exact formula in which location multiplies the other features.
- **Best features: Area, Location.** Bedrooms and age matter modestly; property type does not matter.
- The perfect fit shows the dataset is **synthetic**; real data would give lower scores.

```
HOUSE PRICE PREDICTION MODEL
Baseline (Linear Regression)   MAE: 2,188,736   R² Score: 0.94
Final (Polynomial degree 2)    MAE: 0   R² Score: 1.00
Best Features: Area, Location
```

## 2. Data

300 houses; columns: Property_ID, Area, Bedrooms, Bathrooms, Age, Location (Rural/Suburb/City Center), Property_Type (Apartment/House/Villa), Price. **No missing values or duplicates.** Prices range from 3,695,000 to 58,700,000 (median 22,365,000). Area correlates 0.80 with price. Price per sq ft: City Center 12,526, Suburb 9,681, Rural 6,442.

![Price and area](figures/01_price_distribution_and_area.png)

## 3. Method

1. Dropped `Property_ID`; one-hot encoded Location and Property_Type (reference: City Center, Apartment).
2. **80/20 train-test split** (seed 42): 240 train, 60 test. Model selection by 5-fold cross-validation on the training set only.
3. **Linear regression from scratch** (NumPy): closed-form simple regression, normal equation and gradient descent. Coefficients match scikit-learn (max difference 2.2e-05).
4. scikit-learn `LinearRegression`, then polynomial features, Decision Tree (grid-searched), Random Forest (300 trees) and Gradient Boosting.

## 4. Results (test set, 60 houses)

| Model | MAE | RMSE | R² | MAPE % | CV R² (5-fold) |
|---|---|---|---|---|---|
| Linear Regression | 2,188,736 | 2,907,633 | 0.9406 | 13.2 | 0.9529 ± 0.0077 |
| Polynomial (degree 2) | 0 | 0 | 1.0000 | 0.0 | 1.0000 ± 0.0000 |
| Decision Tree (tuned) | 2,280,000 | 3,027,336 | 0.9356 | 11.9 | 0.9416 ± 0.0061 |
| Random Forest | 1,479,948 | 2,035,107 | 0.9709 | 6.4 | 0.9688 ± 0.0043 |
| Gradient Boosting | 1,374,522 | 2,093,712 | 0.9692 | 6.0 | 0.9832 ± 0.0063 |

Baseline metrics in full: MAE 2,188,736, MSE 8.454e+12, RMSE 2,907,633, R² 0.9406, MAPE 13.2%. An area-only regression built from scratch scores R² 0.599.

![Predictions vs actual](predictions_vs_actual.png)

## 5. Interpretation

**Linear baseline (average effects):** Area 7,559; Bedrooms 1,585,709; Bathrooms 454,594; Age -82,444; Location_Rural -16,728,131; Location_Suburb -8,633,012. Property type effects are close to zero.

**Permutation importance (Random Forest):** Area 1.425, Location_Rural 0.784, Location_Suburb 0.144, Bedrooms 0.048, Age 0.007.

**Pricing structure.** Fitting a separate linear model per location gives exact fits (R² = 1.000) that are scaled copies: Rural x1.0, Suburb x1.5, City Center x2.0. The data follow

> Price = M(location) x (5,000 x Area + 1,000,000 x Bedrooms + 500,000 x Bathrooms − 50,000 x Age)

with a maximum error of 0.0 over all 300 houses. A linear model cannot represent this multiplier (hence residual patterns by location), while degree-2 polynomial features can. Degree 3 adds nothing; degree 4 overfits (test MAE 78,752).

## 6. Limitations

- Synthetic, noise-free data: R² = 1.000 will not transfer to real markets; use the Random Forest / Gradient Boosting results (R² about 0.97) as a more realistic benchmark.
- Only 300 houses (60 test); no condition, amenity, address or date information.
- Models are valid only inside the observed ranges.
- The example output in the brief (MAE 45,200; R² 0.78) belongs to a different dataset and is not comparable.

## 7. Files

`house_price_prediction.ipynb`, `house_data.csv`, `model_evaluation_report.md`, `requirements.txt`, `predictions_vs_actual.png`, plus `figures/` and `reports/model_evaluation_report.pdf`.
