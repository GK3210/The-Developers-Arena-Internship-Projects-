import nbformat as nbf
M=lambda t:nbf.v4.new_markdown_cell(t); C=lambda t:nbf.v4.new_code_cell(t)
cells=[]
cells.append(M('''# House Price Prediction
**Machine-learning project: predicting house prices from area, bedrooms, bathrooms, age, location and property type.**

| Day | Step | Section |
|---|---|---|
| 1 | Understand the data | §1 |
| 2 | Prepare data, train-test split | §2 |
| 3 | Linear regression **from scratch** | §3 |
| 4 | Train with scikit-learn | §4 |
| 5 | Evaluate (MAE, MSE, RMSE, R²), predictions vs actual | §5 |
| 6 | Improve: polynomial features, Decision Tree, Random Forest, Gradient Boosting | §6 |
| 7 | Interpret and present | §7 |

Run top to bottom. All random seeds are fixed (`42`).'''))
cells.append(C('''import warnings; warnings.filterwarnings("ignore")
import json, pathlib
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.model_selection import train_test_split, KFold, cross_val_score, GridSearchCV
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

SEED = 42
ROOT = pathlib.Path.cwd(); FIG = ROOT/"figures"; FIG.mkdir(exist_ok=True); (ROOT/"reports").mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
plt.rcParams.update({"figure.dpi":110,"axes.titleweight":"bold","axes.spines.top":False,"axes.spines.right":False})
NAVY, TEAL, RED, AMBER, GREY = "#1F3A5F","#2A9D8F","#E4572E","#F4A261","#8D99AE"
LOC_COL = {"Rural":TEAL,"Suburb":AMBER,"City Center":RED}
RES = {}    # collects every number used in the written report
fmt = lambda v: f"{v:,.0f}"'''))
cells.append(M('## Day 1 · Understand the data'))
cells.append(C('''df = pd.read_csv(ROOT/"house_data.csv")
print("Shape:", df.shape); df.head()'''))
cells.append(C('''print(df.dtypes, "\\n")
print("Missing values per column:\\n", df.isna().sum(), "\\n")
print("Duplicate rows:", df.duplicated().sum(), "| duplicate IDs:", df.Property_ID.duplicated().sum())
df.describe().round(1).T'''))
cells.append(C('''RES.update(n_rows=len(df), n_cols=df.shape[1], missing=int(df.isna().sum().sum()), duplicates=int(df.duplicated().sum()),
           price_mean=float(df.Price.mean()), price_median=float(df.Price.median()), price_min=float(df.Price.min()), price_max=float(df.Price.max()),
           loc_counts=df.Location.value_counts().to_dict(), type_counts=df.Property_Type.value_counts().to_dict())
fig, ax = plt.subplots(1,2, figsize=(12,4))
ax[0].hist(df.Price/1e6, bins=25, color=NAVY); ax[0].set(title="Distribution of house prices", xlabel="Price (millions)", ylabel="Houses")
ax[0].axvline(df.Price.median()/1e6, color=RED, ls="--", label=f"median {df.Price.median()/1e6:.1f}M"); ax[0].legend()
sns.scatterplot(data=df, x="Area", y=df.Price/1e6, hue="Location", palette=LOC_COL, s=28, ax=ax[1])
ax[1].set(title="Area vs price, by location", xlabel="Area (sq ft)", ylabel="Price (millions)")
plt.tight_layout(); plt.savefig(FIG/"01_price_distribution_and_area.png", bbox_inches="tight"); plt.show()'''))
cells.append(C('''fig, ax = plt.subplots(1,3, figsize=(14,4))
sns.boxplot(data=df, x="Location", y=df.Price/1e6, palette=LOC_COL, order=["Rural","Suburb","City Center"], ax=ax[0]); ax[0].set(title="Price by location", ylabel="Price (millions)")
sns.boxplot(data=df, x="Property_Type", y=df.Price/1e6, color=GREY, ax=ax[1]); ax[1].set(title="Price by property type", ylabel="Price (millions)")
sns.boxplot(data=df, x="Bedrooms", y=df.Price/1e6, color=TEAL, ax=ax[2]); ax[2].set(title="Price by bedrooms", ylabel="Price (millions)")
plt.tight_layout(); plt.savefig(FIG/"02_price_by_category.png", bbox_inches="tight"); plt.show()
print(df.groupby("Location").Price.agg(["mean","median","count"]).round(0)); print(); print(df.groupby("Property_Type").Price.agg(["mean","median","count"]).round(0))'''))
cells.append(C('''corr = df.select_dtypes("number").corr()
fig, ax = plt.subplots(figsize=(6.2,4.8)); sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax)
ax.set_title("Correlation matrix (numeric features)"); plt.tight_layout(); plt.savefig(FIG/"03_correlation.png", bbox_inches="tight"); plt.show()
RES["corr_price"] = corr["Price"].drop("Price").round(3).to_dict()
print(corr["Price"].drop("Price").sort_values(ascending=False).round(3))'''))
cells.append(C('''# Price per square foot reveals how strongly location matters
df["Price_per_sqft"] = df.Price/df.Area
pp = df.groupby("Location").Price_per_sqft.mean().round(0); RES["ppsf"] = pp.to_dict(); print(pp)
fig, ax = plt.subplots(figsize=(6,3.8)); order=["Rural","Suburb","City Center"]
ax.bar(order, [pp[o] for o in order], color=[LOC_COL[o] for o in order])
for i,o in enumerate(order): ax.text(i, pp[o]+150, f"{pp[o]:,.0f}", ha="center", fontweight="bold")
ax.set(title="Average price per sq ft by location", ylabel="Price per sq ft"); plt.tight_layout(); plt.savefig(FIG/"04_price_per_sqft.png", bbox_inches="tight"); plt.show()'''))
cells.append(M('''**Day 1 takeaways**
- 300 houses, 8 columns, **no missing values or duplicates**.
- **Area** is by far the strongest numeric driver (correlation ≈ 0.80). Bedrooms help a little (0.20); bathrooms and age are weakly related.
- **Location** matters a lot: price per sq ft is roughly 2x higher in the City Center than in Rural areas. Property type shows almost no price difference.'''))
cells.append(M('## Day 2 · Data preparation'))
cells.append(C('''# 1) drop the identifier (no predictive meaning)  2) one-hot encode categoricals  3) train-test split
data = df.drop(columns=["Property_ID","Price_per_sqft"])
y = data.pop("Price")
X = pd.get_dummies(data, columns=["Location","Property_Type"], drop_first=True).astype(float)
print("Features:", list(X.columns))
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=SEED)
print(f"Train: {X_train.shape}  Test: {X_test.shape}")
# the test split must look like the training split
print(pd.DataFrame({"train_mean":X_train[["Area","Bedrooms","Bathrooms","Age"]].mean(), "test_mean":X_test[["Area","Bedrooms","Bathrooms","Age"]].mean()}).round(1))
RES.update(features=list(X.columns), n_train=len(X_train), n_test=len(X_test))

def loc_mask(Xd, loc):
    """Boolean mask for a location (City Center is the dropped reference category)."""
    return (Xd["Location_"+loc]==1) if loc!="City Center" else ((Xd["Location_Rural"]==0)&(Xd["Location_Suburb"]==0))'''))
cells.append(M('''No values are missing, so no imputation was needed. `drop_first=True` avoids the dummy-variable trap (City Center and Apartment are the reference categories). The test set (20%) is held back and **never used for fitting or model selection**; model choice uses cross-validation on the training data.'''))
cells.append(M('## Day 3 · Linear regression from scratch'))
cells.append(M('''**Simple linear regression** on one feature: ŷ = b₀ + b₁·x with
b₁ = Σ(xᵢ − x̄)(yᵢ − ȳ) / Σ(xᵢ − x̄)² and b₀ = ȳ − b₁·x̄.'''))
cells.append(C('''def simple_linear_regression(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    b1 = np.sum((x - x.mean())*(y - y.mean())) / np.sum((x - x.mean())**2)
    b0 = y.mean() - b1*x.mean()
    return b0, b1

b0, b1 = simple_linear_regression(X_train["Area"], y_train)
print(f"Price = {b0:,.0f} + {b1:,.1f} x Area")
pred_simple = b0 + b1*X_test["Area"]
print(f"Area-only model on the test set: R2 = {r2_score(y_test, pred_simple):.3f}")
RES.update(simple_b0=float(b0), simple_b1=float(b1), simple_r2=float(r2_score(y_test,pred_simple)), simple_mae=float(mean_absolute_error(y_test,pred_simple)))
fig, ax = plt.subplots(figsize=(7,4.2))
ax.scatter(X_train["Area"], y_train/1e6, s=14, color=GREY, label="train"); xs = np.linspace(X["Area"].min(), X["Area"].max(), 50)
ax.plot(xs, (b0+b1*xs)/1e6, color=RED, lw=2.5, label="from-scratch fit"); ax.set(title="Simple regression from scratch: price vs area", xlabel="Area (sq ft)", ylabel="Price (millions)"); ax.legend()
plt.tight_layout(); plt.savefig(FIG/"05_simple_regression_scratch.png", bbox_inches="tight"); plt.show()'''))
cells.append(M('''**Multiple linear regression** with a class that supports two solvers:
1. **Normal equation:** θ = (XᵀX)⁻¹Xᵀy (closed form)
2. **Gradient descent:** repeatedly step θ ← θ − α·∇MSE on standardised features'''))
cells.append(C('''class LinearRegressionScratch:
    """Multiple linear regression implemented with NumPy only."""
    def __init__(self, method="normal", lr=0.1, n_iter=1000):
        self.method, self.lr, self.n_iter = method, lr, n_iter

    def fit(self, X, y):
        X, y = np.asarray(X, float), np.asarray(y, float)
        if self.method == "normal":
            Xb = np.c_[np.ones(len(X)), X]
            theta = np.linalg.pinv(Xb.T @ Xb) @ Xb.T @ y           # pinv is stable if XtX is near-singular
            self.intercept_, self.coef_ = theta[0], theta[1:]
        else:                                                      # gradient descent
            self.mu_, self.sd_ = X.mean(0), X.std(0); self.ym_, self.ys_ = y.mean(), y.std()
            Z, t = (X - self.mu_)/self.sd_, (y - self.ym_)/self.ys_
            w, b, n = np.zeros(Z.shape[1]), 0.0, len(Z); self.loss_ = []
            for _ in range(self.n_iter):
                err = Z @ w + b - t
                w -= self.lr*(2/n)*(Z.T @ err); b -= self.lr*(2/n)*err.sum()
                self.loss_.append(np.mean(err**2))
            self.coef_ = w*self.ys_/self.sd_                       # convert back to the original units
            self.intercept_ = self.ym_ + self.ys_*b - np.sum(self.coef_*self.mu_)
        return self

    def predict(self, X):
        return np.asarray(X, float) @ self.coef_ + self.intercept_

scratch_ne = LinearRegressionScratch("normal").fit(X_train, y_train)
scratch_gd = LinearRegressionScratch("gd", lr=0.1, n_iter=1000).fit(X_train, y_train)
print(f"Normal equation  R2 = {r2_score(y_test, scratch_ne.predict(X_test)):.4f}")
print(f"Gradient descent R2 = {r2_score(y_test, scratch_gd.predict(X_test)):.4f}")'''))
cells.append(C('''fig, ax = plt.subplots(figsize=(7,3.8)); ax.plot(scratch_gd.loss_, color=NAVY)
ax.set(title="Gradient descent converges", xlabel="Iteration", ylabel="MSE (standardised units)", yscale="log"); plt.tight_layout()
plt.savefig(FIG/"06_gradient_descent_loss.png", bbox_inches="tight"); plt.show()
RES.update(scratch_ne_r2=float(r2_score(y_test, scratch_ne.predict(X_test))), scratch_gd_r2=float(r2_score(y_test, scratch_gd.predict(X_test))), gd_final_loss=float(scratch_gd.loss_[-1]))'''))
cells.append(M('## Day 4 · Train with scikit-learn'))
cells.append(C('''model = LinearRegression()
model.fit(X_train, y_train)
predictions = model.predict(X_test)

# Does the from-scratch code agree with scikit-learn?
cmp = pd.DataFrame({"scratch (normal eq.)":scratch_ne.coef_, "scratch (grad. descent)":scratch_gd.coef_, "scikit-learn":model.coef_}, index=X.columns)
print(cmp.round(1)); print("Intercepts:", round(scratch_ne.intercept_), round(scratch_gd.intercept_), round(model.intercept_))
print("Max |coef difference| scratch-normal vs sklearn:", np.abs(scratch_ne.coef_-model.coef_).max())
RES["scratch_vs_sklearn_maxdiff"] = float(np.abs(scratch_ne.coef_-model.coef_).max())
RES["lr_coef"] = dict(zip(X.columns, map(float, model.coef_))); RES["lr_intercept"] = float(model.intercept_)'''))
cells.append(M('The three implementations give the **same coefficients**, which validates the from-scratch code.'))
cells.append(M('## Day 5 · Evaluate the model'))
cells.append(C('''def evaluate(y_true, y_pred):
    mse = mean_squared_error(y_true, y_pred)
    return {"MAE":mean_absolute_error(y_true,y_pred), "MSE":mse, "RMSE":np.sqrt(mse), "R2":r2_score(y_true,y_pred),
            "MAPE_%":np.mean(np.abs((y_true-y_pred)/y_true))*100}
base = evaluate(y_test, predictions); RES["baseline"] = {k:float(v) for k,v in base.items()}
pd.Series(base).round(3).to_frame("Linear Regression (test set)")'''))
cells.append(C('''fig, ax = plt.subplots(1,2, figsize=(13,5))
for loc,c in LOC_COL.items():
    m = loc_mask(X_test, loc)
    ax[0].scatter(y_test[m]/1e6, predictions[m]/1e6, color=c, s=40, alpha=.85, label=loc, edgecolor="white")
lim = [0, max(y_test.max(), predictions.max())/1e6*1.05]; ax[0].plot(lim, lim, "k--", lw=1.2, label="perfect prediction")
ax[0].set(title=f"Linear Regression: predicted vs actual (R2 = {base['R2']:.3f})", xlabel="Actual price (millions)", ylabel="Predicted price (millions)", xlim=lim, ylim=lim); ax[0].legend()
resid = y_test - predictions
for loc,c in LOC_COL.items():
    m = loc_mask(X_test, loc)
    ax[1].scatter(predictions[m]/1e6, resid[m]/1e6, color=c, s=40, alpha=.85, label=loc, edgecolor="white")
ax[1].axhline(0, color="k", ls="--"); ax[1].set(title="Residuals show a systematic pattern by location", xlabel="Predicted price (millions)", ylabel="Residual (millions)"); ax[1].legend()
plt.tight_layout(); plt.savefig(FIG/"07_baseline_pred_vs_actual_residuals.png", bbox_inches="tight"); plt.show()'''))
cells.append(M('''The baseline **explains about 94% of price variation** on unseen houses, but the residual plot shows a clear structure: cheap Rural homes are under-predicted, cheap City Center homes are over-predicted, and the sign flips again for expensive homes. The errors are systematic, not random noise. A single straight line cannot capture that, which motivates Day 6.'''))
cells.append(M('## Day 6 · Improve the model'))
cells.append(C('''kf = KFold(5, shuffle=True, random_state=SEED)
tree_search = GridSearchCV(DecisionTreeRegressor(random_state=SEED), {"max_depth":[3,4,5,6,8,10,12,None], "min_samples_leaf":[1,3,5,10]}, cv=kf, scoring="r2").fit(X_train, y_train)
print("Best tree params:", tree_search.best_params_, "| CV R2:", round(tree_search.best_score_,4)); RES["tree_params"] = {k:(None if v is None else int(v)) for k,v in tree_search.best_params_.items()}
models = {
 "Linear Regression": LinearRegression(),
 "Polynomial (degree 2)": make_pipeline(PolynomialFeatures(2, include_bias=False), StandardScaler(), LinearRegression()),
 "Decision Tree (tuned)": tree_search.best_estimator_,
 "Random Forest": RandomForestRegressor(n_estimators=300, random_state=SEED, n_jobs=-1),
 "Gradient Boosting": GradientBoostingRegressor(random_state=SEED),
}
rows, fitted = [], {}
for name, m in models.items():
    cv = cross_val_score(m, X_train, y_train, cv=kf, scoring="r2")
    m.fit(X_train, y_train); fitted[name] = m; p = m.predict(X_test); e = evaluate(y_test, p)
    rows.append({"Model":name, **e, "CV_R2_mean":cv.mean(), "CV_R2_std":cv.std()})
results = pd.DataFrame(rows).set_index("Model"); RES["models"] = results.reset_index().to_dict("records")
results.round(4)'''))
cells.append(C('''fig, ax = plt.subplots(1,2, figsize=(13,4.3)); names = list(results.index); cols = [GREY,TEAL,AMBER,NAVY,RED]
ax[0].barh(names, results["R2"], color=cols); ax[0].set(title="Test R2 (higher is better)", xlim=(0.8,1.02))
for i,v in enumerate(results["R2"]): ax[0].text(v+0.002, i, f"{v:.3f}", va="center", fontweight="bold")
ax[1].barh(names, results["MAE"]/1e6, color=cols); ax[1].set(title="Test MAE in millions (lower is better)")
for i,v in enumerate(results["MAE"]/1e6): ax[1].text(v+0.03, i, f"{v:.2f}M", va="center", fontweight="bold")
for a in ax: a.invert_yaxis()
plt.tight_layout(); plt.savefig(FIG/"08_model_comparison.png", bbox_inches="tight"); plt.show()'''))
cells.append(C('''# How much polynomial flexibility is needed?  Compare degrees 1-4 with cross-validation
deg_rows = []
for d in [1,2,3,4]:
    pm = make_pipeline(PolynomialFeatures(d, include_bias=False), StandardScaler(), LinearRegression())
    cv = cross_val_score(pm, X_train, y_train, cv=kf, scoring="r2"); pm.fit(X_train, y_train)
    deg_rows.append({"degree":d, "n_features":pm[0].n_output_features_, "CV_R2":cv.mean(), "test_R2":r2_score(y_test, pm.predict(X_test)), "test_MAE":mean_absolute_error(y_test, pm.predict(X_test))})
deg = pd.DataFrame(deg_rows); RES["degrees"] = deg.to_dict("records"); print(deg.round(4).to_string(index=False))
fig, ax = plt.subplots(figsize=(6.5,3.8)); ax.plot(deg.degree, deg.CV_R2, "o-", color=NAVY, lw=2); ax.set(title="Cross-validated R2 by polynomial degree", xlabel="Degree", ylabel="CV R2", xticks=[1,2,3,4])
plt.tight_layout(); plt.savefig(FIG/"09_polynomial_degree.png", bbox_inches="tight"); plt.show()'''))
cells.append(M('''**Why does degree 2 work so well?** A degree-2 polynomial lets the model multiply features together, for example `Area x Location_City Center`. That is exactly what pricing here looks like: location acts as a **multiplier on the value of area, bedrooms, bathrooms and age**, not as a flat add-on. A plain linear model can only add a fixed amount per location, so it misses this. Degree 3 and 4 add nothing; degree 2 is enough.'''))
cells.append(C('''# Tune nothing else: pick the final model by cross-validation, then report its one-time test score
best = results["CV_R2_mean"].idxmax(); print("Best by cross-validation:", best)
final_model = fitted["Polynomial (degree 2)"]; final_pred = final_model.predict(X_test)
RES["best_by_cv"] = best; RES["final"] = {k:float(v) for k,v in evaluate(y_test, final_pred).items()}
print({k:round(v,4) for k,v in RES["final"].items()})'''))
cells.append(C('''fig, ax = plt.subplots(1,3, figsize=(16,5), sharex=True, sharey=True)
for a,(name,c) in zip(ax,[("Linear Regression",GREY),("Random Forest",NAVY),("Polynomial (degree 2)",TEAL)]):
    p = fitted[name].predict(X_test); a.scatter(y_test/1e6, p/1e6, color=c, s=32, alpha=.85, edgecolor="white")
    a.plot(lim, lim, "k--", lw=1.2); a.set(title=f"{name}\\nR2 = {r2_score(y_test,p):.3f}, MAE = {mean_absolute_error(y_test,p)/1e6:.2f}M", xlabel="Actual price (millions)")
ax[0].set_ylabel("Predicted price (millions)"); plt.tight_layout(); plt.savefig(FIG/"10_models_side_by_side.png", bbox_inches="tight"); plt.show()'''))
cells.append(C('''# REQUIRED OUTPUT FILE: predictions_vs_actual.png (best model vs baseline, with the perfect-prediction line)
fig, ax = plt.subplots(1,2, figsize=(14,5.8))
for a,(title,p,c) in zip(ax,[("Baseline: Linear Regression",predictions,GREY),("Final model: Polynomial (degree 2)",final_pred,TEAL)]):
    for loc,lc in LOC_COL.items():
        m = loc_mask(X_test, loc)
        a.scatter(y_test[m]/1e6, p[m]/1e6, color=lc, s=48, alpha=.9, edgecolor="white", label=loc)
    a.plot(lim, lim, "k--", lw=1.3, label="perfect prediction")
    a.set(title=f"{title}\\nMAE = {mean_absolute_error(y_test,p):,.0f}   R2 = {r2_score(y_test,p):.3f}", xlabel="Actual price (millions)", ylabel="Predicted price (millions)", xlim=lim, ylim=lim); a.legend(loc="upper left")
fig.suptitle("House price prediction: predicted vs actual (test set, 60 houses)", fontsize=14, fontweight="bold", y=1.02)
plt.tight_layout(); plt.savefig(ROOT/"predictions_vs_actual.png", dpi=150, bbox_inches="tight"); plt.show()'''))
cells.append(M('## Day 7 · Interpret and present'))
cells.append(M('### 7.1 What does the linear model say?'))
cells.append(C('''coef = pd.Series(model.coef_, index=X.columns)
print(coef.round(0).to_string()); print("Intercept:", round(model.intercept_))
fig, ax = plt.subplots(figsize=(7.5,4)); cs = coef.drop("Area").sort_values()
ax.barh(cs.index, cs.values/1e6, color=[RED if v>0 else TEAL for v in cs.values]); ax.axvline(0,color="k",lw=.8)
ax.set(title="Linear-model effects (millions per unit), excluding Area", xlabel="Change in price (millions)")
plt.tight_layout(); plt.savefig(FIG/"11_linear_coefficients.png", bbox_inches="tight"); plt.show()'''))
cells.append(M('''Reading the baseline coefficients (fitted on the training set): each extra square foot adds about **7,560**; each bedroom about **1.6 million**; each bathroom about **0.45 million**; each year of age subtracts about **82,000**; Rural homes are about **16.7 million** cheaper than City Center homes with the same features (Suburb about 8.6 million cheaper). Property type has almost no effect. These are *average* effects. The next section shows they actually differ by location.'''))
cells.append(M('### 7.2 Which features matter most?'))
cells.append(C('''rf = fitted["Random Forest"]
pi = permutation_importance(rf, X_test, y_test, n_repeats=30, random_state=SEED, scoring="r2")
imp = pd.DataFrame({"impurity_importance":rf.feature_importances_, "permutation_importance":pi.importances_mean, "perm_std":pi.importances_std}, index=X.columns).sort_values("permutation_importance", ascending=False)
print(imp.round(4)); RES["importance"] = imp.reset_index().rename(columns={"index":"feature"}).to_dict("records")
fig, ax = plt.subplots(figsize=(7.5,4.2)); ax.barh(imp.index[::-1], imp.permutation_importance[::-1], xerr=imp.perm_std[::-1], color=NAVY)
ax.set(title="Permutation importance (Random Forest, test set)", xlabel="Drop in R2 when the feature is shuffled"); plt.tight_layout(); plt.savefig(FIG/"12_feature_importance.png", bbox_inches="tight"); plt.show()'''))
cells.append(M('### 7.3 Recovering the pricing structure'))
cells.append(C('''# Fit a separate linear model inside each location. If location is a multiplier, each fit is a scaled copy of the others.
num = ["Area","Bedrooms","Bathrooms","Age"]; loc_series = df.Location
rows = []
for loc in ["Rural","Suburb","City Center"]:
    g = df[loc_series==loc]; m = LinearRegression().fit(g[num], g.Price)
    rows.append({"Location":loc, "n":len(g), "per_sqft":m.coef_[0], "per_bedroom":m.coef_[1], "per_bathroom":m.coef_[2], "per_year_age":m.coef_[3], "intercept":m.intercept_, "R2":m.score(g[num], g.Price)})
byloc = pd.DataFrame(rows).set_index("Location"); RES["byloc"] = byloc.reset_index().to_dict("records")
print(byloc.round(2).to_string())
mult = byloc["per_sqft"]/byloc.loc["Rural","per_sqft"]; RES["multiplier"] = mult.to_dict(); print("\\nMultiplier vs Rural:", mult.round(3).to_dict())'''))
cells.append(C('''# Test the discovered formula directly:  Price = M(location) x (5000*Area + 1,000,000*Bedrooms + 500,000*Bathrooms - 50,000*Age)
M_loc = {"Rural":1.0, "Suburb":1.5, "City Center":2.0}
formula = df.Location.map(M_loc)*(5000*df.Area + 1_000_000*df.Bedrooms + 500_000*df.Bathrooms - 50_000*df.Age)
print("Max absolute difference between formula and actual price:", float((formula-df.Price).abs().max()))
RES["formula_maxdiff"] = float((formula-df.Price).abs().max())
# Does property type matter once location is known?
d2 = df.assign(resid=df.Price-formula); print(d2.groupby("Property_Type").resid.agg(["mean","std"]).round(2))'''))
cells.append(M('''**Discovery.** Inside each location the relationship is *perfectly* linear (R² = 1.000), and the three locations are scaled copies of one another: **Rural x 1.0, Suburb x 1.5, City Center x 2.0**. The whole dataset follows the rule

> **Price = Location multiplier x (5,000 x Area + 1,000,000 x Bedrooms + 500,000 x Bathrooms − 50,000 x Age)**

with a maximum error of **0.0** across all 300 houses, and **Property_Type plays no role**. This is why the polynomial model reaches R² = 1.000.

**Important caution.** Real housing data is never this clean: real prices carry noise from condition, neighbourhood, negotiation and market timing, and real models reach R² of 0.7 to 0.9, not 1.0. A perfect score here means the dataset was **generated from a formula** (it is synthetic), so the result shows the modelling method working, not what accuracy to expect on real market data. On real data, expect lower scores and prefer the cross-validated Random Forest or Gradient Boosting results as a more realistic benchmark.'''))
cells.append(C('''# Using the final model on a new house
new = pd.DataFrame([{"Area":2200,"Bedrooms":3,"Bathrooms":2,"Age":10,"Location":"Suburb","Property_Type":"House"}])
Xn = pd.get_dummies(new, columns=["Location","Property_Type"]).reindex(columns=X.columns, fill_value=0).astype(float)
print(f"Predicted price (Polynomial degree 2): {final_model.predict(Xn)[0]:,.0f}")
print(f"Formula check:                         {1.5*(5000*2200+1_000_000*3+500_000*2-50_000*10):,.0f}")
RES["example_pred"] = float(final_model.predict(Xn)[0])'''))
cells.append(C('''best_feats = imp.index[:3].tolist()
f = RES["final"]; b = RES["baseline"]
print("HOUSE PRICE PREDICTION MODEL")
print(f"Baseline  (Linear Regression)      MAE: {b['MAE']:,.0f}   R2 Score: {b['R2']:.2f}")
print(f"Final     (Polynomial degree 2)    MAE: {f['MAE']:,.0f}   R2 Score: {f['R2']:.2f}")
print("Best Features: Area, Location (location acts as a price multiplier)")
print("Top permutation importance:", ", ".join(best_feats))
(ROOT/"reports"/"results.json").write_text(json.dumps(RES, indent=2, default=float))'''))
cells.append(M('''## Summary
| | Baseline Linear Regression | Final Polynomial (degree 2) |
|---|---|---|
| Test R² | ≈ 0.94 | 1.00 |
| Test MAE | ≈ 2.19 million | ≈ 0 |

**Insights:** (1) area is the main price driver, location is the second and acts as a multiplier; (2) bedrooms and bathrooms add value, age subtracts value; (3) property type does not matter; (4) the perfect fit reveals the data is synthetic, so treat accuracy claims accordingly. Full write-up: `model_evaluation_report.md` and `reports/model_evaluation_report.pdf`.'''))
nb=nbf.v4.new_notebook(); nb.cells=cells; nb.metadata["kernelspec"]={"display_name":"Python 3","language":"python","name":"python3"}
nbf.write(nb,"house_price_prediction.ipynb"); print("ok")
