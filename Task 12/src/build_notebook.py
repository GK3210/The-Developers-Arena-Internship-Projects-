import nbformat as nbf
M = lambda t: nbf.v4.new_markdown_cell(t); C = lambda t: nbf.v4.new_code_cell(t)
cells = []; add = cells.append

add(M('''# Comprehensive Data Science Project: Customer Churn Risk, from Data to Deployed Application

**Business question:** *Which customers should the retention team contact each week, and what is that outreach worth?*

This notebook walks through the complete workflow. Reusable code lives in `src/`, the web service in `deployment/`.

| Phase | Days | Content | Section |
|---|---|---|---|
| 1 | 1-2 | Project setup: problem, success metrics, plan | §1 |
| 2 | 3-4 | Data collection: inventory, data dictionary, quality validation | §2 |
| 3 | 5-6 | Exploratory analysis | §3 |
| 4 | 7-9 | Model development: features, comparison, tuning, calibration, decision threshold, evaluation | §4 |
| 5 | 10-11 | Deployment preparation: export, API, frontend, monitoring | §5 |
| 6 | 12-13 | Documentation and presentation | §6 |
| 7 | 14 | Career preparation | see `career/` |'''))
add(C('''import warnings; warnings.filterwarnings("ignore")
import sys, json, pathlib, subprocess, joblib
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from matplotlib.patches import FancyBboxPatch
from scipy import stats
from sklearn.calibration import calibration_curve
from sklearn.metrics import roc_curve, precision_recall_curve, confusion_matrix
ROOT = pathlib.Path.cwd(); sys.path.insert(0, str(ROOT))
from src.config import *
from src.data import *
from src.features import FEATURE_COLUMNS, ENGINEERED, FEATURE_NOTES, ChurnFeatures
from src.economics import campaign_outcome, threshold_sweep, expected_net_benefit
from src.monitoring import drift_report, psi_numeric
from src.train import run_all, cached
from src.predict import ChurnScorer

FIG = ROOT/"figures"; FIG.mkdir(exist_ok=True); (ROOT/"reports").mkdir(exist_ok=True)
sns.set_theme(style="whitegrid"); plt.rcParams.update({"figure.dpi": 110, "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False})
NAVY, TEAL, RED, AMBER, GREY = "#1F3A5F", "#2A9D8F", "#E4572E", "#F4A261", "#8D99AE"
RES = {}
def py(o):
    if isinstance(o, dict): return {str(k): py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [py(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating, float)): return None if np.isnan(o) else float(o)
    if isinstance(o, np.ndarray): return py(o.tolist())
    if isinstance(o, pd.DataFrame): return py(o.reset_index().to_dict("records"))
    if isinstance(o, pd.Series): return py(o.to_dict())
    return o'''))

# ---------------- Phase 1
add(M('## Phase 1 · Project setup'))
add(M('''### 1.1 Business problem
A subscription business loses about one customer in nine, and those customers pay more than average. The retention team can only afford to contact a limited number of customers each week, and every contact has a cost (a bill credit). Contacting everyone wastes money; contacting nobody loses revenue. The team needs a **ranked list with a clear rule for who to contact**, plus an estimate of what the programme is worth.

### 1.2 Stakeholders and decisions
| Stakeholder | Decision supported |
|---|---|
| Retention manager | Weekly call list; incentive budget |
| Customer success agents | What to say to each customer (recommended actions, risk drivers) |
| Finance | Expected return, assumptions to validate in a pilot |
| Data / IT | Run, monitor and retrain the model |

### 1.3 Success metrics
| Level | Metric | Target |
|---|---|---|
| Model | PR-AUC (average precision; suited to a rare outcome) and ROC-AUC on a locked test set | PR-AUC well above the 10.6% base rate; ROC-AUC >= 0.90 |
| Probability quality | Brier score and calibration | Probabilities usable for money decisions |
| Business | Net benefit of targeted outreach versus contacting everyone | Positive, and better than contact-everyone |
| Product | Prediction API latency, input validation, tests | Under 100 ms; invalid input rejected with clear errors; tests pass |

### 1.4 Project plan (14 days)
Phases 1 to 7 above, with the model-development phase containing the longest block (days 7 to 9). The full plan, risks and assumptions are in `reports/`.'''))
add(C('''print(f"Retention economics (assumptions to be validated in a pilot):")
print(f"  save rate {SAVE_RATE:.0%} | offer cost {INCENTIVE_MONTHS:g} month of bill | revenue kept {HORIZON_MONTHS} months")
print(f"  Contact a customer when  p x {SAVE_RATE} x {HORIZON_MONTHS} x bill  >  {INCENTIVE_MONTHS:g} x bill   ->   p > {INCENTIVE_MONTHS:g} / ({SAVE_RATE} x {HORIZON_MONTHS}) = {analytic_threshold():.3f}")
print("The customer's bill cancels out, so the break-even probability is the same for everyone.")
RES["economics"] = {"save_rate": SAVE_RATE, "incentive_months": INCENTIVE_MONTHS, "horizon_months": HORIZON_MONTHS, "break_even_probability": analytic_threshold()}'''))

# ---------------- Phase 2
add(M('## Phase 2 · Data collection and validation'))
add(M('''Three files were provided. Before choosing the problem, each was profiled.'''))
add(C('''files = {"customer_churn.csv": pd.read_csv(ROOT/"data/raw/customer_churn.csv"), "house_prices.csv": pd.read_csv(ROOT/"data/raw/house_prices.csv"), "sales_data.csv": pd.read_csv(ROOT/"data/raw/sales_data.csv")}
inv = pd.DataFrame({k: {"rows": len(v), "columns": v.shape[1], "missing": int(v.isna().sum().sum()), "columns_list": ", ".join(v.columns)} for k, v in files.items()}).T; display(inv)
hp, sd, ch = files["house_prices.csv"], files["sales_data.csv"], files["customer_churn.csv"]
mult = hp.Location.map({"Rural": 1.0, "Suburb": 1.5, "City Center": 2.0}); formula_gap = float((hp.Price - mult*(5000*hp.Area + 1_000_000*hp.Bedrooms + 500_000*hp.Bathrooms - 50_000*hp.Age)).abs().max())
sales_gap = int((sd.Total_Sales - sd.Quantity*sd.Price).abs().max()); print(f"House prices: max gap between price and an exact formula in area, bedrooms, bathrooms, age and location = {formula_gap}  (price is fully determined: nothing left to learn from noise)")
print(f"Sales: Total_Sales = Quantity x Price exactly (max gap {sales_gap}); {sd.Customer_ID.nunique()} unique customers with exactly one purchase each, IDs like '{sd.Customer_ID.iloc[0]}', versus '{ch.CustomerID.iloc[0]}' in the churn file -> no shared key, nothing to join")
RES["inventory"] = py(inv); RES["house_formula_gap"] = formula_gap; RES["sales_identity_gap"] = sales_gap
RES["dataset_choice"] = "Customer churn: the only file with a real, uncertain business outcome (churn) whose predictions drive a decision."'''))
add(M('''**Decision.** The churn file is used: it is the only dataset with a genuine business outcome that a model must predict and that a team would act on. House prices follow an exact formula (a useful teaching dataset, covered in an earlier project, but there is no uncertainty to manage), and the sales file contains 100 one-off purchases that cannot be linked to the churn customers, so forcing them together would be artificial.'''))
add(C('''df = files["customer_churn.csv"]; dd = pd.DataFrame(DATA_DICTIONARY); display(dd); RES["data_dictionary"] = py(dd.drop(columns=[]).to_dict("records"))
q = quality_report(df); RES["quality"] = q; print(json.dumps(q, indent=2))
exp = df.Tenure*df.MonthlyCharges
fig, ax = plt.subplots(1, 2, figsize=(11, 4)); ax[0].scatter(exp, df.TotalCharges, s=10, alpha=.5, color=NAVY); lim = max(exp.max(), df.TotalCharges.max()); ax[0].plot([0, lim], [0, lim], color=RED, ls="--"); ax[0].set(title="TotalCharges vs Tenure x MonthlyCharges", xlabel="Tenure x MonthlyCharges", ylabel="TotalCharges")
ax[1].hist(df.TotalCharges - exp, bins=30, color=TEAL); ax[1].set(title="Recorded minus expected", xlabel="Gap")
plt.tight_layout(); plt.savefig(FIG/"01_totalcharges_quality.png", bbox_inches="tight"); plt.show()'''))
add(M('''**Validation results.** No missing values or duplicates, and every value is in range. One genuine data problem: `TotalCharges` should be roughly tenure × monthly bill but matches within 10% for only about 6% of customers, so it is **excluded from the model** and flagged for the data owner. The same validation function (`src/data.py: validate_frame`) protects the API at prediction time.'''))
add(C('''train, test = split(df); print(f"Train {len(train)} rows ({int(train.Churn.sum())} churners)  |  Test {len(test)} rows ({int(test.Churn.sum())} churners). The test set is locked until the final evaluation in section 4.7.")'''))

# ---------------- Phase 3
add(M('## Phase 3 · Exploratory data analysis (training data only)'))
add(C('''fig, ax = plt.subplots(1, 3, figsize=(16, 4)); cnt = train.Churn.map({0: "Stayed", 1: "Churned"}).value_counts().reindex(["Stayed", "Churned"]); ax[0].bar(cnt.index, cnt.values, color=[TEAL, RED])
for i, v in enumerate(cnt.values): ax[0].text(i, v+4, f"{v} ({v/len(train):.1%})", ha="center", fontweight="bold")
ax[0].set(title="Class balance", ylabel="Customers")
sns.histplot(data=train, x="Tenure", hue=train.Churn.map({0: "Stayed", 1: "Churned"}), bins=24, multiple="stack", palette={"Stayed": TEAL, "Churned": RED}, ax=ax[1]); ax[1].axvline(12, color="k", ls="--"); ax[1].set(title="Tenure: every churner leaves in year one")
tb = train.groupby(pd.cut(train.Tenure, [0, 12, 24, 48, 72], labels=["0-12", "13-24", "25-48", "49-72"]), observed=True).Churn.agg(["mean", "sum", "count"]); ax[2].bar(tb.index.astype(str), tb["mean"]*100, color=[RED, TEAL, TEAL, TEAL])
for i, (m, s, c) in enumerate(zip(tb["mean"], tb["sum"], tb["count"])): ax[2].text(i, m*100+1.5, f"{m:.0%}\\n({s}/{c})", ha="center", fontweight="bold")
ax[2].set(title="Churn rate by tenure band (months)", ylabel="%", ylim=(0, 80)); plt.tight_layout(); plt.savefig(FIG/"02_target_and_tenure.png", bbox_inches="tight"); plt.show()
RES["eda_tenure_bands"] = py(tb); RES["eda_first_year_churn"] = float(train[train.Tenure <= 12].Churn.mean()); RES["eda_later_churn"] = float(train[train.Tenure > 12].Churn.mean())'''))
add(C('''fig, ax = plt.subplots(1, 4, figsize=(17, 3.8)); cat_rates = {}
for a, col in zip(ax, ["Contract", "PaymentMethod", "PaperlessBilling", "SeniorCitizen"]):
    g = train.groupby(col).Churn.agg(["mean", "sum", "count"]); cat_rates[col] = g; a.bar(g.index.astype(str), g["mean"]*100, color=[RED if m == g["mean"].max() else GREY for m in g["mean"]])
    for i, m in enumerate(g["mean"]): a.text(i, m*100+.5, f"{m:.1%}", ha="center", fontweight="bold", fontsize=9)
    a.set(title=f"Churn by {col}", ylabel="%", ylim=(0, 29)); a.tick_params(axis="x", rotation=12)
plt.tight_layout(); plt.savefig(FIG/"03_churn_by_category.png", bbox_inches="tight"); plt.show()
RES["eda_cat_rates"] = {k: py(v) for k, v in cat_rates.items()}
tests = {c: stats.chi2_contingency(pd.crosstab(train[c], train.Churn))[1] for c in ["Contract", "PaymentMethod", "PaperlessBilling", "SeniorCitizen"]}; tests["MonthlyCharges (Mann-Whitney)"] = stats.mannwhitneyu(train.MonthlyCharges[train.Churn == 1], train.MonthlyCharges[train.Churn == 0])[1]
RES["eda_tests"] = py(tests); display(pd.Series(tests, name="p-value").round(4).to_frame())'''))
add(C('''new = train[train.Tenure <= 12]; pv = new.pivot_table(index="Contract", columns=pd.cut(new.MonthlyCharges, [0, 60, 100, 200], labels=["bill <= 60", "60 < bill <= 100", "bill > 100"]), values="Churn", aggfunc="mean", observed=True)*100
cn = new.pivot_table(index="Contract", columns=pd.cut(new.MonthlyCharges, [0, 60, 100, 200], labels=["bill <= 60", "60 < bill <= 100", "bill > 100"]), values="Churn", aggfunc="count", observed=True)
fig, ax = plt.subplots(1, 2, figsize=(14, 4)); sns.heatmap(pv, annot=pv.round(0).astype(int).astype(str)+"%\\n(n="+cn.fillna(0).astype(int).astype(str)+")", fmt="", cmap="Reds", cbar=False, ax=ax[0]); ax[0].set(title="First-year customers: churn by contract and bill", xlabel="", ylabel="")
corr = train[["Tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen", "Churn"]].corr(); sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax[1], cbar=False); ax[1].set_title("Correlation matrix")
plt.tight_layout(); plt.savefig(FIG/"04_first_year_heatmap_corr.png", bbox_inches="tight"); plt.show(); RES["eda_corr_churn"] = py(corr["Churn"])'''))
add(M('''**EDA takeaways**
1. **Churn is a first-year phenomenon:** every churner has tenure of 11 months or less; no customer beyond month 12 churned.
2. **Month-to-month contracts are the main risk factor**; payment method, paperless billing and senior status are not significantly related to churn.
3. Inside the first year, **higher bills add risk** for customers on contracts.
4. **TotalCharges** is unrelated to everything (a data-quality problem, not a signal).
These patterns drive the feature design in the next phase.'''))

# ---------------- Phase 4
add(M('## Phase 4 · Model development'))
add(M('''### 4.1 Feature engineering
Five features are engineered from the raw columns with a **stateless transformer** (`src/features.py`), so nothing is learned from the data and nothing can leak between training and test. Categories are one-hot encoded; unseen categories at prediction time become all-zero indicators instead of crashing.'''))
add(C('''display(pd.DataFrame([{"feature": k, "description": v} for k, v in FEATURE_NOTES.items()])); print(len(FEATURE_COLUMNS), "model features:", FEATURE_COLUMNS)
RES["feature_notes"] = FEATURE_NOTES; RES["feature_columns"] = FEATURE_COLUMNS
t0 = ChurnFeatures().transform(train[INPUT_COLUMNS]); fig, ax = plt.subplots(1, 3, figsize=(15, 3.6))
for a, c in zip(ax, ["LogChargePerTenureMonth", "NewMonthToMonth", "TenureGroup"]):
    g = t0.groupby(train.Churn.values)[c].mean(); a.bar(["Stayed", "Churned"], g.values, color=[TEAL, RED]); a.set(title=f"Mean of {c}")
plt.tight_layout(); plt.savefig(FIG/"05_engineered_features.png", bbox_inches="tight"); plt.show()'''))
add(M('''### 4.2 Run the training pipeline
`run_all()` (the same code as `python -m src.train`) compares three algorithms, tunes the best, studies calibration, derives the decision threshold, evaluates **once** on the locked test set, and exports the deployable model. Slow stages are cached in `cache/`.'''))
add(C('''R = run_all(verbose=True)
RES.update(n_train=R["n_train"], n_test=R["n_test"], train_churners=R["train_churners"], test_churners=R["test_churners"])'''))
add(M('''### 4.3 Model comparison
Three algorithms were scored with 5-fold cross-validation repeated 3 times on the training data. **PR-AUC (average precision)** is the main metric because churn is rare; Brier score and log-loss measure the quality of the probabilities themselves. No class weighting is used, so predicted probabilities stay honest.'''))
add(C('''cmp = R["compare"]; display(cmp.round(4)); RES["compare"] = py(cmp.round(4)); RES["best_family"] = R["best_family"]
fig, ax = plt.subplots(1, 3, figsize=(15, 3.8)); cols = [NAVY, TEAL, AMBER]
for a, (m, t) in zip(ax, [("PR_AUC", "PR-AUC (higher is better)"), ("ROC_AUC", "ROC-AUC (higher is better)"), ("Brier", "Brier score (lower is better)")]):
    a.bar(cmp.index, cmp[m], yerr=cmp.get(m + "_sd"), color=cols, capsize=4); a.set(title=t); a.tick_params(axis="x", rotation=12)
    for i, v in enumerate(cmp[m]): a.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontweight="bold", fontsize=9)
ax[0].set_ylim(0.85, 1.0); ax[1].set_ylim(0.95, 1.0); plt.tight_layout(); plt.savefig(FIG/"06_model_comparison.png", bbox_inches="tight"); plt.show()
print("Best by PR-AUC:", R["best_family"])'''))
add(M('''**Reading the result.** Logistic regression, random forest and gradient boosting are statistically tied (differences are far smaller than the cross-validation spread). When models tie, **the simplest one wins**: logistic regression is fast, transparent, easy to explain to the retention team and cheap to run. This is selected by the rule "highest PR-AUC, and prefer the simpler model within one standard deviation".'''))
add(M('''### 4.4 Hyperparameter tuning
Randomised search (15 settings, 5-fold CV, scored on PR-AUC) over the regularisation strength `C`; stronger regularisation guards against overfitting with only 53 churners.'''))
add(C('''print("Best parameters:", {k: round(float(v), 4) for k, v in R["best_params"].items()}, "| CV PR-AUC:", round(R["tuned_cv_pr_auc"], 4)); tt = R["tune_table"].head(6).copy(); tt["C"] = tt.params.map(lambda d: round(float(d["model__C"]), 4)); display(tt[["C", "mean_test_score", "std_test_score", "rank_test_score"]].round(4))
RES["best_params"] = {k: float(v) for k, v in R["best_params"].items()}; RES["tuned_cv_pr_auc"] = R["tuned_cv_pr_auc"]'''))
add(M('''### 4.5 Probability calibration
A "30% risk" should mean that about 3 in 10 such customers really churn. Because money decisions depend on the probability itself (not just the ranking), calibration is checked with out-of-fold predictions for the raw model and two calibrators.'''))
add(C('''cal = R["calibration"]; display(cal.round(4)); RES["calibration"] = py(cal.round(5)); RES["calibration_choice"] = R["calibration_choice"]
fig, ax = plt.subplots(1, 2, figsize=(12, 4.4)); ax[0].plot([0, 1], [0, 1], "k--", label="perfectly calibrated")
for (k, p), c in zip(R["calibration_oof"].items(), [NAVY, TEAL, AMBER]):
    fr, mp = calibration_curve(train.Churn, p, n_bins=10, strategy="uniform"); ax[0].plot(mp, fr, "o-", color=c, label=f"{k} (Brier {cal.loc[k, 'brier']:.4f})")
ax[0].set(title="Reliability diagram (out-of-fold, training data)", xlabel="Predicted probability", ylabel="Observed churn rate"); ax[0].legend(fontsize=8)
ax[1].hist(R["oof_train"], bins=30, color=NAVY); ax[1].set(title="Distribution of predicted probabilities", xlabel="Predicted churn probability", ylabel="Customers"); plt.tight_layout(); plt.savefig(FIG/"07_calibration.png", bbox_inches="tight"); plt.show()
print("Chosen:", R["calibration_choice"])'''))
add(M('''**Reading the result.** The logistic regression is **already well calibrated** (expected calibration error about 0.02); Platt scaling does not improve it and isotonic regression adds noise on 400 customers. The raw probabilities are therefore used. This is a result worth stating: calibration was *tested*, not assumed in either direction. A caution on the diagram: it is noisy in the middle because very few customers score between 0.1 and 0.7 (see the histogram), and the model is slightly *under*-confident at the top (customers scored 0.7 to 0.95 churned almost 100% of the time).'''))
add(M('''### 4.6 From probability to decision: the threshold
Instead of the default 0.5, the cut-off comes from the economics. Contacting a customer with churn probability *p* and bill *b* is worth contacting when expected benefit exceeds cost: *p × save rate × 12 × b > 1 × b*, i.e. **p > 1 / (0.30 × 12) = 0.278**. The bill cancels, so the rule is the same for every customer. As a check, the threshold that maximises net benefit on the out-of-fold training predictions is computed empirically.'''))
add(C('''sw = R["sweep_train_oof"]; RES.update(thr_analytic=R["thr_analytic"], thr_empirical=R["thr_empirical"])
fig, ax = plt.subplots(figsize=(9.5, 4.3)); ax.plot(sw.threshold, sw.net_benefit, color=NAVY, lw=2.2); ax.axvline(R["thr_analytic"], color=TEAL, ls="--", label=f"analytic break-even {R['thr_analytic']:.3f}"); ax.axvline(R["thr_empirical"], color=RED, ls=":", label=f"empirical best {R['thr_empirical']:.2f}")
ax.axvline(0.5, color=GREY, ls="-.", label="default 0.5"); ax.axhline(0, color="k", lw=.8); ax.set(title="Net benefit of outreach vs decision threshold (training, out-of-fold)", xlabel="Contact customers with probability >= threshold", ylabel="Annual net benefit (currency units)"); ax.legend()
plt.tight_layout(); plt.savefig(FIG/"08_threshold_economics.png", bbox_inches="tight"); plt.show()
at, em, d5 = [sw.loc[(sw.threshold - t).abs().idxmin()] for t in (R["thr_analytic"], R["thr_empirical"], 0.5)]; print(f"Net benefit on training OOF: analytic {at.net_benefit:,.0f} | empirical {em.net_benefit:,.0f} | threshold 0.5 {d5.net_benefit:,.0f}")
RES["train_oof_benefit"] = {"analytic": float(at.net_benefit), "empirical": float(em.net_benefit), "default_0.5": float(d5.net_benefit)}'''))
add(M('''The curve is **flat over a wide range (roughly 0.1 to 0.8)** because the model's scores are well separated (most customers are near 0 or near 1), so the exact threshold matters little unless it is set very low or very high. The analytic rule (0.278) captures about 87% of the best empirical value; it is used because it is principled, does not overfit 400 customers, and updates automatically if the assumptions change (`src/config.py`).'''))
add(M('''### 4.7 Final evaluation on the locked test set (used once)'''))
add(C('''m, ci = R["test_metrics"], R["test_ci"]; RES["test_metrics"] = py(m); RES["test_ci"] = py(ci)
display(pd.Series({k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()}, name="test").to_frame().T)
print(f"ROC-AUC {m['roc_auc']:.3f} (95% bootstrap interval {ci['roc_auc'][0]:.3f} to {ci['roc_auc'][1]:.3f}) | PR-AUC {m['pr_auc']:.3f} ({ci['pr_auc'][0]:.3f} to {ci['pr_auc'][1]:.3f}) | only {R['test_churners']} churners in the test set")
y_te, p_te = R["test_y"], R["test_probs"]; fig, ax = plt.subplots(1, 3, figsize=(16, 4.3)); fpr, tpr, _ = roc_curve(y_te, p_te); ax[0].plot(fpr, tpr, color=NAVY, lw=2.5, label=f"AUC {m['roc_auc']:.3f}"); ax[0].plot([0, 1], [0, 1], "k--"); ax[0].set(title="ROC curve (test)", xlabel="False-positive rate", ylabel="True-positive rate"); ax[0].legend()
pr, rc, _ = precision_recall_curve(y_te, p_te); ax[1].plot(rc, pr, color=TEAL, lw=2.5, label=f"PR-AUC {m['pr_auc']:.3f}"); ax[1].axhline(y_te.mean(), color="k", ls="--", label="base rate"); ax[1].set(title="Precision-recall curve (test)", xlabel="Recall", ylabel="Precision"); ax[1].legend()
sns.heatmap(confusion_matrix(y_te, p_te >= R["thr_analytic"]), annot=True, fmt="d", cmap="Blues", cbar=False, xticklabels=["Stay", "Churn"], yticklabels=["Stay", "Churn"], ax=ax[2]); ax[2].set(title=f"Confusion matrix (threshold {R['thr_analytic']:.3f})", xlabel="Predicted", ylabel="Actual")
plt.tight_layout(); plt.savefig(FIG/"09_test_evaluation.png", bbox_inches="tight"); plt.show()
econ = R["test_economics"]; display(econ.round(1)); RES["test_economics"] = py(econ.round(2))'''))
add(M('''**Reading the result.** On unseen customers the model separates churners from stayers almost perfectly (ROC-AUC about 0.99) and the outreach rule earns a clear net benefit, while contacting everyone **loses money**. With only 11 test churners, the confidence intervals are wide (shown above): the headline numbers are encouraging but should be re-confirmed on a larger sample.'''))
add(M('''### 4.7b How sensitive is the business case to the assumptions?
The 30% save rate is the biggest unknown. To use as much data as possible *honestly*, the out-of-fold predictions for the 400 training customers are pooled with the held-out predictions for the 100 test customers: every one of the 500 customers is scored by a model that never saw them.'''))
add(C('''p_all = np.concatenate([R["oof_train"], R["test_probs"]]); y_all = np.concatenate([train.Churn.to_numpy(), R["test_y"]]); m_all = np.concatenate([train.MonthlyCharges.to_numpy(), test.MonthlyCharges.to_numpy()]); thr = R["thr_analytic"]
rows = []
for sr in [0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50]:
    a = campaign_outcome(y_all, p_all, m_all, thr, save_rate=sr); b = campaign_outcome(y_all, np.ones(len(y_all)), m_all, 0.5, save_rate=sr)
    rows.append({"true_save_rate": sr, "model_contacted": a["contacted"], "model_cost": a["cost"], "model_revenue_saved": a["revenue_saved"], "model_net_benefit": a["net_benefit"], "model_roi": a["roi"], "contact_all_net_benefit": b["net_benefit"]})
sens = pd.DataFrame(rows); display(sens.round(2))
grid = np.linspace(0.01, 0.6, 600); nb = [campaign_outcome(y_all, p_all, m_all, thr, save_rate=g)["net_benefit"] for g in grid]; be = float(grid[int(np.argmax(np.array(nb) > 0))]); print(f"Break-even save rate at the deployed threshold: about {be:.1%}")
pooled = campaign_outcome(y_all, p_all, m_all, thr); RES.update(sensitivity=py(sens.round(3)), break_even_save_rate=be, pooled_outcome=py(pooled), pooled_n=len(y_all), pooled_churners=int(y_all.sum()), pooled_roc_auc=float(__import__("sklearn.metrics", fromlist=["roc_auc_score"]).roc_auc_score(y_all, p_all)))
print("Pooled honest predictions (500 customers):", {k: round(v, 3) for k, v in pooled.items()})
fig, ax = plt.subplots(figsize=(8.5, 4)); ax.plot(sens.true_save_rate*100, sens.model_net_benefit, "o-", color=TEAL, label="Contact customers with p >= 0.278"); ax.plot(sens.true_save_rate*100, sens.contact_all_net_benefit, "o-", color=GREY, label="Contact everyone"); ax.axhline(0, color="k", lw=.8)
ax.set(title="Annual net benefit vs the true save rate (500 customers)", xlabel="True save rate (%)", ylabel="Net benefit (currency units)"); ax.legend(); plt.tight_layout(); plt.savefig(FIG/"13_save_rate_sensitivity.png", bbox_inches="tight"); plt.show()'''))
add(M('''**Reading the result.** The programme is profitable at the deployed threshold as long as the true save rate exceeds roughly the break-even value printed above; it would take a very poor retention offer to make targeted outreach lose money, whereas contacting everyone loses money at every save rate tested (even at 50%). The break-even figure is the number the pilot must beat.'''))
add(M('''### 4.8 Understanding the model'''))
add(C('''bundle = joblib.load(MODEL_PATH); deployed = bundle["model"]; coefs = pd.Series(deployed.named_steps["model"].coef_[0], index=FEATURE_COLUMNS).sort_values()
fig, ax = plt.subplots(1, 2, figsize=(15, 5)); ax[0].barh(coefs.index, coefs.values, color=[RED if v > 0 else TEAL for v in coefs.values]); ax[0].axvline(0, color="k", lw=.8); ax[0].set(title="Logistic regression coefficients (per standard deviation)", xlabel="Effect on log-odds of churn (red raises risk)")
sg = R["subgroups"]; sg_plot = sg.copy(); sg_plot["label"] = sg_plot.group + ": " + sg_plot.value; ax[1].barh(sg_plot.label, sg_plot.recall.fillna(0), color=[RED if r < 0.5 else NAVY for r in sg_plot.recall.fillna(0)]); ax[1].axvline(0.5, color="k", ls=":"); ax[1].set(title="Recall by customer group (out-of-fold, training data)", xlabel="Share of churners caught")
plt.tight_layout(); plt.savefig(FIG/"10_coefficients_subgroups.png", bbox_inches="tight"); plt.show()
RES["coefficients"] = py(coefs.round(4)); RES["subgroups"] = py(sg.round(4)); display(sg.round(3))'''))
add(M('''**Reading the result.** Tenure and the first-year indicators dominate. **Responsible-use check:** the model performs similarly for senior and non-senior customers and across payment methods, but its **recall on one-year contracts is only 0.2** (it catches 1 of 5 churners), and 0.75 on two-year contracts, while it catches every month-to-month churner. Churn among contracted customers is rarer and depends on factors the model barely sees (for example a high bill inside the first year), so the weekly list will under-serve that group. This is stated as a limitation and as a next step (more data on contracted churn, additional features) rather than hidden behind the overall recall.'''))
add(C('''ab = R["ablation"]; RES["ablation"] = py(ab); print(f"Without any tenure-based feature: CV ROC-AUC {ab['without_tenure_roc_auc']:.3f} (vs {ab['with_tenure_roc_auc']:.3f}), CV PR-AUC {ab['without_tenure_pr_auc']:.3f} (vs {ab['with_tenure_pr_auc']:.3f})")
print("-> the model is overwhelmingly a 'how new is the customer' detector; other fields add little.")'''))

# ---------------- Phase 5
add(M('## Phase 5 · Deployment preparation'))
add(M('''### 5.1 Architecture
The model is exported with its decision threshold, a background sample (for risk drivers) and metadata as one `joblib` bundle. A Flask service loads it and offers a JSON API and a single-page web frontend; `src/predict.py` is shared by the notebook, the tests and the API so there is exactly one scoring code path.'''))
add(C('''def diagram():
    fig, ax = plt.subplots(figsize=(15, 4.4)); ax.axis("off"); ax.set_xlim(0, 15); ax.set_ylim(0, 4.4)
    def box(x, y, w, h, t, b, c):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", fc=c, ec="none")); ax.text(x+w/2, y+h-0.25, t, ha="center", va="top", fontsize=10, fontweight="bold", color="white"); ax.text(x+w/2, y+h-0.7, b, ha="center", va="top", fontsize=8.2, color="white", linespacing=1.35)
    box(0.1, 1.5, 2.0, 2.3, "Data", "customer_churn.csv\\nvalidated schema\\n(src/data.py)", GREY); box(2.8, 1.5, 2.1, 2.3, "Features + model", "ChurnFeatures\\n+ scaler\\n+ logistic regression\\n(src/)", NAVY)
    box(5.6, 1.5, 2.1, 2.3, "Model bundle", "churn_model.joblib\\nthreshold 0.278\\nmodel card (JSON)", TEAL); box(8.4, 1.5, 2.4, 2.3, "Flask service", "/api/predict\\n/api/predict_batch\\n/api/score_csv\\n/health, /api/model", AMBER)
    box(11.5, 2.55, 3.4, 1.3, "Web frontend", "single customer form + CSV batch", RED); box(11.5, 0.9, 3.4, 1.3, "Other systems", "CRM / scheduled jobs call the JSON API", RED)
    for x0, x1 in [(2.1, 2.8), (4.9, 5.6), (7.7, 8.4)]: ax.annotate("", xy=(x1, 2.65), xytext=(x0, 2.65), arrowprops=dict(arrowstyle="-|>", lw=2.4, color="#333", mutation_scale=20))
    for y in (3.2, 1.55): ax.annotate("", xy=(11.5, y), xytext=(10.8, 2.65), arrowprops=dict(arrowstyle="-|>", lw=2.4, color="#333", mutation_scale=20))
    ax.text(7.5, 0.35, "Monitoring: PSI drift report (src/monitoring.py)  |  Tests: 19 pytest cases  |  Container: deployment/Dockerfile", ha="center", fontsize=9.5, color="#333", style="italic")
    plt.tight_layout(); plt.savefig(FIG/"11_architecture.png", bbox_inches="tight"); plt.show()
diagram()'''))
add(M('''### 5.2 API contract and a worked example'''))
add(C('''from deployment.app import create_app, schema
sch = pd.DataFrame(schema()); display(sch); RES["api_schema"] = py(sch.fillna("").to_dict("records"))
scorer = ChurnScorer.load(); info = scorer.info(); print(json.dumps({k: info[k] for k in ["model_name", "version", "algorithm", "calibration", "trained_at", "decision_threshold"]}, indent=2))
ex = [{"CustomerID": "A", "Tenure": 4, "MonthlyCharges": 120, "Contract": "Month-to-month", "PaymentMethod": "Electronic Check", "PaperlessBilling": "Yes", "SeniorCitizen": 0},
      {"CustomerID": "B", "Tenure": 30, "MonthlyCharges": 95, "Contract": "One year", "PaymentMethod": "Credit Card", "PaperlessBilling": "Yes", "SeniorCitizen": 1},
      {"CustomerID": "C", "Tenure": 48, "MonthlyCharges": 70, "Contract": "Two year", "PaymentMethod": "Bank Transfer", "PaperlessBilling": "No", "SeniorCitizen": 0}]
out = scorer.score(ex); RES["example_scores"] = py(out)
print(json.dumps(out[0], indent=2)); display(pd.DataFrame([{k: v for k, v in o.items() if k in ("customer_id", "churn_probability", "risk_tier", "contact", "expected_net_benefit_if_contacted")} for o in out]))'''))
add(C('''# End-to-end test through the HTTP layer (Flask test client), including an invalid request
client = create_app().test_client(); r1 = client.post("/api/predict", json=ex[0]); r2 = client.post("/api/predict", json={**ex[0], "Contract": "Weekly", "Tenure": -4}); r3 = client.get("/health")
print("POST /api/predict ->", r1.status_code, r1.get_json()["risk_tier"], "| invalid input ->", r2.status_code, r2.get_json()["details"], "| GET /health ->", r3.status_code)
res = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], capture_output=True, text=True, cwd=ROOT); print("pytest:", res.stdout.strip().splitlines()[-1]); RES["pytest_summary"] = res.stdout.strip().splitlines()[-1]'''))
add(M('''The service was also run as a real server (Flask and gunicorn) and exercised with `curl`: see `deployment/demo_output_flask.txt` and `deployment/demo_output_gunicorn.txt` (median latency about 22 ms per prediction).'''))
add(M('''### 5.3 Monitoring: is the model still looking at the same kind of customers?
Deployed models degrade when incoming data drifts away from the training data. The **Population Stability Index (PSI)** compares the distribution of each input between training data and new data (rule of thumb: below 0.10 stable, 0.10 to 0.25 watch, above 0.25 act). Two checks: the held-out test customers (same source, so any alert is sampling noise) and a simulated scenario in which bills rise 25% and the customer base becomes much newer. With only 100 test customers PSI is noisy (it can read 0.1 to 0.15 on identical data), so in production compare at least a few hundred recent customers.'''))
add(C('''ref = train[INPUT_COLUMNS]; same = drift_report(ref, test[INPUT_COLUMNS]); rng = np.random.default_rng(SEED)
shift = test[INPUT_COLUMNS].copy(); shift["MonthlyCharges"] = (shift.MonthlyCharges*1.25).round(); shift["Tenure"] = (shift.Tenure*0.5).round().astype(int)
shift2 = pd.concat([shift, shift.sample(80, replace=True, random_state=SEED).assign(Contract="Month-to-month")], ignore_index=True)
drift = drift_report(ref, shift2); out = same.merge(drift, on="feature", suffixes=("_test", "_simulated_shift")); display(out.round(3)); RES["drift"] = py(out.round(4))
fig, ax = plt.subplots(figsize=(9, 3.8)); w = .38; x = np.arange(len(out)); ax.bar(x-w/2, out.psi_test, w, color=TEAL, label="Held-out test data"); ax.bar(x+w/2, out.psi_simulated_shift, w, color=RED, label="Simulated shift")
ax.axhline(0.10, color=AMBER, ls="--", label="watch (0.10)"); ax.axhline(0.25, color="k", ls="--", label="act (0.25)"); ax.set_xticks(x); ax.set_xticklabels(out.feature, rotation=15); ax.set(title="Population Stability Index by input feature", ylabel="PSI"); ax.legend(fontsize=8)
plt.tight_layout(); plt.savefig(FIG/"12_drift_psi.png", bbox_inches="tight"); plt.show()'''))
add(M('''### 5.4 Retraining and operations checklist
1. **Weekly:** score all active customers; store scores with a timestamp.
2. **Monthly:** drift report (PSI); compare predicted churn rate with realised churn for customers scored 3 months earlier.
3. **Quarterly (or on an ALERT):** retrain on new labelled data, re-run `python -m src.train`, review the model card, redeploy.
4. **Always:** keep the control group from the pilot so the true save rate can be measured and the economic assumptions updated.'''))

# ---------------- Phase 6
add(M('## Phase 6 · Documentation and presentation'))
add(C('''(ROOT/"reports"/"results.json").write_text(json.dumps(py(RES), indent=2))
print("results saved ->", "reports/results.json"); print("Next: python src/build_docs.py (report PDF + markdown), node src/build_presentation.js (slides)")'''))
add(M('''## Summary
- **Problem:** rank customers by churn risk and decide who to contact, with a measurable business case.
- **Data:** 500 customers validated against a schema; `TotalCharges` found unreliable and excluded; other provided files profiled and set aside for good reasons.
- **Model:** simple logistic regression (statistically tied with forests), tuned, found well calibrated, thresholded by economics (p > 0.278).
- **Test set:** ROC-AUC 0.99, PR-AUC 0.95; targeted outreach earns a positive net benefit while contacting everyone loses money.
- **Honest limits:** 53 churners; tenure does almost all the work; weak recall for one-year contracts; data looks synthetic; save-rate is an assumption.
- **Deployed:** Flask API + web frontend + CSV batch scoring + drift monitoring + 19 tests + Dockerfile.'''))

nb = nbf.v4.new_notebook(); nb.cells = cells; nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nbf.write(nb, "capstone_project.ipynb"); print("ok")
