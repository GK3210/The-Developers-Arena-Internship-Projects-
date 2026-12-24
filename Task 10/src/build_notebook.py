import nbformat as nbf
M = lambda t: nbf.v4.new_markdown_cell(t); C = lambda t: nbf.v4.new_code_cell(t)
cells = []
add = cells.append

add(M('''# Customer Churn Prediction: Preprocessing, Feature Engineering and Pipeline
**Goal:** turn raw customer records into model-ready features with a documented, reproducible pipeline, then predict which customers are likely to leave.

| Day | Topic | Section |
|---|---|---|
| 1 | Explore and understand | §1 |
| 2 | Categorical encoding (label, ordinal, one-hot, frequency, target) | §2 |
| 3 | Feature scaling (Min-Max, Standard, Robust) | §3 |
| 4 | Outlier detection (IQR, Z-score) and handling | §4 |
| 5 | Feature engineering (12 new features) | §5 |
| 6 | Feature selection (6 methods + consensus) | §6 |
| 7 | End-to-end pipeline, evaluation, saving | §7 |

Reusable transformers live in `src/preprocessing.py`. **Rule followed throughout:** anything that *learns* from data (encoders, scalers, outlier fences, thresholds, selectors) is fitted on training data only. The 20% test set is touched once, in §7.'''))
add(C('''import warnings; warnings.filterwarnings("ignore")
import sys, json, pathlib, joblib
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from matplotlib.patches import FancyBboxPatch
from scipy import stats
ROOT = pathlib.Path.cwd(); sys.path.insert(0, str(ROOT/"src"))
from preprocessing import *            # FeatureEngineer, OutlierCapper, FrequencyEncoder, build_pipeline, column groups

from sklearn.base import clone
from sklearn.model_selection import train_test_split, RepeatedStratifiedKFold, StratifiedKFold, cross_val_score, cross_validate
from sklearn.preprocessing import LabelEncoder, OrdinalEncoder, OneHotEncoder, TargetEncoder, StandardScaler, MinMaxScaler, RobustScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.feature_selection import SelectKBest, SelectFromModel, RFE, f_classif, mutual_info_classif
from sklearn.metrics import (roc_auc_score, average_precision_score, f1_score, precision_score, recall_score, accuracy_score,
                             confusion_matrix, roc_curve, precision_recall_curve, fbeta_score)
from sklearn.model_selection import cross_val_predict

SEED = 42
FIG = ROOT/"figures"; FIG.mkdir(exist_ok=True); (ROOT/"reports").mkdir(exist_ok=True); (ROOT/"models").mkdir(exist_ok=True); (ROOT/"data").mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
plt.rcParams.update({"figure.dpi":110, "axes.titleweight":"bold", "axes.spines.top":False, "axes.spines.right":False})
NAVY, TEAL, RED, AMBER, GREY = "#1F3A5F", "#2A9D8F", "#E4572E", "#F4A261", "#8D99AE"
RES = {}
def py(o):
    if isinstance(o, dict): return {str(k): py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [py(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    if isinstance(o, np.ndarray): return py(o.tolist())
    return o
CV = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEED)'''))

# ---------------- Day 1
add(M('## Day 1 · Explore and understand the data'))
add(C('''df = pd.read_csv(ROOT/"churn_data.csv")
print("Shape:", df.shape); display(df.head())
print(df.dtypes.to_string()); print("\\nMissing:", int(df.isna().sum().sum()), "| duplicate rows:", int(df.duplicated().sum()), "| duplicate IDs:", int(df.CustomerID.duplicated().sum()))
df.describe().round(1).T'''))
add(C('''churn_rate = df.Churn.mean()
RES.update(n_rows=len(df), n_cols=df.shape[1], n_churned=int(df.Churn.sum()), churn_rate=float(churn_rate), missing=int(df.isna().sum().sum()), duplicates=int(df.duplicated().sum()),
           contract_counts=df.Contract.value_counts().to_dict(), payment_counts=df.PaymentMethod.value_counts().to_dict(),
           paperless_counts=df.PaperlessBilling.value_counts().to_dict(), senior_counts=df.SeniorCitizen.value_counts().to_dict())
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
cnt = df.Churn.map({0:"Stayed", 1:"Churned"}).value_counts().reindex(["Stayed","Churned"]); ax[0].bar(cnt.index, cnt.values, color=[TEAL, RED])
for i, v in enumerate(cnt.values): ax[0].text(i, v+6, f"{v} ({v/len(df):.1%})", ha="center", fontweight="bold")
ax[0].set(title="Class balance: churn is the minority", ylabel="Customers")
for a, col in zip(ax[1:], ["Tenure", "MonthlyCharges"]):
    sns.histplot(data=df, x=col, hue=df.Churn.map({0:"Stayed", 1:"Churned"}), bins=25, multiple="stack", palette={"Stayed":TEAL, "Churned":RED}, ax=a); a.set(title=f"{col} by churn")
plt.tight_layout(); plt.savefig(FIG/"01_churn_distribution.png", bbox_inches="tight"); plt.show()'''))
add(C('''fig, ax = plt.subplots(1, 4, figsize=(16, 3.8)); cat_rates = {}
for a, col in zip(ax, ["Contract", "PaymentMethod", "PaperlessBilling", "SeniorCitizen"]):
    g = df.groupby(col).Churn.agg(["mean", "sum", "count"]); cat_rates[col] = g.reset_index().to_dict("records")
    a.bar(g.index.astype(str), g["mean"]*100, color=[RED if m == g["mean"].max() else GREY for m in g["mean"]])
    for i, (m, s_, c_) in enumerate(zip(g["mean"], g["sum"], g["count"])): a.text(i, m*100+.5, f"{m:.1%}", ha="center", fontsize=9, fontweight="bold")
    a.set(title=f"Churn by {col}", ylabel="Churn rate (%)", ylim=(0, 27)); a.tick_params(axis="x", rotation=12)
plt.tight_layout(); plt.savefig(FIG/"02_churn_by_category.png", bbox_inches="tight"); plt.show(); RES["cat_rates"] = py(cat_rates)
print("Longest-tenure churner:", df[df.Churn==1].Tenure.max(), "months | share of customers with Tenure<=12:", round((df.Tenure<=12).mean(), 3))
exp = df.Tenure*df.MonthlyCharges; ok = ((df.TotalCharges-exp).abs() <= 0.1*exp).mean()
print(f"TotalCharges within +-10% of Tenure x MonthlyCharges for only {ok:.1%} of rows -> treat TotalCharges with caution")
RES.update(totalcharges_consistent=float(ok), max_churn_tenure=int(df[df.Churn==1].Tenure.max()))'''))
add(C('''# One split, made once. X_test is locked away until section 7.
X = df.drop(columns="Churn"); y = df.Churn
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, stratify=y, random_state=SEED)
print(f"Train {X_train.shape} ({y_train.sum()} churners)  |  Test {X_test.shape} ({y_test.sum()} churners)")
RES.update(n_train=len(X_train), n_test=len(X_test), train_churners=int(y_train.sum()), test_churners=int(y_test.sum()))
def cv_auc(pipe, Xd=None, yd=None, cv=CV):
    s = cross_val_score(pipe, X_train if Xd is None else Xd, y_train if yd is None else yd, cv=cv, scoring="roc_auc"); return s.mean(), s.std()'''))
add(M('''**Day 1 takeaways.** 500 customers, 9 columns, no missing values or duplicates. Churn is a **10.6% minority class**, so accuracy is misleading (predicting "nobody churns" scores 89%); we will report ROC-AUC, average precision, recall and F1. Every churner has tenure of 11 months or less. `TotalCharges` does not reconcile with tenure × monthly bill, which matters for the features built from it later.'''))

# ---------------- Day 2
add(M('## Day 2 · Handle categorical data'))
add(M('''Five encodings are applied and compared. The variables are:
- **Nominal** (no order): `PaymentMethod`: one-hot is the safe default.
- **Ordinal** (natural order): `Contract` (month-to-month < one year < two year), `TenureGroup`: ordinal encoding with an explicit order.
- **Binary**: `PaperlessBilling`: label encoding to 0/1.'''))
add(C('''# 1) LABEL ENCODING: integers in alphabetical order. Fine for a binary column or a target, risky for nominal data.
le = LabelEncoder().fit(df.PaymentMethod)
label_tbl = pd.DataFrame({"PaymentMethod": le.classes_, "label_code": le.transform(le.classes_)}); display(label_tbl)
print("Problem: code 2 (Electronic Check) looks 'twice' code 1 (Credit Card), an order that does not exist.")
# 2) ORDINAL ENCODING with an explicit, meaningful order
ordinal_tbl = pd.DataFrame({"Contract": CONTRACT_ORDER, "ordinal_code": range(3)}); display(ordinal_tbl)
# 3) ONE-HOT ENCODING: one 0/1 column per category (drop one to avoid the dummy-variable trap)
display(pd.get_dummies(df.PaymentMethod, prefix="Pay", drop_first=True, dtype=int).head())
# 4) FREQUENCY ENCODING: category -> share of customers
fe_ = FrequencyEncoder().fit(X_train[["PaymentMethod"]]); display(pd.DataFrame({"PaymentMethod": X_train.PaymentMethod.unique(), "frequency": fe_.transform(pd.DataFrame({"PaymentMethod": X_train.PaymentMethod.unique()})).ravel().round(3)}))
# 5) TARGET ENCODING: category -> smoothed churn rate (sklearn cross-fits internally to avoid target leakage)
te = TargetEncoder(smooth="auto", cv=5, random_state=SEED).fit(X_train[["PaymentMethod"]], y_train)
display(pd.DataFrame({"PaymentMethod": te.categories_[0], "target_encoding": te.encodings_[0].round(4)}))
RES["encoding_tables"] = {"label": label_tbl.to_dict("records"), "ordinal": ordinal_tbl.to_dict("records")}'''))
add(C('''# Which encoding works best for Contract? Use only Contract + MonthlyCharges so the encoding choice matters (no Tenure).
arbitrary = [["Two year", "Month-to-month", "One year"]]       # label codes in an arbitrary order (what a careless label encoder could give)
encoders = {"Ordinal (explicit order)": OrdinalEncoder(categories=[CONTRACT_ORDER]), "Label (arbitrary codes)": OrdinalEncoder(categories=arbitrary),
            "One-hot": OneHotEncoder(sparse_output=False), "Frequency": FrequencyEncoder(), "Target (cross-fitted)": TargetEncoder(smooth="auto", cv=5, random_state=SEED)}
rows = []
for name, enc in encoders.items():
    for mname, model in {"Logistic regression": LogisticRegression(max_iter=2000, class_weight="balanced"), "Decision tree (depth 3)": DecisionTreeClassifier(max_depth=3, random_state=SEED)}.items():
        ct = ColumnTransformer([("c", clone(enc), ["Contract"]), ("n", StandardScaler(), ["MonthlyCharges"])])
        m, sd = cv_auc(Pipeline([("ct", ct), ("m", clone(model))]), X_train[["Contract", "MonthlyCharges"]]); rows.append({"Encoding": name, "Model": mname, "CV_AUC": m, "SD": sd})
enc_res = pd.DataFrame(rows); RES["encoding_cv"] = py(enc_res.to_dict("records"))
piv = enc_res.pivot(index="Encoding", columns="Model", values="CV_AUC").loc[list(encoders)]; display(piv.round(4))
fig, ax = plt.subplots(figsize=(8.5, 4)); piv.plot.bar(ax=ax, color=[NAVY, TEAL], rot=15); ax.set(title="Encoding choice matters most for linear models (Contract + MonthlyCharges only)", ylabel="CV ROC-AUC", ylim=(0.5, 0.85))
plt.tight_layout(); plt.savefig(FIG/"03_encoding_comparison.png", bbox_inches="tight"); plt.show()'''))
add(M('''**Reading the result.** For the **logistic regression**, the encoding changes the AUC a lot: **one-hot is best (about 0.75)**, ordinal and target encoding are lower (about 0.70 to 0.71), and arbitrary label codes or frequency encoding are worst (about 0.60). Ordinal encoding assumes the gap between month-to-month and one-year equals the gap between one-year and two-year, but churn is not like that (month-to-month 21%, one-year 4%, two-year 7%), so a flexible one-hot encoding fits better. The **decision tree** barely cares how categories are numbered (all within about 0.02), because it only asks "is the code above X?".

**Choices for the pipeline:** one-hot for `Contract` and `PaymentMethod`, ordinal (explicit order) for `TenureGroup`, whose levels really are ordered, and label encoding (0/1) for the binary `PaperlessBilling`. Frequency and target encoding are documented alternatives that matter for high-cardinality columns; with only 3 categories here, one-hot is simpler and safer.'''))

# ---------------- Day 3
add(M('## Day 3 · Feature scaling'))
add(M('''- **Min-Max normalisation:** x′ = (x − min) / (max − min), range [0, 1]; keeps shape, but one extreme value squeezes everything else.
- **Standardisation:** z = (x − mean) / std, mean 0 and std 1; the usual choice for linear and distance-based models.
- **Robust scaling:** (x − median) / IQR; barely affected by outliers.'''))
add(C('''fe_tr = FeatureEngineer().fit(X_train).transform(X_train)
demo_cols = ["MonthlyCharges", "TotalCharges", "ChargePerTenureMonth"]
scalers = {"Min-Max": MinMaxScaler(), "Standard": StandardScaler(), "Robust": RobustScaler()}
rows = []
for c in demo_cols:
    rows.append({"feature": c, "scaler": "none (raw)", "min": fe_tr[c].min(), "max": fe_tr[c].max(), "mean": fe_tr[c].mean(), "std": fe_tr[c].std()})
    for sn, sc in scalers.items():
        v = sc.fit_transform(fe_tr[[c]]).ravel(); rows.append({"feature": c, "scaler": sn, "min": v.min(), "max": v.max(), "mean": v.mean(), "std": v.std()})
scale_tbl = pd.DataFrame(rows); RES["scaling_stats"] = py(scale_tbl.round(4).to_dict("records")); display(scale_tbl.round(3))'''))
add(C('''fig, ax = plt.subplots(2, 4, figsize=(16, 6.4))
for r, c in enumerate(["MonthlyCharges", "ChargePerTenureMonth"]):
    ax[r, 0].hist(fe_tr[c], bins=30, color=GREY); ax[r, 0].set_title(f"{c}: raw")
    for k, (sn, sc) in enumerate(scalers.items(), 1):
        ax[r, k].hist(sc.fit_transform(fe_tr[[c]]).ravel(), bins=30, color=[NAVY, TEAL, AMBER][k-1]); ax[r, k].set_title(f"{sn}")
plt.suptitle("Scaling changes the range, not the shape. The skewed ratio feature stays skewed (bottom row).", y=1.01, fontweight="bold")
plt.tight_layout(); plt.savefig(FIG/"04_scaler_distributions.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Effect on models: scaler x algorithm, full pipeline, cross-validated on the training set
cv2 = RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=SEED)
algos = {"Logistic regression": LogisticRegression(max_iter=3000, class_weight="balanced"), "KNN (k=15)": KNeighborsClassifier(15),
         "SVM (RBF)": SVC(class_weight="balanced", random_state=SEED), "Random forest": RandomForestClassifier(200, class_weight="balanced", random_state=SEED, n_jobs=-1)}
grid = {}
for sname in ["none", "minmax", "standard", "robust"]:
    for aname, a in algos.items(): grid[(aname, sname)] = cv_auc(build_pipeline(clone(a), scaler=sname), cv=cv2)[0]
sg = pd.Series(grid).unstack().loc[list(algos), ["none", "minmax", "standard", "robust"]]; RES["scaler_model_cv"] = py(sg.round(4).to_dict("index")); display(sg.round(4))
fig, ax = plt.subplots(figsize=(7.5, 3.8)); sns.heatmap(sg, annot=True, fmt=".3f", cmap="YlGnBu", cbar=False, ax=ax); ax.set(title="CV ROC-AUC: scaler x algorithm", xlabel="Scaler", ylabel="")
plt.tight_layout(); plt.savefig(FIG/"05_scaler_by_model.png", bbox_inches="tight"); plt.show()'''))
add(M('''**Reading the result.** Scaling matters a great deal for **KNN (0.89 unscaled to about 0.98-0.99 scaled)** and **SVM (0.91 to about 0.98-0.99)**, a little for logistic regression (0.988 to about 0.991-0.992), and not at all for the random forest (trees ignore monotone rescaling). Among the three scalers the differences are small: **Min-Max is marginally ahead** for KNN, SVM and logistic regression, Standard and Robust are close behind, and all are within about one standard deviation of cross-validation noise for logistic regression. **Decision:** `StandardScaler` is the pipeline default (the usual convention for regularised linear models, and the final model, a random forest, is unaffected by this choice), and the pipeline accepts `scaler="minmax"` or `"robust"` as a single argument. Min-Max would be the better pick if KNN or SVM were chosen. The scaler is fitted on training data only and lives inside the pipeline.'''))

# ---------------- Day 4
add(M('## Day 4 · Outlier detection and handling'))
add(C('''def iqr_mask(s, k=1.5):
    q1, q3 = s.quantile([.25, .75]); i = q3 - q1; return (s < q1-k*i) | (s > q3+k*i)
def z_mask(s, t=3):
    return ((s - s.mean())/s.std()).abs() > t
all_fe = FeatureEngineer().fit(X_train).transform(X_train)
numeric_cols = ["Tenure", "MonthlyCharges", "TotalCharges"] + ["EstimatedLifetimeValue", "PaymentEfficiency", "BillingGap", "ChargePerTenureMonth", "AvgMonthlySpend", "LogTotalCharges"]
rows = []
for c in numeric_cols:
    mi, mz = iqr_mask(all_fe[c]), z_mask(all_fe[c])
    rows.append({"feature": c, "origin": "raw" if c in RAW_NUMERIC else "engineered", "skew": all_fe[c].skew(), "IQR_outliers": int(mi.sum()), "Z>3_outliers": int(mz.sum()),
                 "churn_rate_in_IQR_outliers": y_train[mi].mean() if mi.sum() else np.nan})
out_tbl = pd.DataFrame(rows); RES["outlier_table"] = py(out_tbl.round(4).to_dict("records")); display(out_tbl.round(3))'''))
add(C('''fig, ax = plt.subplots(2, 5, figsize=(17, 6.2)); ax = ax.ravel()
for a, c in zip(ax, numeric_cols):
    sns.boxplot(y=all_fe[c], color=GREY if c in RAW_NUMERIC else AMBER, ax=a, fliersize=3); a.set_title(c + (" (raw)" if c in RAW_NUMERIC else " (engineered)"), fontsize=10); a.set_ylabel("")
for a in ax[len(numeric_cols):]: a.axis("off")
plt.suptitle("Outlier screen: the raw columns are clean; the engineered ratio features are heavy-tailed", y=1.01, fontweight="bold")
plt.tight_layout(); plt.savefig(FIG/"06_outlier_boxplots.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Sanity check: do the detectors work? Inject 5 extreme bills into a COPY and see whether IQR / Z-score catch them
test = X_train.copy(); rng = np.random.default_rng(SEED); idx = rng.choice(test.index, 5, replace=False); test.loc[idx, "MonthlyCharges"] = [900, 1200, 1500, 2000, 2500]
iqr_hit, z_hit = iqr_mask(test.MonthlyCharges)[idx].sum(), z_mask(test.MonthlyCharges)[idx].sum()
print(f"Injected 5 extreme values -> IQR caught {iqr_hit}/5, Z-score caught {z_hit}/5 (flags in whole column: IQR {int(iqr_mask(test.MonthlyCharges).sum())}, Z {int(z_mask(test.MonthlyCharges).sum())})")
RES["injected"] = {"iqr": int(iqr_hit), "z": int(z_hit)}'''))
add(C('''# Are the engineered-feature "outliers" errors, or the customers we care about?
c = "ChargePerTenureMonth"; m = iqr_mask(all_fe[c])
RES["outlier_story"] = {"n_outliers": int(m.sum()), "pct_rows": float(m.mean()), "churn_in": float(y_train[m].mean()), "churn_out": float(y_train[~m].mean()),
                        "share_of_all_churners": float(y_train[m].sum()/y_train.sum()), "median_tenure_in": float(X_train.Tenure[m].median()), "median_tenure_out": float(X_train.Tenure[~m].median())}
print(RES["outlier_story"])
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
ax[0].scatter(X_train.Tenure, all_fe[c], c=np.where(y_train == 1, RED, TEAL), s=18, alpha=.7); ax[0].axhline(all_fe[c].quantile(.75)+1.5*(all_fe[c].quantile(.75)-all_fe[c].quantile(.25)), color="k", ls="--")
ax[0].set(title="ChargePerTenureMonth is large only for brand-new customers", xlabel="Tenure (months)", ylabel="Monthly charge / tenure", yscale="log")
ax[1].bar(["Not outlier", "IQR outlier"], [y_train[~m].mean()*100, y_train[m].mean()*100], color=[TEAL, RED]); ax[1].set(title="Churn rate: outliers vs the rest", ylabel="Churn rate (%)")
for i, v in enumerate([y_train[~m].mean(), y_train[m].mean()]): ax[1].text(i, v*100+1, f"{v:.0%}", ha="center", fontweight="bold")
plt.tight_layout(); plt.savefig(FIG/"07_outliers_are_signal.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Compare handling strategies inside cross-validation (fences are learned on each training fold only)
def cv_with_row_removal(model, cv=cv2):
    """Drop training rows that fall outside the IQR fences of ANY skewed feature (fences learned on the training fold)."""
    scores, frac_rows, frac_churn = [], [], []
    for tr, va in cv.split(X_train, y_train):
        Xa, ya, Xb, yb = X_train.iloc[tr], y_train.iloc[tr], X_train.iloc[va], y_train.iloc[va]
        E = FeatureEngineer().fit(Xa).transform(Xa); keep = pd.Series(True, index=E.index)
        for col in NUM_SKEWED: keep &= ~iqr_mask(E[col])
        keep = keep.to_numpy(); frac_rows.append(1 - keep.mean()); frac_churn.append(1 - ya[keep].sum()/ya.sum())
        if ya[keep].nunique() < 2:                         # no churners left: a classifier cannot even be trained
            scores.append(0.5); continue
        p = build_pipeline(clone(model), cap_method="iqr"); p.set_params(preprocess__num_capped__cap__factor=1e9)
        p.fit(Xa[keep], ya[keep]); scores.append(roc_auc_score(yb, p.predict_proba(Xb)[:, 1]))
    return np.mean(scores), np.mean(frac_rows), np.mean(frac_churn)

lr = LogisticRegression(max_iter=3000, class_weight="balanced"); strategies = {}
p0 = build_pipeline(clone(lr)); p0.set_params(preprocess__num_capped__cap__factor=1e9); strategies["Do nothing"] = cv_auc(p0, cv=cv2)[0]
strategies["Cap at IQR fences (1.5)"] = cv_auc(build_pipeline(clone(lr), cap_method="iqr"), cv=cv2)[0]
strategies["Cap at mean +/- 3 SD (Z-score)"] = cv_auc(build_pipeline(clone(lr), cap_method="zscore"), cv=cv2)[0]
rm_auc, rm_frac, rm_churn = cv_with_row_removal(lr); strategies[f"Remove outlier rows (drops {rm_frac:.0%} of rows, {rm_churn:.0%} of churners)"] = rm_auc
RES["row_removal"] = {"auc": float(rm_auc), "rows_removed": float(rm_frac), "churners_removed": float(rm_churn)}
out_cmp = pd.Series(strategies, name="CV_AUC"); RES["outlier_strategies"] = py(out_cmp.round(4).to_dict()); display(out_cmp.round(4).to_frame())
# Skewness reduction by log transform (documented alternative for positive ratios)
sk = pd.DataFrame({"raw_skew": all_fe[["PaymentEfficiency", "ChargePerTenureMonth", "AvgMonthlySpend"]].skew(), "log1p_skew": np.log1p(all_fe[["PaymentEfficiency", "ChargePerTenureMonth", "AvgMonthlySpend"]]).skew()}); RES["log_skew"] = py(sk.round(3).to_dict("index")); display(sk.round(2))'''))
add(M('''**Reading the result.** The three raw numeric columns contain **no outliers** by either rule. The engineered ratio features do, because dividing by a small tenure explodes the value for brand-new customers. Those "outliers" are not data errors: they are mostly the new customers who churn, so **deleting them removes the signal**: dropping every row that is an outlier on any engineered feature discards most of the churners and makes the model useless (see the table above). Capping (winsorising) at the IQR fences keeps every row, tames the extremes and gives a small gain over doing nothing (about +0.002 AUC, within noise); it is the method used in the pipeline, with the fences learned from training data only. A log transform is the documented alternative for positive ratios.'''))

# ---------------- Day 5
add(M('## Day 5 · Feature engineering'))
add(C('''FE_CATALOG = [
 {"name": "EstimatedLifetimeValue", "family": "Combination", "formula": "Tenure x MonthlyCharges", "why": "Customer Lifetime Value proxy: revenue the customer should have generated so far."},
 {"name": "PaymentEfficiency", "family": "Ratio", "formula": "TotalCharges / (Tenure x MonthlyCharges)", "why": "Billed amount relative to what the plan implies; flags billing irregularities (note: TotalCharges is unreliable in this dataset)."},
 {"name": "AvgMonthlySpend", "family": "Ratio", "formula": "TotalCharges / Tenure", "why": "Average amount actually paid per month of tenure."},
 {"name": "BillingGap", "family": "Difference", "formula": "TotalCharges - Tenure x MonthlyCharges", "why": "Absolute under- or over-billing in currency units."},
 {"name": "ChargePerTenureMonth", "family": "Ratio", "formula": "MonthlyCharges / Tenure", "why": "Bill intensity relative to relationship length: high for new customers on expensive plans."},
 {"name": "LogTotalCharges", "family": "Transformation", "formula": "log(1 + TotalCharges)", "why": "Reduces skew of the cumulative amount."},
 {"name": "IsNewCustomer", "family": "Flag", "formula": "Tenure <= 12", "why": "First-year customers are the high-risk group."},
 {"name": "TenureGroup", "family": "Binning", "formula": "0-12 / 13-24 / 25-48 / 49+ months", "why": "Lifecycle stage; captures non-linear tenure effects."},
 {"name": "IsHighCharge", "family": "Flag", "formula": "MonthlyCharges > 75th percentile of training data", "why": "High-bill customers; threshold learned on training data only."},
 {"name": "IsAutoPay", "family": "Flag", "formula": "PaymentMethod in {Credit Card, Bank Transfer}", "why": "Automatic payment vs manual electronic cheque."},
 {"name": "SeniorMonthToMonth", "family": "Interaction", "formula": "SeniorCitizen x (Contract == Month-to-month)", "why": "Senior customers without a commitment."},
 {"name": "NewMonthToMonth", "family": "Interaction", "formula": "IsNewCustomer x (Contract == Month-to-month)", "why": "New customer with no commitment: the strongest risk pocket seen in exploration."}]
RES["fe_catalog"] = FE_CATALOG; print(len(FE_CATALOG), "engineered features")
fe_all = FeatureEngineer().fit(X_train).transform(X_train)
pd.DataFrame(FE_CATALOG)[["name", "family", "formula"]]'''))
add(C('''eng_num = ["EstimatedLifetimeValue", "PaymentEfficiency", "AvgMonthlySpend", "BillingGap", "ChargePerTenureMonth", "LogTotalCharges"]
fig, ax = plt.subplots(2, 3, figsize=(15, 7)); ax = ax.ravel()
for a, c in zip(ax, eng_num):
    sns.boxplot(x=y_train.map({0: "Stayed", 1: "Churned"}), y=fe_all[c], palette={"Stayed": TEAL, "Churned": RED}, ax=a, fliersize=2)
    if c in ["PaymentEfficiency", "AvgMonthlySpend", "ChargePerTenureMonth"]: a.set_yscale("log")
    a.set_title(c); a.set_xlabel(""); a.set_ylabel("")
plt.tight_layout(); plt.savefig(FIG/"08_engineered_by_churn.png", bbox_inches="tight"); plt.show()
flag_cols = ["IsNewCustomer", "IsHighCharge", "IsAutoPay", "SeniorMonthToMonth", "NewMonthToMonth"]
flag_rates = pd.DataFrame({c: {"rate when 0": y_train[fe_all[c] == 0].mean(), "rate when 1": y_train[fe_all[c] == 1].mean(), "customers with 1": int((fe_all[c] == 1).sum())} for c in flag_cols}).T
RES["flag_rates"] = py(flag_rates.round(4).to_dict("index")); display(flag_rates.round(3))'''))
add(C('''# How much does each engineered feature add on top of the raw columns?  (exploratory: scaling fitted on the training set)
pipe_fit = build_pipeline(LogisticRegression()).fit(X_train, y_train); Xt = pipe_fit[:-1].transform(X_train)
raw_cols = ["Tenure", "MonthlyCharges", "TotalCharges", "PaperlessBilling", "SeniorCitizen"] + [c for c in Xt.columns if c.startswith(("PaymentMethod_", "Contract_"))]
lr_b = LogisticRegression(max_iter=3000, class_weight="balanced"); base_auc = cv_auc(lr_b, Xt[raw_cols], y_train)[0]; gains = {}
for f in ENGINEERED:
    cols = [f] if f != "TenureGroup" else ["TenureGroup"]; gains[f] = cv_auc(lr_b, Xt[raw_cols + cols], y_train)[0] - base_auc
gains = pd.Series(gains).sort_values(ascending=False); RES["fe_gain"] = {"base_auc": float(base_auc), "gains": py(gains.round(5).to_dict())}
print(f"Raw-feature logistic regression CV AUC: {base_auc:.4f}"); display(gains.round(4).to_frame("AUC gain when added"))
all_auc = cv_auc(lr_b, Xt[raw_cols + ENGINEERED], y_train)[0]; RES["fe_gain"]["all_auc"] = float(all_auc); print(f"Raw + all 12 engineered: {all_auc:.4f}")'''))
add(M('''**Reading the result.** Tenure alone already separates churners almost perfectly in this dataset, so individual features add little to AUC. The engineered features that help are the ones that encode **new customer, month-to-month commitment and bill size**; the billing-based features (`PaymentEfficiency`, `BillingGap`, `AvgMonthlySpend`) add noise because `TotalCharges` is unreliable. Engineering is not guaranteed to help, which is why Day 6 selects among them.'''))

# ---------------- Day 6
add(M('## Day 6 · Feature selection'))
add(C('''Xt_tr = Xt.copy(); feat = list(Xt_tr.columns); print(len(feat), "candidate features after encoding")
# Correlation analysis
corr = Xt_tr.corr(); target_corr = Xt_tr.corrwith(y_train).sort_values(key=abs, ascending=False)
hi = [(a, b, round(corr.loc[a, b], 3)) for i, a in enumerate(feat) for b in feat[i+1:] if abs(corr.loc[a, b]) >= 0.85]
RES["high_corr_pairs"] = hi; print("Pairs with |r| >= 0.85:"); [print("  ", p) for p in hi]
fig, ax = plt.subplots(1, 2, figsize=(17, 6.8), gridspec_kw={"width_ratios": [1.5, 1]})
sns.heatmap(corr, cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax[0], cbar_kws={"shrink": .7}, xticklabels=True, yticklabels=True); ax[0].set_title("Feature correlation matrix"); ax[0].tick_params(labelsize=8)
tc = target_corr[::-1]; ax[1].barh(tc.index, tc.values, color=[RED if v > 0 else TEAL for v in tc.values]); ax[1].set(title="Correlation with churn", xlabel="Pearson r"); ax[1].tick_params(axis="y", labelsize=8)
plt.tight_layout(); plt.savefig(FIG/"09_correlation_analysis.png", bbox_inches="tight"); plt.show()
RES["target_corr"] = py(target_corr.round(4).to_dict())'''))
add(C('''# Six selection methods, all fitted on the TRAINING data
sc_f, _ = f_classif(Xt_tr, y_train); mi = mutual_info_classif(Xt_tr, y_train, random_state=SEED)
rf = RandomForestClassifier(300, class_weight="balanced", random_state=SEED, n_jobs=-1).fit(Xt_tr, y_train)
l1 = LogisticRegression(penalty="l1", solver="liblinear", C=0.3, class_weight="balanced", max_iter=2000).fit(Xt_tr, y_train)
rfe = RFE(LogisticRegression(max_iter=3000, class_weight="balanced"), n_features_to_select=8).fit(Xt_tr, y_train)
scores = pd.DataFrame({"abs_corr": target_corr.abs().reindex(feat), "ANOVA_F": sc_f, "mutual_info": mi, "RF_importance": rf.feature_importances_, "L1_abs_coef": np.abs(l1.coef_[0])}, index=feat)
ranks = scores.rank(ascending=False, method="min"); ranks["RFE_rank"] = rfe.ranking_
ranks["mean_rank"] = ranks.mean(axis=1); ranks = ranks.sort_values("mean_rank"); RES["selection_ranks"] = py(ranks.round(2).to_dict("index")); display(ranks.round(1))
fig, ax = plt.subplots(figsize=(9, 7)); sns.heatmap(ranks.drop(columns="mean_rank"), annot=True, fmt=".0f", cmap="YlGnBu_r", cbar_kws={"label": "rank (1 = best)"}, ax=ax)
ax.set(title="Feature rank by selection method"); plt.tight_layout(); plt.savefig(FIG/"10_selection_ranks.png", bbox_inches="tight"); plt.show()'''))
add(C('''# How many features do we need?  SelectKBest INSIDE the pipeline, so selection is re-done in every CV fold (no leakage)
ks = list(range(2, len(feat)+1)); kcurve = []
for k in ks: kcurve.append(cv_auc(build_pipeline(LogisticRegression(max_iter=3000, class_weight="balanced"), selector=SelectKBest(f_classif, k=k)), cv=cv2)[0])
full_auc = cv_auc(build_pipeline(LogisticRegression(max_iter=3000, class_weight="balanced")), cv=cv2)[0]
l1_sel = SelectFromModel(LogisticRegression(penalty="l1", solver="liblinear", C=0.3, class_weight="balanced"))
l1_auc = cv_auc(build_pipeline(LogisticRegression(max_iter=3000, class_weight="balanced"), selector=l1_sel), cv=cv2)[0]
RES["k_curve"] = {"k": ks, "auc": py(kcurve), "all_features_auc": float(full_auc), "l1_selector_auc": float(l1_auc)}
fig, ax = plt.subplots(figsize=(8, 4)); ax.plot(ks, kcurve, "o-", color=NAVY); ax.axhline(full_auc, color=RED, ls="--", label=f"all {len(feat)} features ({full_auc:.3f})"); ax.axhline(l1_auc, color=TEAL, ls=":", label=f"L1 selector ({l1_auc:.3f})")
ax.set(title="CV ROC-AUC vs number of selected features", xlabel="Number of features (SelectKBest, F-test)", ylabel="CV ROC-AUC"); ax.legend(); plt.tight_layout(); plt.savefig(FIG/"11_k_curve.png", bbox_inches="tight"); plt.show()
sel_fit = build_pipeline(LogisticRegression(max_iter=3000, class_weight="balanced"), selector=clone(l1_sel)).fit(X_train, y_train)
kept = list(pd.Index(Xt_tr.columns)[sel_fit.named_steps["select"].get_support()]); dropped = [c for c in Xt_tr.columns if c not in kept]
RES["selected_features"] = kept; RES["dropped_features"] = dropped; print("Kept by L1 selector:", kept); print("Dropped:", dropped)'''))
add(M('''**Reading the result.** The methods broadly agree: **tenure-related and commitment-related features rank at the top** (`IsNewCustomer`, `NewMonthToMonth`, `TenureGroup`, `ChargePerTenureMonth`, `Tenure`), while `TotalCharges`, the payment-method columns, `IsAutoPay` and `PaperlessBilling` rank at the bottom. Three redundancy findings come out of the correlation analysis: `IsAutoPay` is the exact mirror of `PaymentMethod_Electronic Check` (r = −1.0), `TenureGroup` and `Tenure` overlap (r = 0.95), and `LogTotalCharges` duplicates `TotalCharges` (r = 0.94). Cross-validated AUC is **flat from just two selected features upward**, so a compact model loses nothing. The L1 selector keeps only a handful of features (listed above) and scores the same as using all of them.'''))

# ---------------- Day 7
add(M('## Day 7 · Build and test the complete pipeline'))
add(C('''def pipeline_diagram():
    fig, ax = plt.subplots(figsize=(15, 4.6)); ax.axis("off"); ax.set_xlim(0, 15); ax.set_ylim(0, 4.6)
    def box(x, y, w, h, title, body, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", fc=color, ec="none", alpha=.95))
        ax.text(x+w/2, y+h-0.28, title, ha="center", va="top", fontsize=10, fontweight="bold", color="white"); ax.text(x+w/2, y+h-0.75, body, ha="center", va="top", fontsize=8.2, color="white", linespacing=1.35)
    box(0.1, 1.2, 2.0, 2.2, "1. Raw data", "9 columns\\nCustomerID, Tenure,\\nCharges, Contract,\\nPayment, Paperless,\\nSenior, Churn", GREY)
    box(2.5, 1.2, 2.3, 2.2, "2. FeatureEngineer", "drops CustomerID\\nadds 12 features\\n(ratios, flags, bins,\\ninteractions)\\nlearns high-bill cutoff", NAVY)
    box(5.2, 0.15, 4.6, 4.2, "3. ColumnTransformer", "", TEAL)
    for i, (t, b) in enumerate([("Numeric (4)", "StandardScaler"), ("Skewed numeric (5)", "OutlierCapper (IQR)  ->  StandardScaler"), ("Ordinal (1)  |  Binary (1)", "TenureGroup -> Ordinal;  PaperlessBilling -> 0/1"), ("Nominal (2)", "PaymentMethod, Contract -> One-hot"), ("Flags (6)", "passed through unchanged")]):
        ax.add_patch(FancyBboxPatch((5.35, 3.15-i*0.72), 4.3, 0.6, boxstyle="round,pad=0.02,rounding_size=0.08", fc="white", ec="none", alpha=.92)); ax.text(5.5, 3.58-i*0.72, t, fontsize=8.5, fontweight="bold", color=NAVY, va="top"); ax.text(5.5, 3.37-i*0.72, b, fontsize=7.8, color="#333", va="top")
    box(10.2, 1.2, 1.9, 2.2, "4. Selector", "SelectFromModel\\n(L1 logistic)\\nkeeps the useful\\nfeatures", AMBER)
    box(12.4, 1.2, 2.5, 2.2, "5. Model", "Logistic regression /\\nRandom forest /\\nGradient boosting\\n\\n-> churn probability", RED)
    for x0, x1 in [(2.1, 2.5), (4.8, 5.2), (9.8, 10.2), (12.1, 12.4)]: ax.annotate("", xy=(x1, 2.3), xytext=(x0, 2.3), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.8))
    plt.tight_layout(); plt.savefig(FIG/"12_pipeline_diagram.png", bbox_inches="tight"); plt.show()
pipeline_diagram()'''))
add(C('''candidates = {
 "Logistic regression (L2)": build_pipeline(LogisticRegression(max_iter=3000, class_weight="balanced")),
 "Logistic regression + L1 selector": build_pipeline(LogisticRegression(max_iter=3000, class_weight="balanced"), selector=clone(l1_sel)),
 "Random forest": build_pipeline(RandomForestClassifier(300, class_weight="balanced_subsample", random_state=SEED, n_jobs=-1)),
 "Gradient boosting": build_pipeline(GradientBoostingClassifier(random_state=SEED)),
 "Baseline: raw features only (logistic)": build_pipeline(LogisticRegression(max_iter=3000, class_weight="balanced"), engineered=False)}
scoring = {"auc": "roc_auc", "ap": "average_precision", "f1": "f1", "recall": "recall", "precision": "precision"}
rows = []
for name, p in candidates.items():
    r = cross_validate(p, X_train, y_train, cv=CV, scoring=scoring, n_jobs=1); rows.append({"Model": name, **{k: r[f"test_{k}"].mean() for k in scoring}, "auc_sd": r["test_auc"].std()})
cv_tbl = pd.DataFrame(rows).set_index("Model"); RES["cv_models"] = py(cv_tbl.round(4).reset_index().to_dict("records")); display(cv_tbl.round(4))
fig, ax = plt.subplots(1, 2, figsize=(13, 4)); order = cv_tbl.index[::-1]
ax[0].barh(order, cv_tbl.loc[order, "auc"], color=[GREY if "Baseline" in n_ else NAVY for n_ in order]); ax[0].set(title="CV ROC-AUC (5-fold x 3 repeats)", xlim=(0.9, 1.0))
ax[1].barh(order, cv_tbl.loc[order, "ap"], color=[GREY if "Baseline" in n_ else TEAL for n_ in order]); ax[1].set(title="CV average precision", xlim=(0.5, 1.0)); ax[1].set_yticklabels([])
for a, col in zip(ax, ["auc", "ap"]):
    for i, n_ in enumerate(order): a.text(cv_tbl.loc[n_, col]+0.002, i, f"{cv_tbl.loc[n_, col]:.3f}", va="center", fontweight="bold", fontsize=9)
plt.tight_layout(); plt.savefig(FIG/"13_model_comparison.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Paired comparison: does feature engineering beat the raw baseline?  (same folds, per-fold AUC differences)
eng = cross_val_score(candidates["Logistic regression (L2)"], X_train, y_train, cv=CV, scoring="roc_auc")
raw = cross_val_score(candidates["Baseline: raw features only (logistic)"], X_train, y_train, cv=CV, scoring="roc_auc")
diff = eng - raw; t, pval = stats.ttest_rel(eng, raw); RES["paired"] = {"mean_diff": float(diff.mean()), "sd": float(diff.std()), "folds_better": int((diff > 0).sum()), "n_folds": len(diff), "p_value": float(pval)}
print(f"Engineered minus raw AUC: {diff.mean():+.4f} (sd {diff.std():.4f}); engineered better in {(diff > 0).sum()}/{len(diff)} folds; paired t-test p = {pval:.3g}")
print("(Folds overlap, so treat this p-value as indicative, not exact.)")'''))
add(C('''# Choose by cross-validation, then touch the test set once
best_name = cv_tbl.drop(index=[i for i in cv_tbl.index if "Baseline" in i])["auc"].idxmax(); RES["best_model"] = best_name; print("Selected by CV ROC-AUC:", best_name)
final = clone(candidates[best_name]).fit(X_train, y_train); proba = final.predict_proba(X_test)[:, 1]; pred = (proba >= 0.5).astype(int)
def metrics(yt, pr, pp): return {"ROC_AUC": roc_auc_score(yt, pp), "Avg_precision": average_precision_score(yt, pp), "F1": f1_score(yt, pr), "Precision": precision_score(yt, pr, zero_division=0), "Recall": recall_score(yt, pr), "Accuracy": accuracy_score(yt, pr)}
test_m = metrics(y_test, pred, proba); base_fit = clone(candidates["Baseline: raw features only (logistic)"]).fit(X_train, y_train)
base_m = metrics(y_test, (base_fit.predict_proba(X_test)[:, 1] >= .5).astype(int), base_fit.predict_proba(X_test)[:, 1])
RES["test"] = py(test_m); RES["test_baseline"] = py(base_m); RES["confusion"] = confusion_matrix(y_test, pred).tolist()
display(pd.DataFrame({"Final pipeline": test_m, "Raw baseline": base_m}).round(4)); print("Confusion matrix [[TN, FP], [FN, TP]]:", confusion_matrix(y_test, pred).tolist())
fig, ax = plt.subplots(1, 3, figsize=(16, 4.4)); fpr, tpr, _ = roc_curve(y_test, proba); ax[0].plot(fpr, tpr, color=NAVY, lw=2.5, label=f"AUC {test_m['ROC_AUC']:.3f}"); ax[0].plot([0, 1], [0, 1], "k--"); ax[0].set(title="ROC curve (test set)", xlabel="False-positive rate", ylabel="True-positive rate"); ax[0].legend()
pr_, rc_, _ = precision_recall_curve(y_test, proba); ax[1].plot(rc_, pr_, color=TEAL, lw=2.5, label=f"AP {test_m['Avg_precision']:.3f}"); ax[1].axhline(y_test.mean(), color="k", ls="--", label="no-skill"); ax[1].set(title="Precision-recall curve (test set)", xlabel="Recall", ylabel="Precision"); ax[1].legend()
sns.heatmap(confusion_matrix(y_test, pred), annot=True, fmt="d", cmap="Blues", cbar=False, xticklabels=["Stayed", "Churned"], yticklabels=["Stayed", "Churned"], ax=ax[2]); ax[2].set(title="Confusion matrix (threshold 0.5)", xlabel="Predicted", ylabel="Actual")
plt.tight_layout(); plt.savefig(FIG/"14_test_evaluation.png", bbox_inches="tight"); plt.show()
thr = pd.DataFrame([{"threshold": t, "flagged": int((proba >= t).sum()), "precision": precision_score(y_test, proba >= t, zero_division=0), "recall": recall_score(y_test, proba >= t)} for t in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]]); RES["thresholds"] = py(thr.round(3).to_dict("records")); display(thr.round(3))'''))
add(C('''# Threshold chosen on TRAINING data only (out-of-fold probabilities, F2 score favours recall), then applied once to the test set
oof = cross_val_predict(clone(candidates[best_name]), X_train, y_train, cv=StratifiedKFold(5, shuffle=True, random_state=SEED), method="predict_proba")[:, 1]
ths = np.round(np.arange(0.05, 0.91, 0.01), 2); f2s = [fbeta_score(y_train, oof >= t, beta=2) for t in ths]; thr_star = float(ths[int(np.argmax(f2s))])
pred_t = (proba >= thr_star).astype(int); tuned = metrics(y_test, pred_t, proba)
RES["threshold_tuned"] = {"threshold": thr_star, "oof_f2": float(max(f2s)), "test": py(tuned), "confusion": confusion_matrix(y_test, pred_t).tolist()}
print(f"Threshold from training-set out-of-fold predictions (max F2): {thr_star:.2f}"); display(pd.DataFrame({"threshold 0.50": test_m, f"tuned {thr_star:.2f}": tuned}).round(4))
print("Confusion matrix at tuned threshold [[TN, FP], [FN, TP]]:", confusion_matrix(y_test, pred_t).tolist())'''))
add(C('''# Ablation: how much of the performance depends on tenure information?
tenure_free = ["MonthlyCharges", "PaperlessBilling", "SeniorCitizen", "IsHighCharge", "IsAutoPay", "SeniorMonthToMonth"] + [c for c in Xt.columns if c.startswith(("PaymentMethod_", "Contract_"))]
from sklearn.preprocessing import FunctionTransformer
abl = Pipeline([("engineer", FeatureEngineer()), ("preprocess", build_preprocessor()), ("keep", FunctionTransformer(lambda d: d[tenure_free])), ("model", LogisticRegression(max_iter=3000, class_weight="balanced"))])
abl_auc = cv_auc(abl)[0]; RES["ablation"] = {"no_tenure_auc": float(abl_auc), "with_tenure_auc": float(cv_tbl.loc["Logistic regression (L2)", "auc"])}
print(f"CV AUC without any tenure-derived feature: {abl_auc:.3f}  |  with all features: {cv_tbl.loc['Logistic regression (L2)', 'auc']:.3f}")'''))
add(C('''# Save the fitted pipeline (trained on ALL labelled data) and prove it works end-to-end on RAW rows
deploy = clone(candidates[best_name]).fit(X, y); joblib.dump(deploy, ROOT/"models"/"churn_pipeline.joblib")
loaded = joblib.load(ROOT/"models"/"churn_pipeline.joblib")
raw_rows = pd.read_csv(ROOT/"churn_data.csv").drop(columns="Churn").head(5)          # exactly the format a user would supply
print("Reloaded pipeline predictions on raw rows:", loaded.predict_proba(raw_rows)[:, 1].round(3))
assert np.allclose(loaded.predict_proba(raw_rows), deploy.predict_proba(raw_rows)), "reload mismatch"
# Robustness checks: unseen category, extra ID column, single row
odd = raw_rows.iloc[[0]].copy(); odd["PaymentMethod"] = "Crypto"; print("Unseen payment method handled ->", loaded.predict_proba(odd)[:, 1].round(3))
RES["e2e_ok"] = True
# Processed dataset + risk list for the business
processed = loaded[:-2 if "select" in loaded.named_steps else -1].transform(X) if False else deploy[:-1].transform(X)
processed.assign(Churn=y.values).to_csv(ROOT/"data"/"churn_processed.csv", index=False)
risk = df[["CustomerID", "Tenure", "MonthlyCharges", "Contract"]].assign(churn_probability=loaded.predict_proba(X)[:, 1].round(4)).sort_values("churn_probability", ascending=False)
risk.assign(risk_tier=pd.cut(risk.churn_probability, [-.01, .3, .7, 1.0], labels=["Low", "Medium", "High"])).to_csv(ROOT/"data"/"churn_risk_scores.csv", index=False)
RES["risk_tiers"] = py(pd.cut(risk.churn_probability, [-.01, .3, .7, 1.0], labels=["Low", "Medium", "High"]).value_counts().to_dict())
print("Processed shape:", processed.shape, "| risk tiers:", RES["risk_tiers"])'''))
add(C('''# Final printed summary and save results for the reports
print("CUSTOMER CHURN PREDICTION PIPELINE")
print(f"Encodings used: label, ordinal, one-hot, frequency, target (5)   |   Scalers compared: Min-Max, Standard, Robust (3)")
print(f"Engineered features: {len(FE_CATALOG)}   |   Features after encoding: {Xt.shape[1]}   |   Kept by selector: {len(kept)}")
print(f"Selected model: {best_name}")
print(f"Test ROC-AUC {test_m['ROC_AUC']:.3f} | Avg precision {test_m['Avg_precision']:.3f} | Recall {test_m['Recall']:.2f} | Precision {test_m['Precision']:.2f} | F1 {test_m['F1']:.2f}")
RES["n_features_after_encoding"] = int(Xt.shape[1]); RES["feature_columns"] = list(Xt.columns)
(ROOT/"reports"/"results.json").write_text(json.dumps(py(RES), indent=2))'''))
add(M('''## Summary
- **Encodings (5):** label, ordinal, one-hot, frequency, target. **Scalers (3):** Min-Max, Standard, Robust, compared across four algorithms.
- **Outliers:** none in the raw columns; engineered ratios have many, and they are mostly genuine new-customer signal, so they are **capped, not deleted**.
- **Features:** 12 engineered; selection reduces 21 encoded columns to a compact set without losing accuracy.
- **Pipeline:** one scikit-learn object turns a raw customer row into a churn probability, with every learned step fitted on training data only.
- **Caution:** tenure nearly separates churners in this dataset, so scores are very high and feature engineering has limited headroom; see the reports for the honest reading.'''))

nb = nbf.v4.new_notebook(); nb.cells = cells; nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nbf.write(nb, "churn_prediction_pipeline.ipynb"); print("ok")
