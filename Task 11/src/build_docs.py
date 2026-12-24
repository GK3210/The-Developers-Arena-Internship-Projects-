"""Builds segment_profiles.md and business_recommendations.pdf (15 pages) from reports/results.json, model_evaluation_results.csv and figures/."""
import json, pathlib
import numpy as np, pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether, NextPageTemplate
from reportlab.platypus.tableofcontents import TableOfContents
from PIL import Image as PI

ROOT = pathlib.Path(__file__).resolve().parent.parent
R = json.loads((ROOT/"reports/results.json").read_text()); FIG = ROOT/"figures"
prof = pd.DataFrame(R["profiles"]).set_index("Segment"); SEGS = list(prof.index)
res = pd.read_csv(ROOT/"model_evaluation_results.csv"); impact = pd.DataFrame(R["impact"]); sens = pd.DataFrame(R["sensitivity"])
sel = pd.DataFrame(R["k_selection"]); comp = pd.DataFrame(R["algorithm_comparison"]); gvs = pd.DataFrame(R["global_vs_segment"])
def M(seg, model, metric): return float(res[(res.Segment == seg) & (res.Model == model)][metric].iloc[0])
GT, ST, SD, GD, DT = "Global RF (tuned)", "Segment RF (tuned)", "Segment RF (default)", "Global RF (default)", "Segment Decision Tree (depth 3)"
ALL = "All customers"; pc = lambda x, d=0: f"{x*100:.{d}f}%"; n0 = lambda x: f"{x:,.0f}"; f2 = lambda x: f"{x:.2f}"; f3 = lambda x: f"{x:.3f}"
def imp(seg, strat, col): return float(impact[(impact.Segment == seg) & (impact.Strategy == strat)][col].iloc[0])
AD = R["auc_diff_bootstrap"]; IA = R["impact_assumptions"]; tests = R["segment_tests"]

STRAT = {
 "Electronic-Check Payers": ("Largest segment and largest share of lost revenue", "Migrate to automatic payment with a switching incentive; first-year onboarding calls; convert month-to-month to 1-year contracts",
                             "Manual monthly payment is a decision point every month, so automatic payment removes a natural exit moment."),
 "Bank-Transfer Regulars": ("Lowest churn; protect without over-spending", "Light-touch contact; reserve incentives for new month-to-month customers; use contract conversion at renewal",
                            "Already on a stable payment channel; spending here has the lowest expected return."),
 "Paper-Billed Card Users": ("Mid churn; reachable by phone and mail", "Phone or mail outreach in the first year; offer a move to e-billing with a small incentive; contract conversion",
                             "Paper billing suggests a customer who may not respond to email or in-app messages."),
 "Digital Card Users": ("Highest churn rate; smallest segment", "Highest priority per customer: email and in-app messages at months 1, 3, 6 and 9, a proactive bill review, and a contract offer",
                        "Digital-first customers can be reached cheaply and quickly, which suits a high-touch early-life programme."),
}

# ======================================================================= PDF helpers
NAVY, TEAL, RED, GREY, LIGHT = colors.HexColor("#1F3A5F"), colors.HexColor("#2A9D8F"), colors.HexColor("#E4572E"), colors.HexColor("#8D99AE"), colors.HexColor("#F1F4F8")
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#444"), alignment=0)
CAP = ParagraphStyle("cap", parent=SMALL, alignment=TA_CENTER, fontName="Helvetica-Oblique", spaceBefore=2, spaceAfter=10)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=6, spaceAfter=8, keepWithNext=1)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=8, spaceAfter=4, keepWithNext=1)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=3, spaceAfter=3, alignment=0)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.4, leading=10.8, alignment=0, spaceAfter=0)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
CALL = ParagraphStyle("call", parent=BODY, backColor=LIGHT, borderPadding=7, leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=12)
CODE = ParagraphStyle("code", parent=BODY, fontName="Courier", fontSize=8, leading=10.5, alignment=0, backColor=colors.HexColor("#F6F8FA"), borderPadding=5, leftIndent=6, spaceAfter=8)
P = lambda t, s=BODY: Paragraph(t, s)
def B(items): return [Paragraph(i, BUL, bulletText="\u2022") for i in items]
def fig(name, w=160, cap=None):
    im = PI.open(FIG/name); out = [Image(str(FIG/name), width=w*mm, height=w*im.height/im.width*mm)]
    if cap: out.append(P(cap, CAP))
    return KeepTogether(out)
def table(data, widths, header=True):
    rows = [[Paragraph(str(c), CELLB if (header and i == 0) else CELL) for c in r] for i, r in enumerate(data)]
    t = Table(rows, colWidths=[w*mm for w in widths], repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCD3DD")), ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5), ("LEFTPADDING", (0, 0), (-1, -1), 4)]
    if header: st.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    for i in range(2, len(rows), 2): st.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(st)); return t
def deco(c, d):
    c.saveState(); w, h = A4; c.setFillColor(NAVY); c.rect(0, h-12*mm, w, 12*mm, fill=1, stroke=0); c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9); c.drawString(18*mm, h-7.6*mm, "Business Recommendations Report"); c.setFont("Helvetica", 8.5); c.drawRightString(w-18*mm, h-7.6*mm, "Gautam Kurpatwar  |  Customer Segmentation & Prediction")
    c.setFillColor(GREY); c.drawCentredString(w/2, 9*mm, f"Page {d.page}"); c.restoreState()
class Doc(BaseDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == "h1": self.notify("TOCEntry", (0, fl.getPlainText(), self.page))

def build_pdf():
    d = Doc(str(ROOT/"business_recommendations.pdf"), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=16*mm, title="Business Recommendations - Customer Segmentation and Prediction", author="Gautam Kurpatwar")
    fr = Frame(d.leftMargin, d.bottomMargin, d.width, d.height, id="f")
    d.addPageTemplates([PageTemplate(id="cover", frames=[fr], onPage=lambda c, dd: None), PageTemplate(id="body", frames=[fr], onPage=deco)])
    S = [Spacer(1, 50*mm), P("Customer Segmentation &amp; Prediction", ParagraphStyle("ct", parent=H1, fontSize=32, leading=38, alignment=0)),
         P("Business recommendations report: clustering customers into segments, predicting churn inside each segment, and what to do about it", ParagraphStyle("cs", parent=BODY, fontSize=14, leading=19, textColor=TEAL, alignment=0)), Spacer(1, 12*mm),
         table([["Project", "Customer Segmentation &amp; Prediction"], ["Author", "Gautam Kurpatwar"], ["Data", f"{R['n_rows']} customers, 9 columns, churn rate {pc(R['churn_rate'], 1)} ({R['n_churned']} churners)"],
                ["Clustering", "K-Means (chosen), Ward hierarchical, DBSCAN"], ["Prediction", "Decision tree and Random Forest per segment, tuned with Grid Search; compared with one global model"], ["Evaluation", "Nested cross-validation, 15 outer folds; accuracy, precision, recall, F1, ROC-AUC, average precision"],
                ["Code", "customer_segmentation.ipynb and src/segmentation.py"]], [30, 140], header=False), NextPageTemplate("body"), PageBreak(), P("Contents", H1)]
    toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t0", fontName="Helvetica", fontSize=11, leading=20)]; S += [toc, PageBreak()]

    # 1 exec summary
    kp = lambda v, l, c: [Paragraph(f"<font size='20' color='{c}'><b>{v}</b></font>", ParagraphStyle("big", parent=CELL, fontSize=20, leading=24, fontName="Helvetica-Bold")), Paragraph(l, CELL)]
    tiles = Table([[kp("4", "customer segments", "#1F3A5F"), kp(pc(M(ALL, GT, "roc_auc"), 0) if False else f"{M(ALL, GT, 'roc_auc'):.2f}", "ROC-AUC of the global churn model", "#2A9D8F"), kp(pc(M(ALL, GT, "recall")), "of churners caught (global model)", "#2A9D8F"), kp(f"{imp(ALL, GT, 'roi'):.1f}x", "return on targeted retention outreach", "#E4572E")]], colWidths=[d.width/4]*4)
    tiles.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("BOX", (0, 0), (-1, -1), .5, GREY), ("INNERGRID", (0, 0), (-1, -1), .5, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    S += [P("1. Executive summary", H1), tiles, Spacer(1, 8),
          P(f"<b>The question.</b> Can customers be grouped into meaningful segments, can churn be predicted within each segment, and should the business treat the segments differently? The analysis used {R['n_rows']} customers, of whom {R['n_churned']} ({pc(R['churn_rate'], 1)}) churned."),
          P("<b>What was done.</b> Three clustering algorithms were compared, customers were split into four segments, a Random Forest was tuned and evaluated for each segment (nested cross-validation), and the results were compared with a single global model and translated into retention economics."),
          P("Key findings", H2)] + B([
          f"<b>Four segments, defined by how customers pay and receive bills:</b> {', '.join(f'{s} ({pc(prof.loc[s, 'Share_%']/100)})' for s in SEGS)}. Monthly spend, seniority and tenure do <i>not</i> differ between segments, so the data holds no strong natural customer types; the segments are practical groupings.",
          f"<b>Churn is driven by tenure in every segment.</b> All {R['n_churned']} churners are first-year customers; tenure is by far the most important feature in all four segment models and in the global model.",
          f"<b>Segment churn rates are not significantly different</b> ({pc(prof['Churn_rate_%'].min()/100, 1)} to {pc(prof['Churn_rate_%'].max()/100, 1)}; chi-square p = {tests['Churn rate differs by segment (chi-square p)']:.2f}). Digital Card Users look riskiest but the interval is wide.",
          f"<b>Separate segment models work well</b> (ROC-AUC {min(M(s, ST, 'roc_auc') for s in SEGS):.2f} to {max(M(s, ST, 'roc_auc') for s in SEGS):.2f}, accuracy {pc(min(M(s, ST, 'accuracy') for s in SEGS))} to {pc(max(M(s, ST, 'accuracy') for s in SEGS))}) <b>but a single global model is as good or better</b> (ROC-AUC {M(ALL, GT, 'roc_auc'):.2f}, F1 {M(ALL, GT, 'f1'):.2f} versus {M(ALL, ST, 'f1'):.2f}) because each segment has only 10 to 18 churners.",
          f"<b>Targeted outreach pays; blanket outreach loses money.</b> Contacting only model-flagged customers returns about {imp(ALL, GT, 'roi'):.1f}x (net {n0(imp(ALL, GT, 'net_benefit'))} a year); contacting everyone loses {n0(-imp(ALL, 'Contact everyone (no model)', 'net_benefit'))} under the same assumptions."]) + [
          P("Recommendations", H2)] + B(["<b>Score every customer weekly with the global model</b> and give the high-risk list to retention agents.", "<b>Run one core playbook everywhere:</b> first-year onboarding and conversion of month-to-month customers to contracts, because the drivers are the same in every segment.",
          "<b>Use the segments to choose the delivery channel and incentive</b> (for example, automatic-payment offers for Electronic-Check Payers, email and in-app messages for Digital Card Users).", "<b>Pilot with a control group</b> to measure the real save rate, which is an assumption in this report.", "<b>Collect richer data</b> (usage, product, age, support contacts); with the current fields real customer types cannot be found."]) + [
          P(f"<b>Honest caveat.</b> The data appears synthetic (independent, evenly spread columns; no churn after month 12), only {R['n_churned']} customers churned, and the business-impact figures rest on stated assumptions. Treat the numbers as a demonstration of method, and re-run on real data before committing budget.", CALL)]

    # 2 approach
    S += [P("2. Business problem and approach", H1),
          P("A subscription business wants to know whether a one-size-fits-all retention programme is the best it can do. Segmentation promises to tailor actions to customer groups; prediction promises to focus effort on customers likely to leave. The project tests both ideas on one dataset and measures whether segment-specific models add value over a single model."),
          table([["Step", "Question answered", "Method", "Report section"], ["Clustering", "Are there natural customer groups?", "K-Means with elbow, silhouette, Davies-Bouldin and stability checks", "4"], ["Algorithm comparison", "Does the answer depend on the algorithm?", "Hierarchical (Ward and three other linkages), DBSCAN grid", "5"],
                 ["Profiling", "Who is in each segment?", "Segment tables, significance tests, names", "6"], ["Prediction", "Can churn be predicted within a segment?", "Decision tree and Random Forest per segment", "7, 8"], ["Evaluation", "How good, and better than one global model?", "Nested CV, five metrics, paired bootstrap", "8, 9"],
                 ["Tuning", "Can settings be improved?", "Grid Search; validation curves for over/underfitting", "10"], ["Interpretation", "What drives churn?", "Permutation importance by segment", "11"], ["Business case", "What is it worth and what should we do?", "Retention economics; segment strategies; roadmap", "12, 13, 14"]], [30, 50, 66, 24]),
          Spacer(1, 6), P("Design principles", H2)] + B(["<b>Choose segmentation inputs deliberately.</b> Tenure is excluded from clustering (see Section 3), so segments are not just \"new\" versus \"old\" customers.", "<b>No leakage.</b> Hyperparameters are tuned inside each cross-validation fold; the numbers reported are from customers the model never saw.",
          "<b>Always compare against the simple alternative.</b> Every segment model is compared with one global model on identical folds.", "<b>Report weak results plainly.</b> Where segments do not differ or segment models do not win, the report says so."])

    # 3 data
    td = pd.DataFrame(R["tenure_demo"])
    S += [P("3. Data and preparation", H1),
          P(f"The dataset has {R['n_rows']} customers and nine columns: CustomerID, Tenure (months), MonthlyCharges, TotalCharges, Contract, PaymentMethod, PaperlessBilling, SeniorCitizen and Churn. There are {R['missing']} missing values and {R['duplicates']} duplicates. Churn is a minority class ({pc(R['churn_rate'], 1)}), so accuracy alone is misleading; all models use class-balanced weights and are judged on precision, recall, F1 and ROC-AUC as well."),
          P("3.1 Which columns define a segment?", H2),
          P("Clustering groups customers by similarity, so the inputs decide what a segment means. Segments are built from the <b>customer profile</b>: monthly spend, seniority, paperless billing and payment method. Two columns are deliberately left out:"),
          ] + B(["<b>Tenure.</b> Every churner has tenure of 11 months or less. A clustering that includes tenure puts every churner into one cluster (table below), leaving the other clusters without churn events and making per-segment churn models impossible.", "<b>TotalCharges.</b> It does not reconcile with tenure times monthly charge (found in earlier analyses of the same data), so it would add noise."]) + [
          table([["Cluster (tenure + spend, k = 3)", "Customers", "Churners", "Mean tenure (months)", "Churn rate"]] + [[f"Cluster {int(r['index'])}" if 'index' in r else f"Cluster {i}", int(r["customers"]), int(r["churners"]), f"{r['mean_tenure']:.1f}", pc(r["churn_rate"], 1)] for i, r in td.iterrows()], [58, 28, 28, 34, 22]), Spacer(1, 4),
          P("Contract and tenure are used later as <b>predictors</b> inside each segment, where they belong. Contract is also left out of the clustering inputs so the segments are not simply the three contract groups."),
          P("<b>Selection of features was guided by modelling needs.</b> The clustering inputs were chosen for stability and so that every segment holds enough churners to model; the churn labels themselves were never used to form clusters.", CALL)]

    # 4 kmeans
    S += [P("4. K-Means clustering", H1),
          P("K-Means assigns each customer to the nearest of k centres and moves the centres until the grouping settles. Inputs were standardised so that spend and the 0/1 columns carry comparable weight. Six criteria were compared for k = 2 to 8: inertia (the elbow), silhouette, Davies-Bouldin, Calinski-Harabasz, bootstrap stability (adjusted Rand index across 30 resamples) and the smallest number of churners in any cluster."),
          fig("01_k_selection.png", 168, "Figure 1. Elbow, silhouette, Davies-Bouldin and stability for k = 2 to 8."),
          table([["k", "Inertia", "Silhouette", "Davies-Bouldin", "Stability (ARI)", "Cluster sizes", "Fewest churners in a cluster"]] + [[int(r.k), n0(r.inertia), f3(r.silhouette), f2(r.davies_bouldin), f2(r.stability_ARI), str(r.sizes), int(r.min_churners)] for r in sel.itertuples()], [10, 20, 22, 26, 24, 42, 26]), Spacer(1, 6),
          P(f"<b>Selection rule (set before modelling):</b> at least 3 segments, stability of 0.8 or more, and at least 10 churners in every segment so a model can be trained and tested inside each one; among the values that pass, the most granular is taken. k = 3 and k = 4 pass; k = 5 fails the churner rule (9) and k = 6 or more leave segments with 4 or fewer churners. <b>k = {R['K']}</b> is chosen. Its silhouette is {R['kmeans']['silhouette']:.2f}: modest, which signals weak natural structure."),
          fig("02_kmeans_pca_silhouette.png", 150, "Figure 2. The four K-Means segments on two principal components (left) and silhouette values (right)."),
          P("The picture shows tight clumps because most inputs are 0/1 columns: the clustering is separating the discrete combinations of payment method and paperless billing, with monthly spend and age adding little. This is the main reason the report calls the segments practical groupings rather than discovered customer types.")]

    # 5 algorithms
    cc = comp.copy()
    S += [P("5. Comparing clustering algorithms", H1),
          P("<b>Hierarchical clustering</b> builds a tree by repeatedly merging the closest customers or groups; cutting the tree at four groups gives segments. Four linkage rules were compared. <b>DBSCAN</b> instead grows clusters from dense regions and labels isolated points as noise, so it needs no preset number of clusters but needs a distance (eps) and a minimum neighbourhood size."),
          table([["Linkage", "Silhouette", "Agreement with K-Means (ARI)", "Cluster sizes"]] + [[r["linkage"], f3(r["silhouette"]), f3(r["ARI_vs_KMeans"]), str(r["sizes"])] for r in R["linkage_table"]], [30, 30, 54, 56]), Spacer(1, 6),
          fig("03_hierarchical.png", 160, "Figure 3. Ward dendrogram and the overlap between Ward and K-Means clusters."),
          P("Ward linkage reproduces the K-Means segments exactly, which is a strong robustness check on the four-segment solution. The other linkage rules (complete, average, single) agree only in part."),
          fig("04_dbscan.png", 150, "Figure 4. DBSCAN k-distance plot and the share of customers labelled noise across settings."),
          table([["Algorithm", "Clusters", "Noise", "Silhouette", "Davies-Bouldin", "Agreement with K-Means (ARI)", "Fewest churners in a cluster"]] + [[r.Algorithm, int(r.clusters), pc(r.noise_pct), f3(r.silhouette), f2(r.davies_bouldin), f3(r.ARI_vs_KMeans), int(r.min_churners)] for r in cc.itertuples()], [48, 16, 14, 20, 22, 28, 22]), Spacer(1, 6),
          P(f"DBSCAN is a poor fit. With mostly 0/1 inputs, customers sit on identical points, so density-based clusters mirror the exact payment-by-billing combinations. Only {R['dbscan_usable_settings']} of 18 settings give 3 to 8 clusters with 30% noise or less, and those simply return the six payment-by-paperless combinations; the highest-silhouette setting ({R['dbscan_best']['clusters']:.0f} clusters) labels {pc(R['dbscan_best']['noise_pct'])} of customers as noise and creates a cluster with a single churner. <b>K-Means is used</b>: it gives a complete partition, is stable, is matched by Ward, and is easy to explain.", BODY)]

    # 6 profiles
    S += [P("6. Segment profiles", H1),
          table([["Measure"] + SEGS] + [[lab] + [fmt(prof.loc[s, col]) for s in SEGS] for lab, col, fmt in [
                 ("Customers", "Customers", lambda v: f"{v:.0f}"), ("Share of customers", "Share_%", lambda v: f"{v:.0f}%"), ("Average monthly charge", "Avg_monthly_charge", lambda v: f"{v:.0f}"), ("Average tenure (months)", "Avg_tenure_months", lambda v: f"{v:.0f}"),
                 ("Senior customers", "Senior_%", lambda v: f"{v:.0f}%"), ("Paperless billing", "Paperless_%", lambda v: f"{v:.0f}%"), ("Month-to-month contracts", "Month_to_month_%", lambda v: f"{v:.0f}%"), ("Churners", "Churners", lambda v: f"{v:.0f}"),
                 ("Churn rate", "Churn_rate_%", lambda v: f"{v:.1f}%"), ("Share of monthly revenue", "MRR_share_%", lambda v: f"{v:.0f}%"), ("Share of revenue lost to churn", "Churned_MRR_share_%", lambda v: f"{v:.0f}%")]], [44, 31.5, 31.5, 31.5, 31.5]), Spacer(1, 6),
          fig("05_segment_profiles.png", 170, "Figure 5. Segment sizes, churn rates with 95% intervals, and a standardised profile heatmap."),
          P("6.1 Do the segments really differ?", H2),
          table([["Test", "p-value", "Conclusion"]] + [[k, f3(v), "Differs" if v < 0.05 else "No significant difference"] for k, v in tests.items()], [90, 22, 58]), Spacer(1, 4),
          P(f"The segments differ in how customers <b>pay and receive bills</b> by construction, but not in monthly spend, tenure or age mix. Churn rates range from {pc(prof['Churn_rate_%'].min()/100, 1)} (Bank-Transfer Regulars) to {pc(prof['Churn_rate_%'].max()/100, 1)} (Digital Card Users), and with only 10 to 18 churners per segment the 95% intervals overlap widely: the differences are suggestive, not proven. Electronic-Check Payers carry the largest absolute loss ({pc(prof.loc['Electronic-Check Payers', 'Churned_MRR_share_%']/100)} of revenue lost to churn) simply because they are the largest segment."),
          P("6.2 Customer profiles", H2),
          table([["Segment", "Profile"]] + [[s, f"{prof.loc[s, 'Customers']:.0f} customers ({prof.loc[s, 'Share_%']:.0f}%). " + {"Bank-Transfer Regulars": "Pay by bank transfer, about half with paperless billing. Lowest churn and the steadiest base.", "Electronic-Check Payers": "Pay manually by electronic cheque and have the highest average bill. Largest segment and largest source of lost revenue.", "Paper-Billed Card Users": "Pay by credit card but still receive paper bills. Mid-sized and mid-risk.", "Digital Card Users": "Pay by credit card with paperless billing. Smallest segment but the highest churn rate."}[s]] for s in SEGS], [44, 126])]

    # 7 models
    S += [P("7. Predicting churn within each segment", H1),
          P("<b>Decision trees</b> split customers with a sequence of yes/no questions and are easy to read. A <b>Random Forest</b> averages hundreds of trees trained on random samples and random feature subsets, which reduces the tendency of a single tree to overfit. For each segment both were trained on tenure, monthly charges, seniority, contract, payment method and paperless billing, with class-balanced weights."),
          table([["Segment", "Customers", "Churners", "Churners per feature"]] + [[next(v for k, v in r.items() if isinstance(v, str)), int(r["customers"]), int(r["churners"]), f"{r['churners_per_feature']:.1f}"] for r in R["seg_sizes"]], [64, 34, 34, 38]), Spacer(1, 4),
          P("With 11 features and only 10 to 18 churners per segment (roughly one churner per feature), each segment model is learning from very little evidence, which is a central limit on this project."),
          fig("06_segment_decision_trees.png", 168, "Figure 6. Depth-3 decision tree for each segment."),
          P("Every segment tree asks about tenure first (the split falls between 10.5 and 12.5 months), then about contract type or monthly charge. In plain terms: <i>customers past their first year do not churn; inside the first year, month-to-month contracts and higher bills raise the risk.</i> The trees do not differ in kind between segments, which anticipates the main result of the next sections.")]

    # 8 evaluation
    S += [P("8. Model evaluation", H1),
          P(f"With so few churners a single train-test split is unreliable, so every number is from <b>nested cross-validation</b>: 5 outer folds repeated 3 times (stratified on segment and churn), with hyperparameters chosen by an inner 3-fold Grid Search that only sees the training part. Predictions are pooled out-of-fold for each repeat and the metrics averaged over repeats. The default 0.5 probability threshold is used for accuracy, precision, recall and F1; ROC-AUC and average precision are threshold-free."),
          table([["Metric", "Meaning"], ["Accuracy", "Share of all customers classified correctly (misleading when churn is rare)"], ["Precision", "Of customers flagged as churners, the share who really churn"], ["Recall", "Of customers who really churn, the share caught"], ["F1", "Balance of precision and recall"], ["ROC-AUC", "Probability that a random churner is ranked above a random non-churner (0.5 = chance)"]], [30, 140]), Spacer(1, 6),
          P("8.1 Per-segment results (tuned Random Forest per segment)", H2),
          table([["Segment", "Churners", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]] + [[s, int(M(s, ST, "churners")), pc(M(s, ST, "accuracy"), 1), f2(M(s, ST, "precision")), f2(M(s, ST, "recall")), f2(M(s, ST, "f1")), f2(M(s, ST, "roc_auc"))] for s in SEGS + [ALL]], [52, 20, 22, 22, 18, 16, 20]), Spacer(1, 6),
          fig("07_model_comparison.png", 170, "Figure 7. ROC-AUC, F1 and recall for all five model variants in every segment."),
          fig("08_confusion_matrices.png", 170, "Figure 8. Confusion matrices for the tuned segment models (pooled out-of-fold predictions, first repeat).")]

    # 9 global vs segment
    S += [P("9. Do segment-specific models beat one global model?", H1),
          table([["Segment", "Global RF (tuned) ROC-AUC", "Segment RF (tuned) ROC-AUC", "Global F1", "Segment F1", "Global recall", "Segment recall"]] + [[s, f3(M(s, GT, "roc_auc")), f3(M(s, ST, "roc_auc")), f2(M(s, GT, "f1")), f2(M(s, ST, "f1")), f2(M(s, GT, "recall")), f2(M(s, ST, "recall"))] for s in SEGS + [ALL]], [46, 26, 26, 18, 18, 18, 18]), Spacer(1, 6),
          P(f"<b>No.</b> The global model has the same or higher ROC-AUC and F1 in all four segments and overall. The ROC-AUC difference is small ({AD['mean']:+.3f} overall; 95% bootstrap interval {AD['ci_low']:+.3f} to {AD['ci_high']:+.3f}, which just touches zero), while the F1 and recall differences are larger (overall F1 {M(ALL, GT, 'f1'):.2f} vs {M(ALL, ST, 'f1'):.2f}; recall {M(ALL, GT, 'recall'):.2f} vs {M(ALL, ST, 'recall'):.2f})."),
          P("Why? Two reasons. <b>Data:</b> a segment model learns from 10 to 18 churners, the global model from all 53. <b>Similarity:</b> churn works the same way in every segment (tenure first, then contract and bill), so there is little segment-specific pattern to learn, and splitting the data throws away strength without gaining accuracy. This is a general lesson: segment-specific models pay off only when segments behave differently <i>and</i> each has enough events to learn from.", CALL),
          P("Other model comparisons", H2),
          table([["Model (all customers)", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "Avg precision"]] + [[m, pc(M(ALL, m, "accuracy"), 1), f2(M(ALL, m, "precision")), f2(M(ALL, m, "recall")), f2(M(ALL, m, "f1")), f2(M(ALL, m, "roc_auc")), f2(M(ALL, m, "avg_precision"))] for m in [GD, GT, SD, ST, DT]], [56, 20, 20, 18, 14, 20, 22]), Spacer(1, 4),
          P("The single depth-3 decision tree is the weakest on ROC-AUC (about 0.91) but is the most readable; the forests add about 7 points of ROC-AUC by averaging many trees. Defaults versus tuned forests differ mainly in the precision-recall balance (Section 10).")]

    # 10 tuning
    bp = pd.DataFrame(R["best_params"])
    S += [P("10. Hyperparameter tuning", H1),
          P("Grid Search tries every combination of chosen settings and keeps the one with the best cross-validated ROC-AUC. The grid covered the number of trees (100, 250), maximum depth (3, 6, no limit) and minimum customers per leaf (1, 3): 12 combinations per model, each scored with 5-fold cross-validation."),
          table([["Model", "max_depth", "min_samples_leaf", "n_estimators", "Best CV ROC-AUC", "Near-default CV ROC-AUC"]] + [[r.Model, "no limit" if pd.isna(r.max_depth) else int(r.max_depth), int(r.min_samples_leaf), int(r.n_estimators), f3(r.best_CV_AUC), f3(r.default_CV_AUC)] for r in bp.itertuples()], [48, 22, 28, 24, 24, 24]), Spacer(1, 6),
          fig("09_grid_search.png", 170, "Figure 9. Cross-validated ROC-AUC across the grid (averaged over the number of trees)."),
          P("10.1 Over- and underfitting", H2), fig("10_validation_curves.png", 170, "Figure 10. Validation curves: training versus cross-validated ROC-AUC as tree depth grows."),
          P("A model that is too simple underfits (low scores on both curves: depth 1 in the Paper-Billed Card Users panel) and one that is too flexible overfits (training near 1.0 while the cross-validated score slips). The segment models show a small gap that widens with depth; the global model, with six times more data per model, stays almost flat. Shallow trees with at least three customers per leaf are therefore the safer choice."),
          P("10.2 What tuning changed", H2),
          table([["Segment", "Change in ROC-AUC", "Change in F1", "Change in recall", "Change in precision"]] + [[r["Segment"], f"{r['roc_auc']:+.3f}", f"{r['f1']:+.3f}", f"{r['recall']:+.3f}", f"{r['precision']:+.3f}"] for r in R["tuning_effect"]], [54, 28, 28, 30, 30]), Spacer(1, 4),
          P("Tuning (inside nested cross-validation, so these are honest estimates) leaves ROC-AUC essentially unchanged but shifts the balance: recall rises in every segment and precision usually falls, because shallower, smoother trees flag more borderline customers. For retention, where a missed churner costs more than an unneeded phone call, that is a sensible trade.")]

    # 11 importance
    S += [P("11. What drives churn?", H1), fig("11_feature_importance.png", 170, "Figure 11. Permutation importance by segment (drop in ROC-AUC when a feature is shuffled) and for the global model."),
          P("<b>Tenure dominates in every segment</b>: shuffling it removes 0.36 to 0.47 of ROC-AUC, while every other feature removes less than 0.03. Contract type (month-to-month) and monthly charge follow far behind. Payment method and paperless billing, the features that <i>define</i> the segments, carry almost no predictive weight. The consequence is direct: segments tell us <i>whom we can reach and how</i>, not <i>who will leave</i>. That is why separate models do not beat the global one, and why the core retention actions are the same for all segments."),
          table([["Feature", "Importance range across segments (permutation)"]] + [[k, f"{min(v for kk, v in r.items() if kk != 'index'):.3f} to {max(v for kk, v in r.items() if kk != 'index'):.3f}"] for r in R["permutation_importance"] for k in [r["index"]] if k in ("Tenure", "MonthlyCharges", "Contract_Month-to-month")], [60, 110]) if False else Spacer(1, 1)]

    # 12 impact
    S += [P("12. Business impact", H1),
          P(f"The economics assume that every customer flagged as likely to churn receives a retention offer costing {IA['incentive_months']:g} month of their bill, that {pc(IA['save_rate'])} of contacted customers who really would have churned are saved, and that a saved customer keeps paying for {IA['horizon_months']} months. These assumptions are editable in the notebook and should be replaced by pilot results. Flagging uses the 0.5 threshold on out-of-fold predictions, averaged over the 3 repeats."),
          table([["Segment", "Strategy", "Flagged", "Churners reached", "Cost", "Revenue saved", "Net benefit", "ROI"]] + [[r.Segment, r.Strategy.replace(" (no model)", ""), f"{r.flagged:.0f}", f"{r.true_churners_flagged:.0f}", n0(r.cost), n0(r.revenue_saved), n0(r.net_benefit), f"{r.roi:.1f}x"] for r in impact.itertuples()], [34, 36, 16, 18, 16, 20, 18, 12]), Spacer(1, 6),
          fig("12_business_impact.png", 130, "Figure 12. Annual net benefit by targeting strategy."),
          P(f"Contacting every customer loses money in every segment because only about one customer in nine would have left. Targeting with the global model earns <b>{n0(imp(ALL, GT, 'net_benefit'))}</b> net a year (ROI {imp(ALL, GT, 'roi'):.1f}x) by reaching about {imp(ALL, GT, 'true_churners_flagged'):.0f} of the {R['n_churned']} churners while contacting only about {imp(ALL, GT, 'flagged'):.0f} customers. Per-segment models earn slightly less in total ({n0(imp(ALL, ST, 'net_benefit'))}) because they reach fewer churners."),
          P("12.1 Sensitivity to the save rate", H2),
          table([["Save rate", "Net benefit (global model)", "ROI"]] + [[pc(r.save_rate), n0(r.net_benefit), f"{r.roi:.1f}x"] for r in sens.itertuples()], [40, 60, 30]), Spacer(1, 4),
          P("The programme breaks even at a save rate of roughly 10% and returns about 0.9x net at 20%. The result therefore depends on a number nobody has measured yet, which is why the recommended first step is a controlled pilot.")]

    # 13 strategies
    S += [P("13. Segment strategies and recommendations", H1),
          P("The drivers of churn are shared, so the <b>core playbook</b> is the same for every segment: onboarding calls and check-ins through the first year (months 1, 3, 6, 9), a contract-conversion offer for month-to-month customers, and a bill review for new customers on high plans. The segments decide <b>how and where</b> to deliver it."),
          table([["Segment", "Priority and why", "Tailored actions", "Rationale"]] + [[s, f"{STRAT[s][0]}. Churn {prof.loc[s, 'Churn_rate_%']:.0f}%, {prof.loc[s, 'Churners']:.0f} churners, {prof.loc[s, 'Churned_MRR_share_%']:.0f}% of lost revenue.", STRAT[s][1], STRAT[s][2]] for s in SEGS], [32, 40, 56, 42]), Spacer(1, 6),
          P("13.1 Recommendations", H2)] + B(["<b>Adopt the global model as the scoring engine</b> (weekly scores; start with customers above the 0.5 threshold, widening towards 0.3 to catch more churners if capacity allows).", "<b>Run the shared first-year playbook for all segments</b>, since new customers on month-to-month contracts are at risk everywhere.",
          "<b>Tailor delivery by segment</b> as in the table; do not spend more per customer in a segment merely because its churn rate looks higher, since the differences are not statistically proven.", "<b>Prioritise by lost revenue:</b> Electronic-Check Payers account for the largest share of revenue lost to churn, followed by Digital Card Users.",
          "<b>Treat payment-channel changes as hypotheses to test.</b> Moving customers to automatic payment is plausible but not shown to cause lower churn in this data; test it in the pilot.", "<b>Improve the data</b>: product usage, support contacts, age, region and sign-up channel would allow genuine behavioural segments."])

    # 14 roadmap
    S += [P("14. Implementation roadmap, KPIs and risks", H1),
          table([["Phase", "Timing", "Activities", "Output"], ["Mobilise", "Weeks 1-4", "Name an owner; approve incentive budget; schedule the weekly scoring job; fix the TotalCharges data feed; define KPIs", "Scoring pipeline, baseline KPIs"],
                 ["Pilot", "Weeks 5-12", "Launch the playbook for flagged customers with a 20% randomly held-out control group; segment-specific channels; measure save rate", "Measured save rate and ROI"], ["Scale", "Weeks 13-24", "Extend to all flagged customers; tune thresholds and incentive size; retrain the model with new churn data", "Full roll-out"],
                 ["Review", "Month 7 onward", "Quarterly model and segment review; test whether richer data reveals real segments", "Quarterly retention review"]], [22, 24, 88, 36]), Spacer(1, 6),
          table([["KPI", "Definition", "Baseline"], ["First-year churn", "Churned first-year customers / first-year customers", "63% in this data"], ["Save rate", "Contacted at-risk customers who stay, relative to control", "Unknown: assumed 30%"], ["Model recall and precision", "Share of churners caught; share of flags that are right", f"{M(ALL, GT, 'recall'):.2f} / {M(ALL, GT, 'precision'):.2f}"], ["Net benefit", "Revenue saved minus offer cost", f"{n0(imp(ALL, GT, 'net_benefit'))} (assumption-based)"]], [44, 84, 42]), Spacer(1, 6),
          table([["Risk", "Mitigation"], ["Save rate far below 30%", "Pilot with control; stop or reduce incentives if the break-even save rate (about 10%) is not met"], ["Model drift as customer mix changes", "Quarterly retraining; monitor recall; keep the simple rule (first year, month-to-month) as fallback"], ["Small sample overstates confidence", "Re-run on the full customer base before scaling; report intervals"], ["Over-contacting customers", "Cap contacts per customer; use risk tiers"]], [60, 110])]

    # 15 limits + repro
    S += [P("15. Limitations", H1)] + B([f"<b>Few churners.</b> {R['n_churned']} churn events in total (10 to 18 per segment); metrics for individual segments are noisy and differences of a few points are not meaningful.", "<b>Weak natural structure.</b> Silhouette values are modest and the segments mainly mirror payment and billing columns; no hidden behavioural customer types were found.",
          "<b>Design choices were influenced by feasibility.</b> Clustering inputs were chosen partly so that each segment has enough churners to model (labels were not used to form clusters, but modelling needs shaped the choice). Other defensible segmentations would give different groups.", "<b>Synthetic-looking data.</b> Evenly spread, independent columns and no churn after month 12 are unusual in real data.",
          "<b>Assumption-based economics.</b> Save rate, offer cost and horizon are not measured; results should be treated as scenarios.", "<b>Unreliable TotalCharges</b> was excluded; fixing it could add useful billing features."]) + [
          P("16. Reproducibility", H1), P("The notebook reproduces every number here. Slow steps (nested cross-validation, grid searches) are cached in <font face='Courier'>cache/</font>; deleting that folder recomputes everything in roughly 20 minutes on one CPU. All random seeds are 42."),
          P("pip install -r requirements.txt<br/>jupyter nbconvert --to notebook --execute --inplace customer_segmentation.ipynb<br/>python src/build_docs.py     # rebuilds segment_profiles.md and this PDF", CODE),
          table([["File", "Purpose"], ["customer_segmentation.ipynb", "Complete analysis, Days 1 to 7"], ["segmentation_data.csv", "Original data plus segment, other cluster labels, out-of-fold churn risk and risk tier"], ["segment_profiles.md", "Profile of each segment"], ["model_evaluation_results.csv", "All metrics for every model and segment (mean and standard deviation over repeats)"],
                 ["business_recommendations.pdf", "This report"], ["models/segmentation_bundle.joblib", "Segment assigner plus the tuned segment and global models for scoring new customers"], ["src/", "Helper module, cached-job scripts and documentation builders"]], [60, 110])]
    d.multiBuild(S)

# ======================================================================= segment_profiles.md
def build_md():
    L = []; a = L.append
    a("# Segment Profiles\n")
    a(f"Customer Segmentation & Prediction | K-Means, k = {R['K']} | {R['n_rows']} customers | segments are defined by monthly spend, seniority, paperless billing and payment method. Tenure and contract were **not** used for clustering and act as predictors inside each segment.\n")
    a("> **Reading note.** The data has no strong natural clusters: segments mainly mirror payment and billing columns, they do not differ significantly in spend, tenure or age mix, and their churn rates are not significantly different "
      f"(chi-square p = {tests['Churn rate differs by segment (chi-square p)']:.2f}). Treat them as practical groupings for tailoring outreach.\n")
    a("## Overview\n")
    a("| Segment | Customers | Share | Avg monthly charge | Avg tenure (months) | Senior | Paperless | Churners | Churn rate (95% interval) | Share of lost revenue |\n|---|---|---|---|---|---|---|---|---|---|")
    for s in SEGS:
        ci = R["churn_ci"][s]; a(f"| {s} | {prof.loc[s, 'Customers']:.0f} | {prof.loc[s, 'Share_%']:.0f}% | {prof.loc[s, 'Avg_monthly_charge']:.0f} | {prof.loc[s, 'Avg_tenure_months']:.0f} | {prof.loc[s, 'Senior_%']:.0f}% | {prof.loc[s, 'Paperless_%']:.0f}% | {prof.loc[s, 'Churners']:.0f} | {prof.loc[s, 'Churn_rate_%']:.1f}% ({ci[0]*100:.1f}% to {ci[1]*100:.1f}%) | {prof.loc[s, 'Churned_MRR_share_%']:.0f}% |")
    a("\n![Segment profiles](figures/05_segment_profiles.png)\n")
    desc = {"Bank-Transfer Regulars": "Pay by bank transfer; paperless billing is split about half and half. The steadiest base and the lowest churn.", "Electronic-Check Payers": "Pay manually by electronic cheque and carry the highest average bill. The largest segment and the largest source of lost revenue.",
            "Paper-Billed Card Users": "Pay by credit card but still receive paper bills. Second-smallest segment, mid-level churn.", "Digital Card Users": "Pay by credit card with paperless billing. The smallest segment and the highest churn rate, though with a wide interval."}
    for s in SEGS:
        a(f"## {s}\n"); a(f"**{prof.loc[s, 'Customers']:.0f} customers ({prof.loc[s, 'Share_%']:.0f}%)**. {desc[s]}\n")
        a("| Measure | Value |\n|---|---|")
        for lab, col, fm in [("Average monthly charge", "Avg_monthly_charge", "{:.0f}"), ("Average tenure (months)", "Avg_tenure_months", "{:.0f}"), ("Senior customers", "Senior_%", "{:.0f}%"), ("Paperless billing", "Paperless_%", "{:.0f}%"), ("Month-to-month contracts", "Month_to_month_%", "{:.0f}%"), ("One-year contracts", "One_year_%", "{:.0f}%"), ("Two-year contracts", "Two_year_%", "{:.0f}%"), ("Churn rate", "Churn_rate_%", "{:.1f}%"), ("Share of monthly revenue", "MRR_share_%", "{:.0f}%"), ("Share of revenue lost to churn", "Churned_MRR_share_%", "{:.0f}%")]:
            a(f"| {lab} | {fm.format(prof.loc[s, col])} |")
        a(f"\n**Churn model (tuned Random Forest, nested cross-validation):** accuracy {pc(M(s, ST, 'accuracy'), 1)}, precision {f2(M(s, ST, 'precision'))}, recall {f2(M(s, ST, 'recall'))}, F1 {f2(M(s, ST, 'f1'))}, ROC-AUC {f2(M(s, ST, 'roc_auc'))} ({int(M(s, ST, 'churners'))} churners). Global model on the same customers: F1 {f2(M(s, GT, 'f1'))}, ROC-AUC {f2(M(s, GT, 'roc_auc'))}.\n")
        a("**Decision-tree rules (depth 3):**\n\n```\n" + R["tree_rules"][s].strip() + "\n```\n")
        a(f"**Priority:** {STRAT[s][0]}.\n\n**Tailored actions:** {STRAT[s][1]}.\n\n**Why:** {STRAT[s][2]}\n")
        a(f"**Retention economics (global model targeting, assumptions in the report):** contact {imp(s, GT, 'flagged'):.0f} customers, reach {imp(s, GT, 'true_churners_flagged'):.0f} of {prof.loc[s, 'Churners']:.0f} churners, net benefit {n0(imp(s, GT, 'net_benefit'))} a year (ROI {imp(s, GT, 'roi'):.1f}x).\n")
    a("## What is the same in every segment\n")
    a("Tenure is by far the strongest predictor in all four segment models (shuffling it removes 0.37 to 0.47 of ROC-AUC; every other feature less than 0.03). Churn is a first-year phenomenon in all segments, and month-to-month contracts and higher bills add risk inside the first year. The core retention playbook (onboarding, contract conversion, early bill review) is therefore shared; the segments determine the delivery channel and incentive.\n")
    a("## Method notes\n")
    a(f"- K-Means on standardised monthly charge, senior flag, paperless billing and payment method; k = {R['K']} chosen by stability, minimum churners per segment (10) and granularity (see report Section 4). Ward hierarchical clustering gives the identical partition; DBSCAN was unsuitable.\n- Names are assigned automatically from each cluster's dominant payment method and paperless share (`name_segments` in `src/segmentation.py`).\n- Segment membership for new customers: `SegmentAssigner` in `models/segmentation_bundle.joblib`.\n")
    (ROOT/"segment_profiles.md").write_text("\n".join(L), encoding="utf-8")

if __name__ == "__main__":
    build_pdf(); build_md(); print("docs built")
