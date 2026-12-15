import nbformat as nbf
def nb(cells):
    n=nbf.v4.new_notebook()
    n.cells=[nbf.v4.new_markdown_cell(c[1]) if c[0]=='m' else nbf.v4.new_code_cell(c[1]) for c in cells]
    n.metadata['kernelspec']={'display_name':'Python 3','language':'python','name':'python3'}
    return n

SETUP = '''import warnings; warnings.filterwarnings("ignore")
import json, pathlib
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from scipy import stats
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi":110,"axes.titleweight":"bold","axes.spines.top":False,"axes.spines.right":False})
ROOT = pathlib.Path.cwd().parent if pathlib.Path.cwd().name=="notebooks" else pathlib.Path.cwd()
DATA, FIG = ROOT/"data", ROOT/"figures"; FIG.mkdir(exist_ok=True)
NAVY, TEAL, RED, GREY = "#1F3A5F", "#2A9D8F", "#E4572E", "#8D99AE"
RES = ROOT/"data"/"results.json"
def load_res(): return json.loads(RES.read_text()) if RES.exists() else {}
def save_res(**kw):
    r = load_res(); r.update(kw); RES.write_text(json.dumps(r, indent=2, default=float))'''

# ---------- Notebook 1 ----------
n1 = nb([
('m','''# 1. Project Planning, Data Preparation & Cleaning
**Capstone: Complete Business Analysis Project — Customer Churn & Retention**

## Phase 1 — Project planning
**Business problem.** A subscription business (telecom-style plans billed monthly) is losing customers. Leadership wants to know *who* leaves, *when* they leave, *what it costs*, and *what to do about it*.

**Objectives**
1. Quantify churn and the recurring revenue it removes.
2. Identify the customer characteristics that drive churn.
3. Build a model that flags at-risk customers early.
4. Recommend actions with an implementation plan and expected return.

**Success metrics:** churn rate (baseline), monthly recurring revenue (MRR) at risk, model ROC-AUC ≥ 0.80 on hold-out data, and a target to cut first-year churn by 25–30 % within two quarters.

**Analysis plan:** data quality audit → EDA → hypothesis tests (chi-square, Mann–Whitney) → logistic regression + decision tree → survival-style tenure analysis → recommendations.

## Phase 2 — Data collection & preparation
Source: `data/raw_data.csv` (customer-level snapshot, 500 customers, 9 columns).'''),
('c',SETUP),
('c','''raw = pd.read_csv(DATA/"raw_data.csv")
print(raw.shape); raw.head()'''),
('m','## Data dictionary'),
('c','''dictionary = pd.DataFrame({
 "column":raw.columns,
 "dtype":raw.dtypes.astype(str).values,
 "meaning":["Unique customer id","Months as a customer","Current monthly bill (currency units)",
            "Cumulative amount billed (as recorded)","Contract type","Payment method","Paperless billing enrolled",
            "1 = senior citizen","1 = customer churned (target)"]})
dictionary'''),
('m','## Data-quality audit'),
('c','''audit = {
 "rows": len(raw), "columns": raw.shape[1],
 "missing_cells": int(raw.isna().sum().sum()),
 "duplicate_rows": int(raw.duplicated().sum()),
 "duplicate_customer_ids": int(raw.CustomerID.duplicated().sum()),
 "negative_or_zero_tenure": int((raw.Tenure<=0).sum()),
 "churn_not_0_1": int((~raw.Churn.isin([0,1])).sum()),
}
print(pd.Series(audit))
# Logical check: TotalCharges should be roughly Tenure x MonthlyCharges
raw["ExpectedTotal"] = raw.Tenure*raw.MonthlyCharges
raw["TotalGap"] = raw.TotalCharges - raw.ExpectedTotal
within10 = (raw.TotalGap.abs() <= 0.10*raw.ExpectedTotal).mean()
corr_tc = raw[["TotalCharges","ExpectedTotal"]].corr().iloc[0,1]
print(f"\\nTotalCharges within +-10% of Tenure x MonthlyCharges: {within10:.1%}")
print(f"Correlation(TotalCharges, Tenure x MonthlyCharges): {corr_tc:.2f}")
print(f"TotalCharges exceeds Tenure x MonthlyCharges in {(raw.TotalGap>0).mean():.1%} of rows")'''),
('m','''**Finding — `TotalCharges` is not reliable.** It should track `Tenure × MonthlyCharges`, but it barely correlates with it and is uncorrelated with tenure. Customers who joined 3 months ago have cumulative bills of thousands. We therefore **keep the column for reference but exclude it from modelling** (it would add noise, and in a real engagement we would raise this with the billing-data owner). All other fields are complete and valid.'''),
('c','''fig, ax = plt.subplots(1,2, figsize=(11,4))
ax[0].scatter(raw.ExpectedTotal, raw.TotalCharges, s=12, alpha=.5, color=NAVY)
lim = raw[["ExpectedTotal","TotalCharges"]].max().max()
ax[0].plot([0,lim],[0,lim], color=RED, ls="--", label="expected (y = x)")
ax[0].set(title="Recorded vs expected total charges", xlabel="Tenure x MonthlyCharges", ylabel="TotalCharges"); ax[0].legend()
ax[1].hist(raw.TotalGap, bins=30, color=TEAL); ax[1].set(title="Gap: recorded - expected", xlabel="Gap")
plt.tight_layout(); plt.savefig(FIG/"fig01_data_quality_totalcharges.png", bbox_inches="tight"); plt.show()
save_res(dq_within10=float(within10), dq_corr=float(corr_tc))'''),
('m','## Cleaning & feature engineering'),
('c','''df = raw.drop(columns=["ExpectedTotal","TotalGap"]).copy()
df["CustomerID"] = df.CustomerID.str.strip()
for c in ["Contract","PaymentMethod","PaperlessBilling"]:
    df[c] = df[c].str.strip().astype("category")
df["SeniorCitizen"] = df.SeniorCitizen.astype(int)

# Engineered features (documented)
df["TenureBand"] = pd.cut(df.Tenure, [0,12,24,48,72], labels=["0-12 m","13-24 m","25-48 m","49-72 m"])
df["NewCustomer"] = (df.Tenure<=12).astype(int)                      # first-year customer flag
df["ChargeBand"] = pd.qcut(df.MonthlyCharges, 4, labels=["Low","Mid-low","Mid-high","High"])
df["ChurnLabel"] = df.Churn.map({0:"Retained",1:"Churned"})
df["MRR_AtRisk"] = df.MonthlyCharges*df.Churn                        # monthly revenue lost to churned customers

# Outlier check (IQR)
out = {}
for c in ["Tenure","MonthlyCharges"]:
    q1,q3 = df[c].quantile([.25,.75]); iqr=q3-q1
    out[c] = int(((df[c]<q1-1.5*iqr)|(df[c]>q3+1.5*iqr)).sum())
print("IQR outliers:", out)
df.to_csv(DATA/"cleaned_data.csv", index=False)
print(df.shape, "-> saved data/cleaned_data.csv"); df.head()'''),
('c','''summary = dict(n_customers=int(len(df)), n_churned=int(df.Churn.sum()), churn_rate=float(df.Churn.mean()),
               total_mrr=float(df.MonthlyCharges.sum()), churned_mrr=float(df.MRR_AtRisk.sum()))
summary["mrr_lost_pct"] = summary["churned_mrr"]/summary["total_mrr"]
save_res(**summary, audit=audit, outliers=out); print(summary)'''),
('m','''### Cleaning log
| Step | Action | Result |
|---|---|---|
| Missing values | Checked every column | None found |
| Duplicates | Checked rows and `CustomerID` | None found |
| Types | Categorical columns typed; flags cast to int | Done |
| Outliers | IQR rule on tenure and charges | None / negligible |
| `TotalCharges` | Logic check vs tenure × monthly | **Inconsistent — excluded from modelling** |
| New features | `TenureBand`, `NewCustomer`, `ChargeBand`, `MRR_AtRisk` | Added |
| Output | `data/cleaned_data.csv` | Saved |'''),
])

# ---------- Notebook 2 ----------
n2 = nb([
('m','''# 2. Exploratory Data Analysis (Phase 3)
Goal: understand the shape of the data and find the patterns worth testing in Notebook 3.'''),
('c',SETUP),
('c','''df = pd.read_csv(DATA/"cleaned_data.csv")
df["TenureBand"] = pd.Categorical(df.TenureBand, ["0-12 m","13-24 m","25-48 m","49-72 m"], ordered=True)
df["ChargeBand"] = pd.Categorical(df.ChargeBand, ["Low","Mid-low","Mid-high","High"], ordered=True)
print(df.shape); df.describe().round(1).T'''),
('m','## 1. How big is the churn problem?'),
('c','''rate = df.Churn.mean()
fig, ax = plt.subplots(1,2, figsize=(11,4))
cnt = df.ChurnLabel.value_counts().reindex(["Retained","Churned"])
ax[0].bar(cnt.index, cnt.values, color=[TEAL,RED])
for i,v in enumerate(cnt.values): ax[0].text(i, v+5, f"{v} ({v/len(df):.1%})", ha="center", fontweight="bold")
ax[0].set(title="Customers by churn status", ylabel="Customers")
mrr = df.groupby("ChurnLabel").MonthlyCharges.sum().reindex(["Retained","Churned"])
ax[1].bar(mrr.index, mrr.values, color=[TEAL,RED])
for i,v in enumerate(mrr.values): ax[1].text(i, v+500, f"{v:,.0f}\\n({v/mrr.sum():.1%})", ha="center", fontweight="bold")
ax[1].set(title="Monthly recurring revenue by status", ylabel="MRR (currency units)"); ax[1].set_ylim(0, mrr.max()*1.18)
plt.tight_layout(); plt.savefig(FIG/"fig02_churn_overview.png", bbox_inches="tight"); plt.show()
print(f"Churn rate {rate:.1%}; churned MRR {df.MRR_AtRisk.sum():,.0f} of {df.MonthlyCharges.sum():,.0f}")'''),
('m','## 2. Tenure — *when* do customers leave?'),
('c','''fig, ax = plt.subplots(1,2, figsize=(12,4.2))
sns.histplot(data=df, x="Tenure", hue="ChurnLabel", bins=24, multiple="stack", palette={"Retained":TEAL,"Churned":RED}, ax=ax[0])
ax[0].axvline(12, color="k", ls="--"); ax[0].text(12.5, ax[0].get_ylim()[1]*.9, "12 months", fontsize=9)
ax[0].set(title="Tenure distribution: every churner leaves in year 1")
tb = df.groupby("TenureBand", observed=True).Churn.agg(["mean","sum","count"])
ax[1].bar(tb.index.astype(str), tb["mean"]*100, color=[RED,TEAL,TEAL,TEAL])
for i,(m,s,c) in enumerate(zip(tb["mean"],tb["sum"],tb["count"])): ax[1].text(i, m*100+1.5, f"{m:.0%}\\n({s}/{c})", ha="center", fontweight="bold")
ax[1].set(title="Churn rate by tenure band", ylabel="Churn rate (%)"); ax[1].set_ylim(0,80)
plt.tight_layout(); plt.savefig(FIG/"fig03_tenure.png", bbox_inches="tight"); plt.show()
print(tb); print("\\nChurners: max tenure =", df[df.Churn==1].Tenure.max(), "| mean =", round(df[df.Churn==1].Tenure.mean(),1))'''),
('c','''# Month-by-month churn in the first year (hazard-style view)
m = df[df.Tenure<=12].groupby("Tenure").Churn.agg(["mean","count"])
fig, ax = plt.subplots(figsize=(9,3.8))
ax.bar(m.index, m["mean"]*100, color=NAVY)
ax.set(title="First-year churn rate by tenure month", xlabel="Tenure (months)", ylabel="Churn rate (%)", xticks=range(1,13))
for x,(r,c) in m.iterrows(): ax.text(x, r*100+1.5, f"n={int(c)}", ha="center", fontsize=8)
plt.tight_layout(); plt.savefig(FIG/"fig04_first_year_monthly.png", bbox_inches="tight"); plt.show()'''),
('m','## 3. Contract, payment and billing'),
('c','''fig, ax = plt.subplots(1,3, figsize=(14,4.2))
for a,col in zip(ax,["Contract","PaymentMethod","PaperlessBilling"]):
    g = df.groupby(col, observed=True).Churn.agg(["mean","sum","count"]).sort_values("mean", ascending=False)
    a.bar(g.index.astype(str), g["mean"]*100, color=[RED if m==g["mean"].max() else GREY for m in g["mean"]])
    for i,(m_,s,c) in enumerate(zip(g["mean"],g["sum"],g["count"])): a.text(i, m_*100+.6, f"{m_:.1%}\\n({s}/{c})", ha="center", fontsize=9, fontweight="bold")
    a.set(title=f"Churn by {col}", ylabel="Churn rate (%)"); a.set_ylim(0, 27); a.tick_params(axis="x", rotation=12)
plt.tight_layout(); plt.savefig(FIG/"fig05_categorical_churn.png", bbox_inches="tight"); plt.show()'''),
('m','## 4. Price sensitivity'),
('c','''fig, ax = plt.subplots(1,2, figsize=(12,4.2))
sns.boxplot(data=df, x="ChurnLabel", y="MonthlyCharges", order=["Retained","Churned"], palette=[TEAL,RED], ax=ax[0])
ax[0].set(title="Monthly charges: churned vs retained")
cb = df.groupby("ChargeBand", observed=True).Churn.mean()*100
ax[1].bar(cb.index.astype(str), cb.values, color=NAVY)
for i,v in enumerate(cb.values): ax[1].text(i, v+.3, f"{v:.1f}%", ha="center", fontweight="bold")
ax[1].set(title="Churn rate by monthly-charge quartile", ylabel="Churn rate (%)")
plt.tight_layout(); plt.savefig(FIG/"fig06_price.png", bbox_inches="tight"); plt.show()'''),
('m','## 5. Where is the risk concentrated? (first-year customers)'),
('c','''new = df[df.Tenure<=12]
pv = new.pivot_table(index="Contract", columns="ChargeBand", values="Churn", aggfunc="mean", observed=True)*100
cn = new.pivot_table(index="Contract", columns="ChargeBand", values="Churn", aggfunc="count", observed=True)
fig, ax = plt.subplots(figsize=(8,3.6))
sns.heatmap(pv, annot=pv.round(0).astype(int).astype(str)+"%\\n(n="+cn.fillna(0).astype(int).astype(str)+")", fmt="", cmap="Reds", cbar_kws={"label":"Churn rate (%)"}, ax=ax)
ax.set(title="First-year churn: contract x monthly-charge band", xlabel="", ylabel="")
plt.tight_layout(); plt.savefig(FIG/"fig07_heatmap_first_year.png", bbox_inches="tight"); plt.show()
print("First-year customers:", len(new), "| churn rate", f"{new.Churn.mean():.1%}")
print(new.groupby("Contract", observed=True).Churn.agg(["mean","sum","count"]))'''),
('c','''# Correlations
num = df[["Tenure","MonthlyCharges","TotalCharges","SeniorCitizen","Churn"]]
fig, ax = plt.subplots(figsize=(6.2,4.6))
sns.heatmap(num.corr(), annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax)
ax.set(title="Correlation matrix")
plt.tight_layout(); plt.savefig(FIG/"fig08_correlation.png", bbox_inches="tight"); plt.show()'''),
('m','''## EDA takeaways
1. **Churn is 10.6 %** (53 of 500 customers) and removes **12.1 % of MRR** — churners pay *more* than average.
2. **It is a first-year problem.** All 53 churners left within 11 months; no customer beyond month 12 churned. First-year churn is 63 %.
3. **Month-to-month contracts are the trigger:** all 35 first-year month-to-month customers churned.
4. **Higher bills, higher risk.** Churned customers pay about 18 currency units more per month.
5. Payment method, paperless billing and senior status show no meaningful differences (tested formally in Notebook 3).'''),
])

# ---------- Notebook 3 ----------
n3 = nb([
('m','''# 3. Advanced Analysis & Recommendations (Phases 4–5)
Techniques used (3 required, 5 applied): **(1) hypothesis testing** (chi-square, Mann–Whitney U), **(2) effect-size & segmentation analysis**, **(3) logistic regression**, **(4) decision tree**, **(5) revenue-at-risk / ROI scenario modelling**.'''),
('c',SETUP+'''
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, roc_curve, confusion_matrix, classification_report, precision_score, recall_score, f1_score
import statsmodels.api as sm'''),
('c','''df = pd.read_csv(DATA/"cleaned_data.csv"); print(df.shape)'''),
('m','## 1. Hypothesis tests'),
('c','''rows = []
# Categorical drivers: chi-square + Cramer's V
for col in ["Contract","PaymentMethod","PaperlessBilling","SeniorCitizen"]:
    ct = pd.crosstab(df[col], df.Churn); chi2,p,dof,_ = stats.chi2_contingency(ct)
    v = np.sqrt(chi2/(len(df)*(min(ct.shape)-1)))
    rows.append([col,"Chi-square",round(chi2,2),p,round(v,3)])
# Numeric drivers: Mann-Whitney U + rank-biserial effect size
for col in ["Tenure","MonthlyCharges"]:
    a,b = df[df.Churn==1][col], df[df.Churn==0][col]
    u,p = stats.mannwhitneyu(a,b); r = 1-2*u/(len(a)*len(b))
    rows.append([col,"Mann-Whitney U",round(u,1),p,round(abs(r),3)])
tests = pd.DataFrame(rows, columns=["Variable","Test","Statistic","p_value","Effect_size"])
tests["Significant (a=0.05)"] = np.where(tests.p_value<0.05,"YES","no")
tests["p_value"] = tests.p_value.map(lambda x: f"{x:.2e}")
print(tests.to_string(index=False))
save_res(tests=tests.to_dict("records"))'''),
('c','''# Does contract still matter once tenure is controlled? (first-year customers only)
new = df[df.Tenure<=12]
ct = pd.crosstab(new.Contract, new.Churn); chi2,p,_,_ = stats.chi2_contingency(ct)
print(ct); print(f"First-year only: chi2={chi2:.1f}, p={p:.2e}")
# Risk ratio: month-to-month vs contracted, first year
mtm = new[new.Contract=="Month-to-month"].Churn.mean(); oth = new[new.Contract!="Month-to-month"].Churn.mean()
print(f"First-year churn: month-to-month {mtm:.0%} vs contracted {oth:.0%} -> risk ratio {mtm/oth:.2f}")
# Bootstrap 95% CI for overall churn rate
rng = np.random.default_rng(42)
boot = [rng.choice(df.Churn.values, len(df)).mean() for _ in range(5000)]
lo,hi = np.percentile(boot,[2.5,97.5]); print(f"Overall churn 95% CI: {lo:.1%} - {hi:.1%}")
# Wilson CI for first-year churn
from statsmodels.stats.proportion import proportion_confint
l2,h2 = proportion_confint(int(new.Churn.sum()), len(new), method="wilson")
print(f"First-year churn {new.Churn.mean():.1%}, 95% CI {l2:.1%} - {h2:.1%}")
save_res(first_year_n=int(len(new)), first_year_churn=float(new.Churn.mean()), first_year_ci=[float(l2),float(h2)],
         overall_ci=[float(lo),float(hi)], mtm_fy_rate=float(mtm), contracted_fy_rate=float(oth), mtm_fy_n=int((new.Contract=="Month-to-month").sum()),
         mtm_fy_churned=int(new[new.Contract=="Month-to-month"].Churn.sum()), fy_chi2_p=float(p))'''),
('m','''**Reading the tests.** Tenure and contract type are decisive; monthly charges are a smaller but significant driver. Payment method, paperless billing and senior status are *not* significant — acting on them would waste budget.'''),
('m','## 2. Logistic regression (explanatory + predictive)'),
('c','''# Features exclude TotalCharges (data-quality issue) and engineered flags that duplicate Tenure
X = pd.get_dummies(df[["Tenure","MonthlyCharges","Contract","PaymentMethod","PaperlessBilling","SeniorCitizen"]], drop_first=True).astype(float)
y = df.Churn
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=.25,stratify=y,random_state=42)
print("Train", Xtr.shape, "Test", Xte.shape, "| churners in test:", int(yte.sum()))
# Statsmodels for coefficients/odds ratios (standardised numerics for comparability)
Xs = X.copy(); Xs[["Tenure","MonthlyCharges"]] = (Xs[["Tenure","MonthlyCharges"]]-Xs[["Tenure","MonthlyCharges"]].mean())/Xs[["Tenure","MonthlyCharges"]].std()
try:
    sm_fit = sm.Logit(y, sm.add_constant(Xs)).fit(disp=0)
    orr = pd.DataFrame({"odds_ratio":np.exp(sm_fit.params),"p_value":sm_fit.pvalues}).round(4)
    print(orr)
except Exception as e:
    print("Statsmodels fit issue (perfect separation likely):", e)'''),
('c','''lr = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=2000, class_weight="balanced"))
cv = StratifiedKFold(5, shuffle=True, random_state=42)
cv_auc = cross_val_score(lr, X, y, cv=cv, scoring="roc_auc")
lr.fit(Xtr,ytr); p_lr = lr.predict_proba(Xte)[:,1]; pred_lr = (p_lr>=.5).astype(int)
print(f"5-fold CV ROC-AUC: {cv_auc.mean():.3f} +- {cv_auc.std():.3f}")
print(f"Hold-out ROC-AUC: {roc_auc_score(yte,p_lr):.3f}")
print(classification_report(yte,pred_lr,target_names=["Retained","Churned"]))
coef = pd.Series(lr[-1].coef_[0], index=X.columns).sort_values()
print(coef.round(3))'''),
('m','## 3. Decision tree (interpretable rules)'),
('c','''tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=8, class_weight="balanced", random_state=42)
cv_auc_t = cross_val_score(tree, X, y, cv=cv, scoring="roc_auc")
tree.fit(Xtr,ytr); p_t = tree.predict_proba(Xte)[:,1]; pred_t = tree.predict(Xte)
print(f"5-fold CV ROC-AUC: {cv_auc_t.mean():.3f} +- {cv_auc_t.std():.3f} | Hold-out ROC-AUC: {roc_auc_score(yte,p_t):.3f}")
print(export_text(tree, feature_names=list(X.columns)))
fig, ax = plt.subplots(figsize=(13,5.5))
plot_tree(tree, feature_names=list(X.columns), class_names=["Retained","Churned"], filled=True, rounded=True, fontsize=8, ax=ax, impurity=False)
ax.set_title("Decision tree: customer churn rules"); plt.tight_layout(); plt.savefig(FIG/"fig09_decision_tree.png", bbox_inches="tight"); plt.show()'''),
('c','''# Model comparison figure
fig, ax = plt.subplots(1,3, figsize=(16,4.6))
for name,p,c in [("Logistic regression",p_lr,NAVY),("Decision tree",p_t,TEAL)]:
    fpr,tpr,_ = roc_curve(yte,p); ax[0].plot(fpr,tpr,color=c,lw=2,label=f"{name} (AUC {roc_auc_score(yte,p):.2f})")
ax[0].plot([0,1],[0,1],"k--",lw=1); ax[0].set(title="ROC curves (hold-out)", xlabel="False-positive rate", ylabel="True-positive rate"); ax[0].legend(loc="lower right")
cm = confusion_matrix(yte,pred_lr); sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, xticklabels=["Retained","Churned"], yticklabels=["Retained","Churned"], ax=ax[1])
ax[1].set(title="Confusion matrix - logistic regression", xlabel="Predicted", ylabel="Actual")
coef.plot.barh(color=[RED if v>0 else TEAL for v in coef], ax=ax[2]); ax[2].set(title="Logistic coefficients (standardised)\\nred = raises churn risk")
plt.tight_layout(); plt.savefig(FIG/"fig10_model_performance.png", bbox_inches="tight"); plt.show()
save_res(lr_cv_auc=float(cv_auc.mean()), lr_cv_sd=float(cv_auc.std()), lr_test_auc=float(roc_auc_score(yte,p_lr)),
         lr_precision=float(precision_score(yte,pred_lr)), lr_recall=float(recall_score(yte,pred_lr)), lr_f1=float(f1_score(yte,pred_lr)),
         tree_cv_auc=float(cv_auc_t.mean()), tree_test_auc=float(roc_auc_score(yte,p_t)),
         tree_precision=float(precision_score(yte,pred_t)), tree_recall=float(recall_score(yte,pred_t)),
         coef=coef.round(3).to_dict(), test_n=int(len(yte)), test_churners=int(yte.sum()))'''),
('m','''**Model caution.** Because *every* churner has tenure ≤ 11 months, tenure almost perfectly separates the classes, so AUC is very high. That is a real feature of this dataset, but it also means (a) the model is mostly a "new-customer" detector and (b) with only 53 churners, performance on new data should be monitored rather than trusted blindly. The decision tree is the more useful business artefact because it shows the rules.'''),
('m','## 4. Risk segmentation & revenue at risk'),
('c','''# Score everyone with the full-data logistic model, then segment into risk tiers
lr.fit(X,y); df["ChurnProb"] = lr.predict_proba(X)[:,1]
df["RiskTier"] = pd.cut(df.ChurnProb, [0,.2,.6,1.0], labels=["Low","Medium","High"], include_lowest=True)
seg = df.groupby("RiskTier", observed=True).agg(customers=("Churn","size"), actual_churn_rate=("Churn","mean"), mrr=("MonthlyCharges","sum"), churned=("Churn","sum")).round(3)
print(seg)
# Practical rule-based segments (easy for the business to act on)
df["Segment"] = np.select([(df.Tenure<=12)&(df.Contract=="Month-to-month"),(df.Tenure<=12)],["A: New + month-to-month","B: New + 1/2-year contract"],"C: Established (13+ months)")
sg = df.groupby("Segment").agg(customers=("Churn","size"), churned=("Churn","sum"), churn_rate=("Churn","mean"), mrr=("MonthlyCharges","sum"), churned_mrr=("MRR_AtRisk","sum")).round(3)
print(sg)
fig, ax = plt.subplots(1,2, figsize=(12,4.2))
ax[0].bar(sg.index.str.slice(0,2), sg.churn_rate*100, color=[RED,"#F4A261",TEAL])
for i,(r,n_,c_) in enumerate(zip(sg.churn_rate,sg.customers,sg.churned)): ax[0].text(i, r*100+2, f"{r:.0%}\\n({c_}/{n_})", ha="center", fontweight="bold")
ax[0].set(title="Churn rate by action segment", ylabel="Churn rate (%)", ylim=(0,125)); ax[0].set_xticklabels(["A: New +\\nmonth-to-month","B: New +\\n1/2-yr contract","C: Established\\n(13+ months)"])
ax[1].bar(sg.index.str.slice(0,2), sg.churned_mrr, color=[RED,"#F4A261",TEAL])
for i,v in enumerate(sg.churned_mrr): ax[1].text(i, v+60, f"{v:,.0f}", ha="center", fontweight="bold")
ax[1].set(title="Monthly revenue already lost, by segment", ylabel="Churned MRR"); ax[1].set_xticklabels(["A","B","C"])
plt.tight_layout(); plt.savefig(FIG/"fig11_segments.png", bbox_inches="tight"); plt.show()
save_res(segments=sg.reset_index().to_dict("records"), risk_tiers=seg.reset_index().to_dict("records"))'''),
('m','## 5. Business impact & ROI scenarios'),
('c','''# Assumptions are explicit and editable
avg_mrr_churner = df[df.Churn==1].MonthlyCharges.mean()
annual_loss = df.MRR_AtRisk.sum()*12
cust_value_12m = avg_mrr_churner*12
at_risk_now = df[(df.Tenure<=12)&(df.Contract=="Month-to-month")]    # live first-year month-to-month customers
print(f"Avg monthly bill of churners: {avg_mrr_churner:,.1f} | annualised revenue lost: {annual_loss:,.0f}")
scen = []
for name,reduction in [("Conservative (-15% churn)",.15),("Target (-30% churn)",.30),("Stretch (-45% churn)",.45)]:
    saved = round(df.Churn.sum()*reduction)
    scen.append([name, saved, saved*cust_value_12m])
scen = pd.DataFrame(scen, columns=["Scenario","Customers retained","Annual revenue saved"])
# Programme cost assumptions (illustrative - replace with finance-approved figures)
seg_a_b = df[df.Tenure<=12]                                           # all first-year customers are in scope
INCENTIVE_MONTHS = 1.0                                                # one month's bill as a retention incentive
OUTREACH_COST_PER_CUSTOMER = 25                                       # onboarding calls / check-ins per first-year customer
cost_incentive = seg_a_b.MonthlyCharges.mean()*INCENTIVE_MONTHS*len(seg_a_b)
cost_fixed = OUTREACH_COST_PER_CUSTOMER*len(seg_a_b)
scen["Programme cost"] = cost_incentive+cost_fixed
scen["Net benefit"] = scen["Annual revenue saved"]-scen["Programme cost"]
scen["ROI"] = (scen["Net benefit"]/scen["Programme cost"]).round(2)
print(scen.round(2).to_string(index=False))
fig, ax = plt.subplots(figsize=(8.5,4))
ax.bar(scen.Scenario, scen["Annual revenue saved"], color=TEAL, label="Revenue saved"); ax.axhline(cost_incentive+cost_fixed, color=RED, ls="--", label=f"Programme cost ({cost_incentive+cost_fixed:,.0f})")
for i,v in enumerate(scen["Annual revenue saved"]): ax.text(i, v+500, f"{v:,.0f}", ha="center", fontweight="bold")
ax.set(title="Annual revenue saved vs programme cost", ylabel="Currency units"); ax.legend()
plt.tight_layout(); plt.savefig(FIG/"fig12_roi_scenarios.png", bbox_inches="tight"); plt.show()
save_res(avg_mrr_churner=float(avg_mrr_churner), annual_loss=float(annual_loss), cost_incentive=float(cost_incentive), cost_fixed=float(cost_fixed),
         scenarios=scen.to_dict("records"), live_fy_mtm=int(len(at_risk_now)), live_fy_mtm_mrr=float(at_risk_now.MonthlyCharges.sum()))
df.drop(columns=["ChurnProb"]).assign(RiskTier=df.RiskTier, Segment=df.Segment).to_csv(DATA/"scored_customers.csv", index=False)'''),
('m','''> **Important caveat on this scenario table.** The data is a single snapshot: it shows customers who *have already churned*, so all 35 first-year month-to-month customers in the data are churned and none are "live". The ROI figures therefore model a **repeat cohort** (the same behaviour recurring on the next intake of customers) using the cost and benefit assumptions stated above. They are planning estimates, not forecasts — replace the assumptions with finance-approved numbers before presenting externally.'''),
('m','''## 6. Recommendations
| # | Recommendation | Evidence | Owner | Timing |
|---|---|---|---|---|
| 1 | **Run a 12-month onboarding & early-life programme** (welcome call at day 7, check-ins at months 1, 3, 6, 9) | 100 % of churn occurs before month 12 | Customer Success | Weeks 1–4 |
| 2 | **Convert month-to-month sign-ups to 1-year contracts** with a first-year incentive | 35/35 first-year month-to-month churned vs 31–43 % on contracts | Sales / Pricing | Weeks 2–8 |
| 3 | **Right-size high bills for new customers** (bill review at month 2; plan-fit offers) | Churners pay ~18 more per month; p < 0.05 | Pricing / Support | Weeks 4–10 |
| 4 | **Deploy the churn-risk score** as a weekly list for retention agents | Hold-out AUC reported above | Data / MIS team | Weeks 4–8 |
| 5 | **Do not spend on payment method, paperless or senior-specific campaigns** | Differences not statistically significant | Marketing | Immediate |
| 6 | **Fix `TotalCharges` data feed** | Recorded totals disagree with tenure × bill | Billing / IT | Weeks 1–6 |'''),
])
IMPORTS3 = SETUP.split("RES = ")[0]
cells=[]
for tag,n_ in [("1",n1),("2",n2),("3",n3)]:
    for i,c in enumerate(n_.cells):
        if c.cell_type=="code" and c.source.startswith("import warnings"): 
            if tag=="1": cells.append(c)
            elif tag=="3": cells.append(nbf.v4.new_code_cell(c.source.split("import statsmodels.api as sm")[0].split("from sklearn.model_selection")[-1].join(["from sklearn.model_selection","import statsmodels.api as sm"]) ))
            continue
        cells.append(c)
cap = nbf.v4.new_notebook(); cap.cells=[nbf.v4.new_markdown_cell("# Capstone — Complete Business Analysis Project\n**Customer Churn & Retention Analysis** · single consolidated notebook (Parts 1–3 = `notebooks/1_data_cleaning`, `2_eda`, `3_analysis`).\n\nRun top to bottom: `jupyter nbconvert --to notebook --execute --inplace capstone_analysis.ipynb`")]+cells
cap.metadata["kernelspec"]={"display_name":"Python 3","language":"python","name":"python3"}
nbf.write(cap,"capstone_analysis.ipynb")
for name,n in [("1_data_cleaning",n1),("2_eda",n2),("3_analysis",n3)]:
    nbf.write(n, f"notebooks/{name}.ipynb")
print("written")
