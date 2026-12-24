import nbformat as nbf
M = lambda t: nbf.v4.new_markdown_cell(t); C = lambda t: nbf.v4.new_code_cell(t)
cells = []; add = cells.append

add(M('''# Customer Segmentation and Prediction
**Cluster customers into segments, build a churn-prediction model for each segment, tune and evaluate the models, and turn the results into business recommendations.**

| Day | Topic | Section |
|---|---|---|
| 1 | K-Means clustering and the elbow method | §1 |
| 2 | Hierarchical clustering and DBSCAN, compared | §2 |
| 3 | Segment analysis, profiles and names | §3 |
| 4 | Decision trees and Random Forests for each segment | §4 |
| 5 | Evaluation: accuracy, precision, recall, F1, ROC-AUC | §5 |
| 6 | Hyperparameter tuning with Grid Search; over/underfitting | §6 |
| 7 | Feature importance, segment strategies and business impact | §7 |

Helper code lives in `src/segmentation.py`. Slow computations (nested cross-validation, grid searches) are cached in `cache/`; delete that folder to recompute everything (about 20 minutes on one CPU).'''))
add(C('''import warnings; warnings.filterwarnings("ignore")
import sys, json, pathlib, pickle, joblib
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from scipy import stats
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
ROOT = pathlib.Path.cwd(); sys.path.insert(0, str(ROOT/"src"))
from segmentation import *
from run_nested_cv import load_inputs, ensure_cache, N_REPEATS, N_SPLITS
from sklearn.cluster import KMeans, AgglomerativeClustering, DBSCAN
from sklearn.decomposition import PCA
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, silhouette_samples, davies_bouldin_score, calinski_harabasz_score, adjusted_rand_score, roc_auc_score, confusion_matrix
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree
from statsmodels.stats.proportion import proportion_confint

FIG = ROOT/"figures"; FIG.mkdir(exist_ok=True); (ROOT/"reports").mkdir(exist_ok=True); (ROOT/"models").mkdir(exist_ok=True)
sns.set_theme(style="whitegrid"); plt.rcParams.update({"figure.dpi": 110, "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False})
NAVY, TEAL, RED, AMBER, GREY, PURPLE = "#1F3A5F", "#2A9D8F", "#E4572E", "#F4A261", "#8D99AE", "#7B5EA7"
SEG_COL = [NAVY, TEAL, AMBER, RED]
RES = {}
def py(o):
    if isinstance(o, dict): return {str(k): py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [py(v) for v in o]
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    if isinstance(o, np.ndarray): return py(o.tolist())
    if isinstance(o, pd.DataFrame): return py(o.to_dict("records"))
    if isinstance(o, pd.Series): return py(o.to_dict())
    return o'''))

# ---------------- Day 1
add(M('## Day 1 · Clustering basics: K-Means and the elbow method'))
add(C('''df, X, y, seg0 = load_inputs()           # data, model features, churn flag, K-Means(4) labels (same seed as below)
print(df.shape); display(df.head())
RES.update(n_rows=len(df), n_churned=int(y.sum()), churn_rate=float(y.mean()), missing=int(df.isna().sum().sum()), duplicates=int(df.duplicated().sum()))
df.describe().round(1).T'''))
add(M('''### Choosing what to cluster on
Clustering groups customers by similarity, so the choice of input columns decides what the segments mean. Two columns are deliberately **not** used:

- **Tenure.** Every churner in this data has tenure of 11 months or less. If tenure drives the clusters, one cluster collects *all* churners and the others have none, which makes per-segment churn models impossible. The check below demonstrates this.
- **TotalCharges.** It does not reconcile with tenure × monthly charge (an issue found in the earlier analyses), so it would add noise.

Segments are therefore built from the **customer profile** (monthly spend, seniority, billing and payment channel). Tenure and contract then act as *predictors* inside each segment.'''))
add(C('''# Demonstration: what happens if tenure is included in the clustering?
Zt = StandardScaler().fit_transform(df[["Tenure", "MonthlyCharges"]]); lt = KMeans(3, n_init=20, random_state=SEED).fit(Zt).labels_
tdemo = pd.DataFrame({"customers": pd.Series(lt).value_counts().sort_index(), "churners": pd.Series(y.values).groupby(lt).sum(), "mean_tenure": df.Tenure.groupby(lt).mean().round(1)}); tdemo["churn_rate"] = (tdemo.churners/tdemo.customers).round(3)
display(tdemo); RES["tenure_demo"] = py(tdemo.reset_index().to_dict("records"))
print("-> one cluster holds all", int(tdemo.churners.max()), "churners; the other clusters have", int((tdemo.churners == 0).sum()), "clusters with zero churners, so no churn model could be trained for them.")'''))
add(C('''Z, Zcols = cluster_matrix(df); print("Clustering features:", Zcols)
sel = cached("cluster_selection", lambda: job_cluster_selection(Z, y)); display(sel.round(3))
fig, ax = plt.subplots(1, 4, figsize=(17, 3.9)); ks = sel.k
ax[0].plot(ks, sel.inertia, "o-", color=NAVY); ax[0].set(title="Elbow: inertia vs k", xlabel="k", ylabel="Within-cluster sum of squares")
ax[1].plot(ks, sel.silhouette, "o-", color=TEAL); ax[1].set(title="Silhouette (higher is better)", xlabel="k")
ax[2].plot(ks, sel.davies_bouldin, "o-", color=AMBER); ax[2].set(title="Davies-Bouldin (lower is better)", xlabel="k")
ax[3].plot(ks, sel.stability_ARI, "o-", color=RED); ax[3].axhline(0.8, color="k", ls="--", lw=1); ax[3].set(title="Stability: bootstrap ARI (>= 0.8 is stable)", xlabel="k", ylim=(0.6, 1.02))
plt.tight_layout(); plt.savefig(FIG/"01_k_selection.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Selection rule (stated before looking at models): at least 3 segments, stable under resampling (ARI >= 0.8), and at least 10 churners in every segment
# so that a model can be trained and tested inside each one. Among the k that pass, take the most granular.
ok = sel[(sel.k >= 3) & (sel.stability_ARI >= 0.8) & (sel.min_churners >= 10)]; K = int(ok.k.max())
print("k values passing all three rules:", ok.k.tolist(), "-> chosen k =", K); RES.update(k_selection=py(sel.round(4)), K=K)
km = KMeans(K, n_init=20, random_state=SEED).fit(Z); labels = km.labels_; assert (labels == seg0.values).all()
sil = silhouette_samples(Z, labels); RES["kmeans"] = {"silhouette": float(sil.mean()), "davies_bouldin": float(davies_bouldin_score(Z, labels)), "calinski_harabasz": float(calinski_harabasz_score(Z, labels))}
print({k: round(v, 3) for k, v in RES["kmeans"].items()})'''))
add(C('''fig, ax = plt.subplots(1, 2, figsize=(13, 4.6)); P2 = PCA(2, random_state=SEED).fit(Z); XY = P2.transform(Z); rng = np.random.default_rng(SEED)
for c in range(K): m = labels == c; ax[0].scatter(XY[m, 0]+rng.normal(0, .06, m.sum()), XY[m, 1]+rng.normal(0, .06, m.sum()), s=16, alpha=.7, color=SEG_COL[c], label=f"cluster {c} (n={m.sum()})")
ax[0].set(title=f"K-Means (k={K}) projected to 2 PCA axes (jittered)", xlabel=f"PC1 ({P2.explained_variance_ratio_[0]:.0%})", ylabel=f"PC2 ({P2.explained_variance_ratio_[1]:.0%})"); ax[0].legend(fontsize=8)
y0 = 0
for c in range(K):
    v = np.sort(sil[labels == c]); ax[1].fill_betweenx(np.arange(y0, y0+len(v)), 0, v, color=SEG_COL[c]); ax[1].text(-0.08, y0+len(v)/2, str(c), fontweight="bold"); y0 += len(v)+8
ax[1].axvline(sil.mean(), color="k", ls="--"); ax[1].set(title=f"Silhouette per customer (mean {sil.mean():.2f})", xlabel="Silhouette coefficient", yticks=[])
plt.tight_layout(); plt.savefig(FIG/"02_kmeans_pca_silhouette.png", bbox_inches="tight"); plt.show()'''))
add(M('''**Reading the result.** The elbow is gentle (no sharp bend), and silhouette scores are modest (about 0.3 to 0.5), which signals that **this customer base has no strong natural clusters**: spend and age are spread evenly, so K-Means mostly splits customers along the billing and payment columns. The k = 4 solution is stable under resampling (ARI about 0.85) and leaves at least 10 churners in every segment. The segments are best read as *practical groupings*, not as hidden customer types.'''))

# ---------------- Day 2
add(M('## Day 2 · Advanced clustering: hierarchical and DBSCAN'))
add(C('''# --- Hierarchical (agglomerative) clustering: compare linkage rules at k = 4
link_rows = []
for lk in ["ward", "complete", "average", "single"]:
    l = AgglomerativeClustering(K, linkage=lk).fit_predict(Z); link_rows.append({"linkage": lk, "silhouette": silhouette_score(Z, l), "ARI_vs_KMeans": adjusted_rand_score(labels, l), "smallest_cluster": int(np.bincount(l).min()), "sizes": np.bincount(l).tolist()})
link_tbl = pd.DataFrame(link_rows); display(link_tbl.round(3)); RES["linkage_table"] = py(link_tbl.round(4))
hier = AgglomerativeClustering(K, linkage="ward").fit_predict(Z)
fig, ax = plt.subplots(1, 2, figsize=(14, 4.4)); Lk = linkage(Z, "ward"); dendrogram(Lk, truncate_mode="lastp", p=24, ax=ax[0], color_threshold=Lk[-(K-1), 2], no_labels=True); ax[0].set(title="Ward dendrogram (last 24 merges)", ylabel="Merge distance")
ct = pd.crosstab(pd.Series(labels, name="K-Means"), pd.Series(hier, name="Hierarchical (Ward)")); sns.heatmap(ct, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax[1]); ax[1].set_title("K-Means vs Ward: customers in common")
plt.tight_layout(); plt.savefig(FIG/"03_hierarchical.png", bbox_inches="tight"); plt.show()'''))
add(C('''# --- DBSCAN: density-based clustering. First choose eps from the k-distance plot, then scan a parameter grid.
nn = NearestNeighbors(n_neighbors=5).fit(Z); kd = np.sort(nn.kneighbors(Z)[0][:, -1])
rows = []
for eps in [0.8, 1.0, 1.5, 2.0, 2.5, 3.0]:
    for ms in [5, 10, 20]:
        l = DBSCAN(eps=eps, min_samples=ms).fit(Z).labels_; nc = len(set(l)) - (1 if -1 in l else 0); noise = float((l == -1).mean()); core = l != -1
        rows.append({"eps": eps, "min_samples": ms, "clusters": nc, "noise_pct": noise, "silhouette": silhouette_score(Z[core], l[core]) if nc >= 2 and core.sum() > nc else np.nan})
db_tbl = pd.DataFrame(rows); RES["dbscan_grid"] = py(db_tbl.round(4)); display(db_tbl.pivot(index="eps", columns="min_samples", values="clusters").rename_axis(columns="min_samples: number of clusters"))
usable = db_tbl[(db_tbl.clusters.between(3, 8)) & (db_tbl.noise_pct <= 0.30)]; print("Settings giving 3 to 8 clusters with <= 30% noise:", len(usable))
fig, ax = plt.subplots(1, 2, figsize=(13, 3.9)); ax[0].plot(kd, color=NAVY); ax[0].set(title="k-distance plot (k = 5)", xlabel="Customers sorted by distance", ylabel="Distance to 5th neighbour")
piv = db_tbl.pivot(index="eps", columns="min_samples", values="noise_pct")*100; sns.heatmap(piv, annot=True, fmt=".0f", cmap="Reds", ax=ax[1], cbar_kws={"label": "% noise"}); ax[1].set_title("DBSCAN: % of customers labelled noise")
plt.tight_layout(); plt.savefig(FIG/"04_dbscan.png", bbox_inches="tight"); plt.show()
best_db = db_tbl[db_tbl.clusters >= 2].sort_values("silhouette", ascending=False).iloc[0]; db_labels = DBSCAN(eps=best_db.eps, min_samples=int(best_db.min_samples)).fit(Z).labels_
print("Highest-silhouette DBSCAN setting:", dict(best_db.round(3)))'''))
add(C('''core = db_labels != -1
def summarize(name, l, noise_ok=True):
    m = l != -1; nc = len(set(l[m])); sizes = np.bincount(l[m]) if nc else [0]
    return {"Algorithm": name, "clusters": nc, "noise_pct": float((~m).mean()), "silhouette": silhouette_score(Z[m], l[m]) if nc >= 2 else np.nan, "davies_bouldin": davies_bouldin_score(Z[m], l[m]) if nc >= 2 else np.nan,
            "calinski_harabasz": calinski_harabasz_score(Z[m], l[m]) if nc >= 2 else np.nan, "ARI_vs_KMeans": adjusted_rand_score(labels[m], l[m]) if nc >= 2 else np.nan, "smallest_cluster": int(min(sizes)),
            "min_churners": int(pd.Series(y.values[m]).groupby(l[m]).sum().min()) if nc else 0}
comp = pd.DataFrame([summarize(f"K-Means (k={K})", labels), summarize(f"Hierarchical, Ward (k={K})", hier), summarize(f"DBSCAN (eps={best_db.eps}, min_samples={int(best_db.min_samples)})", db_labels)]); display(comp.round(3))
RES["algorithm_comparison"] = py(comp.round(4)); RES["dbscan_best"] = py(best_db.round(4)); RES["dbscan_usable_settings"] = int(len(usable))
d_ari = adjusted_rand_score(labels, hier); RES["kmeans_vs_ward_ari"] = float(d_ari)'''))
add(M('''**Comparison.** *Ward hierarchical* clustering **reproduces the K-Means partition exactly** (ARI = 1.0, identical silhouette), a useful robustness check; the other linkage rules (complete, average, single) agree only partly (ARI about 0.7). *DBSCAN* is a poor fit: the inputs are mostly 0/1 columns, so customers pile up on identical points. The settings that give a sensible number of clusters with no noise (eps = 2.5) just recover the six distinct payment × paperless combinations, while the highest-silhouette setting labels about a quarter of customers as noise and creates clusters containing as few as one churner. **K-Means is used** because it gives a clean partition with no noise points, is stable under resampling, and is the easiest to explain (Ward gives the same answer).'''))

# ---------------- Day 3
add(M('## Day 3 · Segment analysis, profiles and names'))
add(C('''names = name_segments(df, labels); df["Segment_ID"] = labels; df["Segment"] = df.Segment_ID.map(names); seg = pd.Series(labels, index=df.index)
order = df.groupby("Segment").size().sort_values(ascending=False).index.tolist()
prof = df.groupby("Segment").apply(lambda g: pd.Series({
    "Customers": len(g), "Share_%": len(g)/len(df)*100, "Avg_monthly_charge": g.MonthlyCharges.mean(), "Avg_tenure_months": g.Tenure.mean(), "Senior_%": g.SeniorCitizen.mean()*100,
    "Paperless_%": (g.PaperlessBilling == "Yes").mean()*100, "Bank_transfer_%": (g.PaymentMethod == "Bank Transfer").mean()*100, "Credit_card_%": (g.PaymentMethod == "Credit Card").mean()*100, "Electronic_check_%": (g.PaymentMethod == "Electronic Check").mean()*100,
    "Month_to_month_%": (g.Contract == "Month-to-month").mean()*100, "One_year_%": (g.Contract == "One year").mean()*100, "Two_year_%": (g.Contract == "Two year").mean()*100,
    "Churners": int(g.Churn.sum()), "Churn_rate_%": g.Churn.mean()*100, "MRR": g.MonthlyCharges.sum(), "Churned_MRR": g.MonthlyCharges[g.Churn == 1].sum()})).loc[order]
prof["MRR_share_%"] = prof.MRR/prof.MRR.sum()*100; prof["Churned_MRR_share_%"] = prof.Churned_MRR/prof.Churned_MRR.sum()*100
display(prof.round(1)); RES["profiles"] = py(prof.round(3).reset_index()); RES["segment_names"] = {int(k): v for k, v in names.items()}'''))
add(C('''# Do the segments really differ?  (spend, tenure: ANOVA;  churn: chi-square)
anova = {c: stats.f_oneway(*[g[c].values for _, g in df.groupby("Segment")]) for c in ["MonthlyCharges", "Tenure"]}
chi = stats.chi2_contingency(pd.crosstab(df.Segment, df.Churn)); chi_s = stats.chi2_contingency(pd.crosstab(df.Segment, df.SeniorCitizen))
tests = {"Monthly charge differs by segment (ANOVA p)": anova["MonthlyCharges"].pvalue, "Tenure differs by segment (ANOVA p)": anova["Tenure"].pvalue, "Senior share differs by segment (chi-square p)": chi_s[1], "Churn rate differs by segment (chi-square p)": chi[1]}
RES["segment_tests"] = py(tests); display(pd.Series(tests, name="p-value").round(4).to_frame())'''))
add(C('''fig, ax = plt.subplots(1, 3, figsize=(17, 4.6)); col = {n: SEG_COL[i] for i, n in enumerate(order)}
ax[0].barh(order[::-1], prof["Share_%"][::-1], color=[col[o] for o in order[::-1]])
for i, o in enumerate(order[::-1]): ax[0].text(prof.loc[o, "Share_%"]+.5, i, f"{prof.loc[o, 'Share_%']:.0f}% ({int(prof.loc[o, 'Customers'])})", va="center", fontweight="bold")
ax[0].set(title="Segment size (% of customers)", xlim=(0, 45))
ci = {o: proportion_confint(int(prof.loc[o, "Churners"]), int(prof.loc[o, "Customers"]), method="wilson") for o in order}
ax[1].bar(range(K), prof["Churn_rate_%"], color=[col[o] for o in order], yerr=[[prof.loc[o, "Churn_rate_%"]-ci[o][0]*100 for o in order], [ci[o][1]*100-prof.loc[o, "Churn_rate_%"] for o in order]], capsize=5)
ax[1].axhline(y.mean()*100, color="k", ls="--", label=f"overall {y.mean():.1%}"); ax[1].set_xticks(range(K)); ax[1].set_xticklabels([o.replace(" ", "\\n") for o in order], fontsize=8); ax[1].set(title="Churn rate with 95% interval", ylabel="%"); ax[1].legend()
feat_cols = ["Avg_monthly_charge", "Senior_%", "Paperless_%", "Bank_transfer_%", "Credit_card_%", "Electronic_check_%", "Avg_tenure_months", "Month_to_month_%", "Churn_rate_%"]
zs = (prof[feat_cols]-prof[feat_cols].mean())/prof[feat_cols].std(ddof=0); sns.heatmap(zs.T, annot=prof[feat_cols].T.round(0), fmt=".0f", cmap="RdBu_r", center=0, cbar=False, ax=ax[2]); ax[2].set(title="Segment profile (colour = vs average, label = value)", xlabel="", ylabel=""); ax[2].set_xticklabels([o.replace(" ", "\\n") for o in order], fontsize=8)
plt.tight_layout(); plt.savefig(FIG/"05_segment_profiles.png", bbox_inches="tight"); plt.show()
RES["churn_ci"] = py({o: [ci[o][0], ci[o][1]] for o in order})'''))
add(M('''### Customer profiles
| Segment | Who they are |
|---|---|
| **Bank-Transfer Regulars** | Pay by bank transfer; about half use paperless billing. Lowest churn of the four. |
| **Electronic-Check Payers** | Pay manually by electronic cheque; the largest segment and the highest monthly bills. |
| **Paper-Billed Card Users** | Pay by credit card but still receive paper bills; the second-smallest segment. |
| **Digital Card Users** | Pay by credit card with paperless billing; the smallest segment and the highest churn rate. |

**Important:** the segments differ in *how they pay and receive bills*; they do **not** differ in monthly spend, age mix or tenure (all p-values above 0.05), and the differences in churn rate between segments are **not statistically significant**. The segment-specific story therefore has to come from the models and the delivery channel, not from claims that one segment is inherently riskier.'''))

# ---------------- Day 4
add(M('## Day 4 · Prediction models for each segment'))
add(M('''**Target:** `Churn`. **Predictors:** tenure, monthly charges, seniority, contract type, payment method and paperless billing (`TotalCharges` is excluded as unreliable). Models: a depth-3 **decision tree** (readable rules) and a **Random Forest** (an ensemble of decision trees trained on bootstrap samples with random feature subsets, which reduces the overfitting of a single tree).'''))
add(C('''print("Model features:", list(X.columns)); print("Model target: churn,", int(y.sum()), "churners of", len(y))
seg_sizes = pd.DataFrame({"customers": seg.map(names).value_counts(), "churners": y.groupby(seg.map(names)).sum()}).loc[order]; seg_sizes["churners_per_feature"] = (seg_sizes.churners/X.shape[1]).round(1); display(seg_sizes)
rules, trees = {}, {}
for s in range(K):
    m = (seg == s).values; t = DecisionTreeClassifier(max_depth=3, min_samples_leaf=3, class_weight="balanced", random_state=SEED).fit(X[m], y[m]); trees[s] = t; rules[names[s]] = export_text(t, feature_names=list(X.columns), max_depth=3)
    print(f"\\n=== {names[s]} (n={m.sum()}, churners={int(y[m].sum())}) ===\\n{rules[names[s]]}")
RES["tree_rules"] = rules; RES["seg_sizes"] = py(seg_sizes.reset_index())'''))
add(C('''fig, ax = plt.subplots(2, 2, figsize=(17, 8.5))
for a, s in zip(ax.ravel(), range(K)):
    plot_tree(trees[s], feature_names=list(X.columns), class_names=["Stay", "Churn"], filled=True, rounded=True, fontsize=7, impurity=False, ax=a); a.set_title(names[s])
plt.tight_layout(); plt.savefig(FIG/"06_segment_decision_trees.png", bbox_inches="tight"); plt.show()'''))
add(M('''Every segment tree splits first on **tenure** (around 11 to 12 months), then on contract type or monthly charge. That already hints at the main finding of Day 7: the *drivers* of churn are the same in every segment.'''))

# ---------------- Day 5
add(M('## Day 5 · Model evaluation'))
add(M('''To judge models fairly with so few churners, every model is scored on **out-of-fold predictions**: 5-fold cross-validation, stratified on segment × churn, repeated 3 times (15 outer folds). In each fold the model never sees the customers it predicts. Five variants are compared on the same folds:

1. **Global RF (default)**: one Random Forest for all customers, the benchmark for "do we need segments at all?"
2. **Segment RF (default)**: a separate Random Forest per segment
3. **Segment Decision Tree (depth 3)**: a separate, simple tree per segment
4. **Segment RF (tuned)**: per-segment Random Forests tuned with Grid Search *inside* each fold (nested cross-validation, Day 6)
5. **Global RF (tuned)**: the global forest tuned the same way

Metrics use the default 0.5 probability threshold with class-balanced forests; ROC-AUC and average precision do not depend on the threshold.'''))
add(C('''import time; t0 = time.time()
assert ensure_cache(X, y, seg), "cache incomplete"; print(f"Nested CV folds ready ({time.time()-t0:.0f}s)")
oof = {m: [np.full(len(X), np.nan) for _ in range(N_REPEATS)] for m in MODELS}; chosen = []
for r in range(N_REPEATS):
    for f in range(N_SPLITS):
        d = pickle.load(open(ROOT/"cache"/f"fold_r{r}_f{f}.pkl", "rb"))
        for m in MODELS: oof[m][r][d["te"]] = d["out"][m]
        chosen += d["chosen"]
assert not any(np.isnan(oof[m][r]).any() for m in MODELS for r in range(N_REPEATS))
rows = []
for m in MODELS:
    for r in range(N_REPEATS):
        for s in [*range(K), "ALL"]:
            idx = np.arange(len(X)) if s == "ALL" else np.where(seg.values == s)[0]
            rows.append({"Segment": "All customers" if s == "ALL" else names[s], "Model": m, "repeat": r, **metrics(y.iloc[idx], oof[m][r][idx])})
raw = pd.DataFrame(rows); mc = ["accuracy", "precision", "recall", "f1", "roc_auc", "avg_precision", "TN", "FP", "FN", "TP"]
agg = raw.groupby(["Segment", "Model"])[mc].mean(); sd = raw.groupby(["Segment", "Model"])[["accuracy", "precision", "recall", "f1", "roc_auc", "avg_precision"]].std().add_suffix("_sd")
support = raw[raw.repeat == 0].groupby(["Segment", "Model"])[["n", "churners"]].first(); results = support.join(agg).join(sd).reset_index()
seg_order = [*order, "All customers"]; results["Segment"] = pd.Categorical(results.Segment, seg_order, ordered=True); results["Model"] = pd.Categorical(results.Model, MODELS, ordered=True); results = results.sort_values(["Segment", "Model"]).reset_index(drop=True)
results.round(4).to_csv(ROOT/"model_evaluation_results.csv", index=False); RES["results"] = py(results.round(4)); print("saved model_evaluation_results.csv", results.shape)
show = ["Segment", "Model", "churners", "accuracy", "precision", "recall", "f1", "roc_auc", "avg_precision"]; display(results[results.Model.isin(MODELS[:3])][show].round(3))'''))
add(C('''fig, ax = plt.subplots(1, 3, figsize=(18, 4.6)); mshort = {m: m.replace("Segment ", "Seg. ").replace(" (default)", "").replace("Decision Tree (depth 3)", "Tree") for m in MODELS}
pal = [GREY, NAVY, AMBER, TEAL, RED]
for a, metric, title in zip(ax, ["roc_auc", "f1", "recall"], ["ROC-AUC", "F1 score", "Recall (share of churners caught)"]):
    pv = results.pivot(index="Segment", columns="Model", values=metric).loc[seg_order, MODELS]; pv.plot.bar(ax=a, color=pal, width=.82, rot=18, legend=False); a.set(title=title, xlabel="", ylim=(0.5 if metric == "roc_auc" else 0, 1.02))
ax[0].legend([m for m in MODELS], fontsize=7, loc="lower left"); plt.tight_layout(); plt.savefig(FIG/"07_model_comparison.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Confusion matrices for the per-segment tuned Random Forests (repeat 0, pooled out-of-fold predictions)
fig, ax = plt.subplots(1, 5, figsize=(19, 3.6))
for a, s in zip(ax, [*range(K), "ALL"]):
    idx = np.arange(len(X)) if s == "ALL" else np.where(seg.values == s)[0]; cm = confusion_matrix(y.iloc[idx], oof["Segment RF (tuned)"][0][idx] >= .5, labels=[0, 1])
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=a, xticklabels=["Stay", "Churn"], yticklabels=["Stay", "Churn"]); a.set(title="All segments" if s == "ALL" else names[s], xlabel="Predicted", ylabel="Actual")
plt.tight_layout(); plt.savefig(FIG/"08_confusion_matrices.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Is a separate model per segment better than one global model?  Paired comparison on identical folds.
cmp_rows = []
for s in [*range(K), "ALL"]:
    idx = np.arange(len(X)) if s == "ALL" else np.where(seg.values == s)[0]
    for metric in ["roc_auc", "f1"]:
        a = [metrics(y.iloc[idx], oof["Global RF (tuned)"][r][idx])[metric] for r in range(N_REPEATS)]; b = [metrics(y.iloc[idx], oof["Segment RF (tuned)"][r][idx])[metric] for r in range(N_REPEATS)]
        cmp_rows.append({"Segment": "All customers" if s == "ALL" else names[s], "metric": metric, "global_tuned": np.mean(a), "segment_tuned": np.mean(b), "difference_global_minus_segment": np.mean(a)-np.mean(b)})
cmp_tbl = pd.DataFrame(cmp_rows); display(cmp_tbl.round(4)); RES["global_vs_segment"] = py(cmp_tbl.round(4))
rng = np.random.default_rng(SEED); n = len(y); diffs = []
pg, ps = oof["Global RF (tuned)"][0], oof["Segment RF (tuned)"][0]
for _ in range(1000):
    i = rng.choice(n, n, replace=True)
    if y.iloc[i].nunique() == 2: diffs.append(roc_auc_score(y.iloc[i], pg[i]) - roc_auc_score(y.iloc[i], ps[i]))
ci_d = np.percentile(diffs, [2.5, 97.5]); RES["auc_diff_bootstrap"] = {"mean": float(np.mean(diffs)), "ci_low": float(ci_d[0]), "ci_high": float(ci_d[1])}
print(f"Overall AUC difference (global - segment models): {np.mean(diffs):+.4f}, 95% bootstrap interval [{ci_d[0]:+.4f}, {ci_d[1]:+.4f}]")'''))
add(M('''**Reading the result.** Both approaches rank churners extremely well (ROC-AUC about 0.97 to 0.99), because tenure alone almost separates churners. But the **single global model matches or beats the separate segment models in every segment** on ROC-AUC and F1, and it catches clearly more churners (overall recall 0.89 vs 0.74). The ROC-AUC gap is small (+0.007 overall, with a bootstrap interval that only just touches zero), so the honest statement is that *segment models do not improve on the global model*, and the F1 gap is larger because of recall. The reason is data: each segment holds only 10 to 18 churners, so a segment model learns from a few dozen events while the global model learns from all 53. The churn drivers are also the same in every segment (see Day 7), so splitting the data costs more than segment-specific patterns can gain. The segment models are delivered as required and perform well, but the recommendation is to **use the global model for scoring and the segments for tailoring the retention action**.'''))

# ---------------- Day 6
add(M('## Day 6 · Hyperparameter tuning'))
add(M('''**Grid Search** tries every combination of chosen settings and keeps the one with the best cross-validated score (here ROC-AUC, 5-fold):

| Parameter | Values | What it controls |
|---|---|---|
| `n_estimators` | 100, 250 | Number of trees (more = steadier, slower) |
| `max_depth` | 3, 6, no limit | Tree depth (deeper = more flexible, more overfitting risk) |
| `min_samples_leaf` | 1, 3 | Minimum customers per leaf (larger = smoother) |

12 combinations per model, with balanced class weights and `max_features = sqrt`.'''))
add(C('''tune = cached("tuning", lambda: job_tuning(X, y, seg)); best = {k: v["best_params"] for k, v in tune.items()}
bp = pd.DataFrame([{"Model": "Global" if k == "GLOBAL" else names[k], **v["best_params"], "best_CV_AUC": v["best_score"], "default_CV_AUC": v["results"].query("param_n_estimators == 250 and param_max_depth.isnull() and param_min_samples_leaf == 1", engine="python").mean_test_score.mean()} for k, v in tune.items()])
display(bp.round(4)); RES["best_params"] = py(bp.round(4))
fig, ax = plt.subplots(1, 5, figsize=(20, 3.7))
for a, (k, v) in zip(ax, tune.items()):
    r = v["results"].copy(); r["param_max_depth"] = r.param_max_depth.fillna("None").astype(str); pv = r.groupby(["param_max_depth", "param_min_samples_leaf"]).mean_test_score.mean().unstack().loc[["3", "6", "None"]]
    sns.heatmap(pv, annot=True, fmt=".3f", cmap="YlGnBu", cbar=False, ax=a); a.set(title="Global" if k == "GLOBAL" else names[k], xlabel="min_samples_leaf", ylabel="max_depth")
plt.suptitle("Grid-search CV ROC-AUC (averaged over n_estimators)", y=1.04, fontweight="bold"); plt.tight_layout(); plt.savefig(FIG/"09_grid_search.png", bbox_inches="tight"); plt.show()'''))
add(M('''### Overfitting and underfitting
A model that is too simple **underfits** (poor on both training and new data); one that is too flexible **overfits** (near-perfect on training data, worse on new data). The validation curve below varies tree depth and compares the training score with the cross-validated score.'''))
add(C('''vc = cached("validation_curve", lambda: job_validation_curve(X, y, seg)); RES["validation_curve"] = {("Global" if k == "GLOBAL" else names[k]): {"depths": v["depths"], "train": py(v["train"]), "val": py(v["val"])} for k, v in vc.items()}
fig, ax = plt.subplots(1, 5, figsize=(20, 3.7), sharey=True)
for a, (k, v) in zip(ax, vc.items()):
    a.plot(v["depths"], v["train"], "o-", color=GREY, label="training"); a.plot(v["depths"], v["val"], "o-", color=NAVY, label="cross-validated"); a.fill_between(v["depths"], v["val"]-v["val_sd"], v["val"]+v["val_sd"], color=NAVY, alpha=.15)
    a.set(title="Global" if k == "GLOBAL" else names[k], xlabel="max_depth", ylim=(0.8, 1.01)); a.set_xticks(v["depths"])
ax[0].set_ylabel("ROC-AUC"); ax[0].legend(); plt.tight_layout(); plt.savefig(FIG/"10_validation_curves.png", bbox_inches="tight"); plt.show()
gap = pd.DataFrame({("Global" if k == "GLOBAL" else names[k]): {"depth 1 (underfit)": v["val"][0], "depth 3": v["val"][2], "depth 12 (flexible)": v["val"][-1], "train-val gap at depth 12": v["train"][-1]-v["val"][-1]} for k, v in vc.items()}).T; display(gap.round(3))'''))
add(C('''# Nested-CV tuning: which settings did the inner grid search pick in each outer fold, and what did tuning change?
ch = pd.DataFrame(chosen); ch["Model"] = ch.segment.map(lambda s: "Global" if s == "GLOBAL" else names[int(s)]); ch["max_depth"] = ch.max_depth.fillna("None").astype(str)
freq = ch.groupby("Model").apply(lambda g: pd.Series({"max_depth": g.max_depth.value_counts().to_dict(), "min_samples_leaf": g.min_samples_leaf.value_counts().to_dict(), "n_estimators": g.n_estimators.value_counts().to_dict()})); display(freq); RES["nested_choices"] = py(freq.reset_index())
delta = results.pivot_table(index="Segment", columns="Model", values=["roc_auc", "f1", "recall", "precision"], observed=True)
tuning_effect = pd.DataFrame({m: (delta[m]["Segment RF (tuned)"]-delta[m]["Segment RF (default)"]) for m in ["roc_auc", "f1", "recall", "precision"]}).loc[seg_order]; display(tuning_effect.round(3).rename_axis("Change from tuning (Segment RF)")); RES["tuning_effect"] = py(tuning_effect.round(4).reset_index())'''))
add(M('''**Reading the result.** The inner searches prefer **shallow trees (depth 3 or 6)**, and a leaf size of 3 slightly more often than 1: with so few churners, smoother trees generalise better. Tuning changes *how* the forest trades precision against recall (recall rises in every segment, by 5 to 26 points, with lower precision in three of four) far more than it changes ROC-AUC, which is already about as high as the data allows and moves by less than 0.01. The validation curves show training scores near 1.0 with cross-validated scores a little lower, a small overfitting gap that widens with depth in the segment models and stays tiny for the global model (which has more data).'''))

# ---------------- Day 7
add(M('## Day 7 · Feature importance, segment strategies and business impact'))
add(C('''perm = cached("permutation", lambda: job_permutation(X, y, seg, best))
fi = pd.DataFrame({("Global" if k == "GLOBAL" else names[k]): v["perm_mean"] for k, v in perm.items()}); fi = fi.loc[fi.mean(axis=1).sort_values(ascending=False).index]; display(fi.round(4)); RES["permutation_importance"] = py(fi.round(5))
fig, ax = plt.subplots(1, 2, figsize=(16, 5.2)); sns.heatmap(fi, annot=True, fmt=".3f", cmap="YlOrRd", ax=ax[0], cbar_kws={"label": "AUC drop when shuffled"}); ax[0].set(title="Permutation importance by segment (cross-validated)")
g = perm["GLOBAL"]; gi = pd.Series(g["perm_mean"]).sort_values(); ax[1].barh(gi.index, gi.values, xerr=[g["perm_sd"][i] for i in gi.index], color=NAVY); ax[1].set(title="Global model: permutation importance (mean ± sd over folds)", xlabel="Drop in ROC-AUC")
plt.tight_layout(); plt.savefig(FIG/"11_feature_importance.png", bbox_inches="tight"); plt.show()'''))
add(M('''**Tenure dominates in every segment** (shuffling it destroys the model), with contract type and monthly charge far behind. Churn drivers do not differ between segments, which explains why separate models do not beat the global one.'''))
add(C('''# Business impact (explicit, editable assumptions): flagged customers get a retention offer.
SAVE_RATE, INCENTIVE_MONTHS, HORIZON = 0.30, 1.0, 12
print(f"Assumptions: {SAVE_RATE:.0%} of contacted churners are saved; the offer costs {INCENTIVE_MONTHS:g} month of bill for every contacted customer; saved customers keep paying for {HORIZON} months.")
monthly = df.MonthlyCharges.values; imp_rows = []
for s in [*range(K), "ALL"]:
    idx = np.arange(len(X)) if s == "ALL" else np.where(seg.values == s)[0]; nm = "All customers" if s == "ALL" else names[s]
    for label, getp in [("Segment RF (tuned)", lambda r: oof["Segment RF (tuned)"][r][idx]), ("Global RF (tuned)", lambda r: oof["Global RF (tuned)"][r][idx]), ("Contact everyone (no model)", lambda r: np.ones(len(idx)))]:
        v = [business_impact(None, getp(r), monthly[idx], y.values[idx], 0.5, SAVE_RATE, INCENTIVE_MONTHS, HORIZON) for r in range(N_REPEATS)]
        imp_rows.append({"Segment": nm, "Strategy": label, "customers": len(idx), "churners": int(y.values[idx].sum()), **{k: np.mean([x[k] for x in v]) for k in v[0]}})
impact = pd.DataFrame(imp_rows); impact["Segment"] = pd.Categorical(impact.Segment, seg_order, ordered=True); impact = impact.sort_values(["Segment", "Strategy"]).reset_index(drop=True); display(impact.round(1)); RES["impact"] = py(impact.round(2)); RES["impact_assumptions"] = {"save_rate": SAVE_RATE, "incentive_months": INCENTIVE_MONTHS, "horizon_months": HORIZON}
fig, ax = plt.subplots(figsize=(11, 4.4)); pv = impact.pivot(index="Segment", columns="Strategy", values="net_benefit").loc[seg_order, ["Contact everyone (no model)", "Segment RF (tuned)", "Global RF (tuned)"]]; pv.plot.bar(ax=ax, color=[GREY, AMBER, TEAL], rot=15, width=.8)
ax.axhline(0, color="k", lw=.8); ax.set(title="Annual net benefit of retention outreach by targeting strategy", ylabel="Net benefit (currency units)", xlabel=""); plt.tight_layout(); plt.savefig(FIG/"12_business_impact.png", bbox_inches="tight"); plt.show()'''))
add(C('''# Sensitivity of the overall result to the save-rate assumption (global tuned model)
sens = []
for sr in [0.10, 0.20, 0.30, 0.40, 0.50]:
    v = [business_impact(None, oof["Global RF (tuned)"][r], monthly, y.values, 0.5, sr, INCENTIVE_MONTHS, HORIZON) for r in range(N_REPEATS)]; sens.append({"save_rate": sr, "net_benefit": np.mean([x["net_benefit"] for x in v]), "cost": np.mean([x["cost"] for x in v]), "roi": np.mean([x["roi"] for x in v])})
sens = pd.DataFrame(sens); display(sens.round(2)); RES["sensitivity"] = py(sens.round(3))'''))
add(M('''### Segment-specific strategies
The churn **drivers** are identical across segments (new customers, month-to-month contracts), so the **core playbook is shared**; the segments determine *how and where* to deliver it.

| Segment | Core action | Delivery tailoring |
|---|---|---|
| **Electronic-Check Payers** (largest, most churners) | First-year onboarding calls; convert month-to-month to 1-year contracts | Offer an incentive to switch to automatic payment (card or bank transfer); manual payment is a monthly decision point |
| **Digital Card Users** (highest churn rate, smallest segment) | Same core playbook with the highest priority per customer | Reach through email and in-app messages at months 1, 3, 6 and 9; proactive bill-review nudge |
| **Paper-Billed Card Users** (second-smallest) | Same core playbook | Phone or mail outreach; offer a move to e-billing with a small incentive |
| **Bank-Transfer Regulars** (lowest churn) | Light-touch: protect, do not over-spend | Reserve the incentive budget for new month-to-month customers; use as the pilot's *control-like* comparison |'''))
add(C('''# Final models: tuned Random Forest per segment + global, a deployable segment assigner, and per-customer outputs
assigner = SegmentAssigner(K).fit(df); assert (assigner.predict_id(df) == labels).all()
seg_models = {names[s]: rf(**best[s]).fit(X[seg.values == s], y[seg.values == s]) for s in range(K)}; global_model = rf(**best["GLOBAL"]).fit(X, y)
bundle = {"assigner": assigner, "segment_models": seg_models, "global_model": global_model, "feature_columns": list(X.columns), "segment_names": names}; joblib.dump(bundle, ROOT/"models"/"segmentation_bundle.joblib")
out = df.drop(columns=["Segment_ID"]).copy(); out.insert(len(out.columns), "Segment_ID", labels); out["Hierarchical_Cluster"] = hier; out["DBSCAN_Cluster"] = db_labels
out["Churn_Risk_OOF_global"] = np.mean([oof["Global RF (tuned)"][r] for r in range(N_REPEATS)], axis=0).round(4); out["Churn_Risk_OOF_segment"] = np.mean([oof["Segment RF (tuned)"][r] for r in range(N_REPEATS)], axis=0).round(4)
out["Risk_Tier"] = pd.cut(out.Churn_Risk_OOF_global, [-.01, .25, .6, 1.0], labels=["Low", "Medium", "High"]); out.to_csv(ROOT/"segmentation_data.csv", index=False)
RES["risk_tiers"] = py(out.groupby(["Segment", "Risk_Tier"], observed=True).size().unstack(fill_value=0).reset_index()); print("saved segmentation_data.csv", out.shape)
# quick end-to-end test on raw rows
new = pd.read_csv(ROOT/"data"/"raw_customer_data.csv").drop(columns="Churn").head(4); sn = assigner.predict_name(new); Xn = model_matrix(new)
print(pd.DataFrame({"segment": sn, "p(segment model)": [seg_models[n].predict_proba(Xn.iloc[[i]])[0, 1] for i, n in enumerate(sn)], "p(global model)": global_model.predict_proba(Xn)[:, 1]}).round(3))'''))
add(C('''# Sample output (format from the brief)
res_all = results[results.Model == "Segment RF (tuned)"].set_index("Segment"); res_glob = results[results.Model == "Global RF (tuned)"].set_index("Segment")
print("CUSTOMER SEGMENTS:")
for i, o in enumerate(order, 1): print(f"{i}. {o} ({prof.loc[o, 'Share_%']:.0f}%)")
print("\\nMODEL PERFORMANCE (per-segment tuned Random Forest, nested cross-validation):")
for o in order: print(f"{o}: {res_all.loc[o, 'accuracy']:.0%} accuracy, F1: {res_all.loc[o, 'f1']:.2f}, ROC-AUC: {res_all.loc[o, 'roc_auc']:.2f}")
print(f"\\nGlobal model for comparison: {res_glob.loc['All customers', 'accuracy']:.0%} accuracy, F1: {res_glob.loc['All customers', 'f1']:.2f}, ROC-AUC: {res_glob.loc['All customers', 'roc_auc']:.2f}")
RES["best_model_overall"] = "Global RF (tuned)"; (ROOT/"reports"/"results.json").write_text(json.dumps(py(RES), indent=2))'''))
add(M('''## Summary
- **Two clustering algorithms plus a third for comparison:** K-Means (chosen), Ward hierarchical, DBSCAN (unsuitable for this data).
- **Four segments** built from billing and payment profile; the data has no strong natural clusters, so segments are practical groupings.
- **Separate Random Forest per segment**, tuned with Grid Search inside nested cross-validation and compared with a single global model.
- **Key finding:** tenure drives churn in every segment; the global model performs as well as or better than the segment models, so use it for scoring and use segments to choose *how* to deliver retention actions.
- Full report: `business_recommendations.pdf`; segment details: `segment_profiles.md`; metrics: `model_evaluation_results.csv`.'''))

nb = nbf.v4.new_notebook(); nb.cells = cells; nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nbf.write(nb, "customer_segmentation.ipynb"); print("ok")
