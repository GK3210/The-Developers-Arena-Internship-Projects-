"""Builds the documentation from reports/results.json: preprocessing_report.md, feature_engineering_documentation.md and
reports/preprocessing_pipeline_report.pdf (15 pages)."""
import json, pathlib, sys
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
sys.path.insert(0, str(ROOT/"src"))
from preprocessing import FeatureEngineer
R = json.loads((ROOT/"reports/results.json").read_text()); FIG = ROOT/"figures"
df = pd.read_csv(ROOT/"churn_data.csv")
fe_full = FeatureEngineer().fit(df.drop(columns="Churn")).transform(df.drop(columns="Churn"))

n0 = lambda x: f"{x:,.0f}"; f3 = lambda x: f"{x:.3f}"; f4 = lambda x: f"{x:.4f}"; pc = lambda x, d=0: f"{x*100:.{d}f}%"
T, TB, TT = R["test"], R["test_baseline"], R["threshold_tuned"]
cvm = {m["Model"]: m for m in R["cv_models"]}
gains, ranks = R["fe_gain"]["gains"], R["selection_ranks"]
cat = {c["name"]: c for c in R["fe_catalog"]}
enc = pd.DataFrame(R["encoding_cv"]).pivot(index="Encoding", columns="Model", values="CV_AUC")
sg = pd.DataFrame(R["scaler_model_cv"]).T
conf, conf_t = R["confusion"], TT["confusion"]

# ============================================================== PDF helpers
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
def fig(name, w=160, cap=None, maxh=None):
    im = PI.open(FIG/name); r = im.height/im.width; h = w*r
    if maxh and h > maxh: w = maxh/r; h = maxh
    out = [Image(str(FIG/name), width=w*mm, height=h*mm)]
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
    c.setFont("Helvetica-Bold", 9); c.drawString(18*mm, h-7.6*mm, "Preprocessing and Pipeline Report"); c.setFont("Helvetica", 8.5); c.drawRightString(w-18*mm, h-7.6*mm, "Gautam Kurpatwar  |  Customer Churn Prediction")
    c.setFillColor(GREY); c.drawCentredString(w/2, 9*mm, f"Page {d.page}"); c.restoreState()
class Doc(BaseDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == "h1": self.notify("TOCEntry", (0, fl.getPlainText(), self.page))

# ============================================================== PDF
def build_pdf():
    d = Doc(str(ROOT/"reports/preprocessing_pipeline_report.pdf"), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=16*mm,
            title="Preprocessing and Pipeline Report - Customer Churn Prediction", author="Gautam Kurpatwar")
    fr = Frame(d.leftMargin, d.bottomMargin, d.width, d.height, id="f")
    d.addPageTemplates([PageTemplate(id="cover", frames=[fr], onPage=lambda c, dd: None), PageTemplate(id="body", frames=[fr], onPage=deco)])
    S = [Spacer(1, 50*mm), P("Customer Churn Prediction", ParagraphStyle("ct", parent=H1, fontSize=32, leading=38, alignment=0)),
         P("Preprocessing, feature engineering and pipeline report: encoding, scaling, outliers, new features, selection and an end-to-end scikit-learn pipeline", ParagraphStyle("cs", parent=BODY, fontSize=14, leading=19, textColor=TEAL, alignment=0)), Spacer(1, 12*mm),
         table([["Project", "Customer Churn Prediction (data preprocessing and feature engineering)"], ["Author", "Gautam Kurpatwar"], ["Dataset", f"churn_data.csv: {R['n_rows']} customers, {R['n_cols']} columns, churn rate {pc(R['churn_rate'], 1)}"],
                ["Encodings", "Label, ordinal, one-hot, frequency, target"], ["Scalers", "Min-Max, Standard, Robust"], ["Outlier methods", "IQR rule, Z-score; capping, removal, log transform"], ["Engineered features", "12 (ratios, flags, bins, interactions, transformation)"],
                ["Code", "churn_prediction_pipeline.ipynb and src/preprocessing.py"]], [34, 136], header=False), NextPageTemplate("body"), PageBreak(), P("Contents", H1)]
    toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t0", fontName="Helvetica", fontSize=11, leading=21)]; S += [toc, PageBreak()]

    # 1 intro
    S += [P("1. Introduction and requirements", H1),
          P("Raw customer records rarely go straight into a model: categories must become numbers, features sit on different scales, extreme values can distort learning, and the most useful signals are often <i>combinations</i> of existing columns. This project builds a documented, reproducible preprocessing pipeline for customer-churn prediction and tests every choice with cross-validation instead of assuming it helps."),
          P("1.1 Requirement checklist", H2),
          table([["Requirement", "What was done", "Where"], ["At least 3 encoding methods", "5 compared: label, ordinal, one-hot, frequency, target. Pipeline uses one-hot, ordinal and label (0/1)", "Section 3"],
                 ["2 scaling techniques", "3 compared: Min-Max, Standard, Robust, across 4 algorithms", "Section 4"], ["Outlier detection", "IQR and Z-score; handling by capping, removal, log transform compared", "Section 5"],
                 ["5+ engineered features", "12 created, each tested for added value", "Section 6"], ["Feature selection", "Correlation, ANOVA F, mutual information, forest importance, L1, RFE, plus a consensus rank", "Section 7"],
                 ["Complete preprocessing pipeline", "One scikit-learn Pipeline: raw row in, churn probability out; saved and reloaded", "Section 8"], ["Document all steps", "This report, preprocessing_report.md and feature_engineering_documentation.md", "All"]], [48, 96, 26]),
          Spacer(1, 6), P("1.2 Principles followed", H2)] + B(["<b>No leakage.</b> Every quantity learned from data (encoders, scalers, outlier fences, the high-bill cut-off, the selector) is fitted on training data only, inside the pipeline, so cross-validation and the test set stay honest.",
          f"<b>One split, made once.</b> {R['n_train']} training and {R['n_test']} test customers (stratified, seed 42). The test set was used for a single final evaluation.", "<b>Evidence over habit.</b> Where a conventional choice lost to an alternative in cross-validation (for example ordinal encoding of Contract), the evidence won.",
          "<b>Report what did not help.</b> Several engineered features and the outlier removal step made things worse; the report says so."]) + [
          P(f"<b>Headline result.</b> Cross-validated ROC-AUC rises from {f3(cvm['Baseline: raw features only (logistic)']['auc'])} (raw features, logistic regression) to {f3(cvm['Logistic regression (L2)']['auc'])} with the engineered pipeline, and the selected random forest scores {f3(cvm['Random forest']['auc'])}. On the held-out test set it reaches ROC-AUC {f3(T['ROC_AUC'])}. One honest caveat runs through the report: in this dataset, tenure nearly separates churners from stayers, so scores are very high and feature engineering has limited room to improve them (Section 10).", CALL)]

    # 2 data
    S += [P("2. Data understanding", H1),
          P(f"The file contains {R['n_rows']} customers and {R['n_cols']} columns: CustomerID (identifier), Tenure (months), MonthlyCharges, TotalCharges, Contract, PaymentMethod, PaperlessBilling, SeniorCitizen and the target Churn. There are no missing values ({R['missing']}) and no duplicates ({R['duplicates']}), so no imputation or de-duplication was needed."),
          table([["Column", "Type", "Role", "Notes"], ["CustomerID", "Text", "Identifier", "Dropped: no predictive meaning"], ["Tenure", "Integer", "Numeric", "1 to 71 months"], ["MonthlyCharges", "Integer", "Numeric", "20 to 199"],
                 ["TotalCharges", "Integer", "Numeric", f"Unreliable: matches Tenure x Monthly within 10% for only {pc(R['totalcharges_consistent'], 1)} of rows"], ["Contract", "Category", "Nominal (3)", "Month-to-month, One year, Two year"],
                 ["PaymentMethod", "Category", "Nominal (3)", "Credit Card, Electronic Check, Bank Transfer"], ["PaperlessBilling", "Category", "Binary", "Yes / No"], ["SeniorCitizen", "Integer", "Binary flag", "0 / 1"], ["Churn", "Integer", "Target", f"1 = churned ({R['n_churned']} customers, {pc(R['churn_rate'], 1)})"]], [34, 20, 28, 88]),
          Spacer(1, 6), fig("01_churn_distribution.png", 165, "Figure 1. Class balance (left) and the distributions of Tenure and MonthlyCharges by churn."),
          P(f"<b>Class imbalance.</b> Only {pc(R['churn_rate'], 1)} of customers churned, so a model that predicts \"nobody churns\" would be {pc(1-R['churn_rate'], 0)} accurate and useless. Accuracy is therefore not used to judge models; ROC-AUC, average precision, recall, precision and F1 are. Models use balanced class weights."),
          fig("02_churn_by_category.png", 168, "Figure 2. Churn rate by contract, payment method, paperless billing and senior status."),
          P(f"Month-to-month customers churn most. Every churner has tenure of {R['max_churn_tenure']} months or less, which foreshadows how dominant tenure is for prediction. <b>TotalCharges</b> should equal roughly tenure times the monthly bill but does not, so features built from it must be treated with suspicion.")]

    # 3 encoding
    S += [P("3. Handling categorical data", H1),
          P("Models need numbers, but how a category is turned into a number changes what the model can learn. Five encodings were implemented and compared."),
          table([["Encoding", "How it works", "Best for", "Risk"], ["Label", "Each category gets an integer (alphabetical)", "Binary columns, targets", "Invents an order for nominal data"], ["Ordinal", "Integers in a chosen, meaningful order", "Truly ordered categories (TenureGroup)", "Assumes equal spacing between levels"],
                 ["One-hot", "One 0/1 column per category", "Nominal data with few categories", "Many columns when cardinality is high"], ["Frequency", "Category replaced by its share of customers", "High-cardinality columns", "Different categories with equal frequency collide"],
                 ["Target", "Category replaced by smoothed churn rate (cross-fitted)", "High-cardinality columns", "Target leakage if not cross-fitted"]], [24, 54, 48, 44]),
          Spacer(1, 6), P("3.1 Which encoding is best?", H2),
          P("To make the encoding choice matter, models were built on <font face='Courier'>Contract</font> and <font face='Courier'>MonthlyCharges</font> only (no tenure, which would swamp the effect). Cross-validated ROC-AUC on the training set:"),
          table([["Encoding", "Logistic regression", "Decision tree (depth 3)"]] + [[k, f4(enc.loc[k, "Logistic regression"]), f4(enc.loc[k, "Decision tree (depth 3)"])] for k in enc.index], [60, 55, 55]), Spacer(1, 4),
          fig("03_encoding_comparison.png", 120, "Figure 3. Encoding choice matters for the linear model, much less for the tree."),
          P(f"For logistic regression <b>one-hot is best ({f3(enc.loc['One-hot', 'Logistic regression'])})</b>; ordinal ({f3(enc.loc['Ordinal (explicit order)', 'Logistic regression'])}) and target encoding ({f3(enc.loc['Target (cross-fitted)', 'Logistic regression'])}) are lower, and arbitrary label codes ({f3(enc.loc['Label (arbitrary codes)', 'Logistic regression'])}) or frequency encoding ({f3(enc.loc['Frequency', 'Logistic regression'])}) are worst. Ordinal encoding assumes equal gaps between contract lengths, but churn is not ordered that way (month-to-month 21%, one-year 4%, two-year 7%). The tree is almost indifferent."),
          P("<b>Decision:</b> one-hot for <font face='Courier'>Contract</font> and <font face='Courier'>PaymentMethod</font>; ordinal for <font face='Courier'>TenureGroup</font> (levels truly ordered); label encoding (0/1) for the binary <font face='Courier'>PaperlessBilling</font>. Unseen categories at prediction time are ignored safely (all-zero one-hot row).", CALL)]

    # 4 scaling
    S += [P("4. Feature scaling", H1),
          P("Features such as TotalCharges (thousands) and SeniorCitizen (0 or 1) live on very different scales. Scaling matters for models that use distances or penalised coefficients."),
          table([["Method", "Formula", "Result range", "Sensitive to outliers?"], ["Min-Max normalisation", "(x - min) / (max - min)", "0 to 1", "Yes: one extreme value squeezes the rest"], ["Standardisation", "(x - mean) / std", "mean 0, std 1", "Somewhat (mean and std move)"], ["Robust scaling", "(x - median) / IQR", "median 0", "No"]], [38, 44, 30, 58]),
          Spacer(1, 6), fig("04_scaler_distributions.png", 168, "Figure 4. Scaling changes the range, not the shape: the skewed ratio feature (bottom row) stays skewed."),
          P("4.1 Effect on model performance", H2),
          table([["Algorithm", "No scaling", "Min-Max", "Standard", "Robust"]] + [[k] + [f4(sg.loc[k, c]) for c in ["none", "minmax", "standard", "robust"]] for k in sg.index], [46, 31, 31, 31, 31]), Spacer(1, 4),
          fig("05_scaler_by_model.png", 105, "Figure 5. Cross-validated ROC-AUC for every scaler-algorithm combination."),
          P(f"Scaling is essential for <b>KNN</b> ({f3(sg.loc['KNN (k=15)', 'none'])} unscaled versus {f3(sg.loc['KNN (k=15)', 'minmax'])} with Min-Max) and <b>SVM</b> ({f3(sg.loc['SVM (RBF)', 'none'])} versus about 0.985), helpful for logistic regression, and irrelevant for the random forest. Min-Max is marginally ahead, Standard and Robust are close, and for logistic regression the gaps are within cross-validation noise. <b>Decision:</b> Standard scaling is the default (the convention for regularised linear models, and the final random forest does not depend on it); switching is a one-argument change (<font face='Courier'>scaler='minmax'</font>). Scalers are fitted on training data only.", BODY)]

    # 5 outliers
    S += [P("5. Outlier detection and handling", H1),
          P("<b>IQR rule:</b> a value is an outlier if it lies below Q1 − 1.5·IQR or above Q3 + 1.5·IQR. <b>Z-score rule:</b> a value is an outlier if it lies more than 3 standard deviations from the mean. The IQR rule is robust to the outliers themselves; the Z-score rule assumes a roughly bell-shaped distribution."),
          P("5.1 Detection results (training set)", H2),
          table([["Feature", "Origin", "Skew", "IQR outliers", "Z > 3 outliers", "Churn rate inside IQR outliers"]] + [[o["feature"], o["origin"], f"{o['skew']:.2f}", o["IQR_outliers"], o["Z>3_outliers"], "-" if o["churn_rate_in_IQR_outliers"] is None or o["churn_rate_in_IQR_outliers"] != o["churn_rate_in_IQR_outliers"] else pc(o["churn_rate_in_IQR_outliers"], 0)] for o in R["outlier_table"]], [40, 22, 18, 26, 28, 36]),
          Spacer(1, 4), fig("06_outlier_boxplots.png", 148, "Figure 6. Boxplots: raw columns are clean; engineered ratios are heavy-tailed."),
          P(f"The three raw numeric columns contain <b>no outliers</b> by either rule. To confirm the detectors work, five extreme bills were injected into a copy of the data: IQR caught {R['injected']['iqr']} of 5 and Z-score {R['injected']['z']} of 5, with no false alarms. The engineered ratio features, however, have many outliers, because dividing by a small tenure produces very large values for brand-new customers."),
          P("5.2 Are these outliers errors? No: they are the customers we care about", H2),
          fig("07_outliers_are_signal.png", 150, "Figure 7. ChargePerTenureMonth is extreme only for customers in their first months, and those customers churn."),
          P(f"For ChargePerTenureMonth, {R['outlier_story']['n_outliers']} customers ({pc(R['outlier_story']['pct_rows'], 0)}) are IQR outliers. Their median tenure is {R['outlier_story']['median_tenure_in']:.1f} months versus {R['outlier_story']['median_tenure_out']:.0f} for the rest, <b>{pc(R['outlier_story']['churn_in'], 0)} of them churn versus {pc(R['outlier_story']['churn_out'], 0)} of everyone else</b>, and together they hold {pc(R['outlier_story']['share_of_all_churners'], 0)} of all churners. Deleting them would delete the signal."),
          P("5.3 Handling strategies compared", H2),
          table([["Strategy", "CV ROC-AUC"]] + [[k, f4(v)] for k, v in R["outlier_strategies"].items()], [120, 50]), Spacer(1, 4),
          P(f"<b>Removing outlier rows is clearly harmful</b>: it discards {pc(R['row_removal']['rows_removed'], 0)} of the rows and {pc(R['row_removal']['churners_removed'], 0)} of the churners, and AUC collapses. <b>Capping at the IQR fences</b> keeps every customer and gives the best score ({f4(R['outlier_strategies']['Cap at IQR fences (1.5)'])}, a small gain over doing nothing). A log transform is a documented alternative that cuts skew sharply (for example ChargePerTenureMonth from {R['log_skew']['ChargePerTenureMonth']['raw_skew']:.1f} to {R['log_skew']['ChargePerTenureMonth']['log1p_skew']:.1f}). <b>Decision:</b> cap the five skewed engineered features with an IQR capper fitted on training data; leave the raw columns alone.", CALL)]

    # 6 FE
    S += [P("6. Feature engineering", H1),
          P("Twelve features were created from existing columns using combinations, ratios, differences, transformations, binning, flags and interactions. All are produced by the <font face='Courier'>FeatureEngineer</font> transformer; the only learned quantity is the high-bill cut-off (75th percentile of MonthlyCharges), taken from training data."),
          table([["Feature", "Type", "Formula", "Idea"]] + [[c["name"], c["family"], c["formula"], c["why"]] for c in R["fe_catalog"]], [34, 22, 48, 66]), Spacer(1, 6),
          fig("08_engineered_by_churn.png", 145, "Figure 8. Engineered numeric features, churned versus stayed (log scale where skewed)."),
          P("6.1 Flag features and churn", H2),
          table([["Flag", "Churn rate when 0", "Churn rate when 1", "Customers with flag = 1"]] + [[k, pc(v["rate when 0"], 1), pc(v["rate when 1"], 1), int(v["customers with 1"])] for k, v in R["flag_rates"].items()], [48, 40, 40, 42]),
          Spacer(1, 4), P(f"<b>NewMonthToMonth</b> is striking: every training customer with the flag churned ({pc(R['flag_rates']['NewMonthToMonth']['rate when 1'], 0)}) versus {pc(R['flag_rates']['NewMonthToMonth']['rate when 0'], 1)} of the rest. <b>IsNewCustomer</b> is nearly as strong. IsHighCharge, IsAutoPay and SeniorMonthToMonth are weak or moderate. This feature was designed after exploring this same dataset in an earlier analysis, so it carries a small element of hindsight, discussed in Section 10."),
          P("6.2 Did each feature actually help?", H2),
          P(f"Each engineered feature was added, one at a time, to a logistic regression on the raw columns (baseline cross-validated AUC {f4(R['fe_gain']['base_auc'])}); adding all twelve gives {f4(R['fe_gain']['all_auc'])}."),
          table([["Feature added", "AUC change"]] + [[k, f"{v:+.4f}"] for k, v in gains.items()], [80, 40]), Spacer(1, 4),
          P("The features that help encode <b>newness and commitment</b> (TenureGroup, IsNewCustomer, NewMonthToMonth). The billing-derived features built from TotalCharges (PaymentEfficiency, AvgMonthlySpend, LogTotalCharges) slightly <i>hurt</i>, which is what the unreliable TotalCharges column predicts. Engineering is a hypothesis to test, not a guarantee.", BODY)]

    # 7 selection
    S += [P("7. Feature selection", H1),
          P(f"After encoding there are {R['n_features_after_encoding']} candidate columns. Selection removes redundant and uninformative ones, which simplifies the model and reduces overfitting risk on a dataset with only {R['train_churners']} training churners."),
          P("7.1 Correlation analysis", H2), fig("09_correlation_analysis.png", 150, "Figure 9. Feature correlation matrix (left) and correlation of each feature with churn (right)."),
          P("Three redundancies stand out: " + "; ".join(f"<b>{a}</b> and <b>{b}</b> (r = {r:.2f})" for a, b, r in R["high_corr_pairs"]) + ". IsAutoPay is literally the mirror image of the Electronic Check indicator, a reminder that a \"new\" feature can simply restate an existing one."),
          P("7.2 Six methods, one consensus", H2),
          P("Univariate correlation and ANOVA F-test (linear association), mutual information (any association), random-forest importance (tree-based), L1 logistic coefficients (embedded selection) and recursive feature elimination (wrapper). Ranks were averaged into a consensus."),
          fig("10_selection_ranks.png", 125, "Figure 10. Rank of every feature under each method (1 = most useful)."),
          table([["Consensus top 6", "Mean rank"]] + [[k, f"{v['mean_rank']:.1f}"] for k, v in list(ranks.items())[:6]] + [["Consensus bottom 3", "Mean rank"]] + [[k, f"{v['mean_rank']:.1f}"] for k, v in list(ranks.items())[-3:]], [90, 40]), Spacer(1, 6),
          P("7.3 How many features are needed?", H2), fig("11_k_curve.png", 105, "Figure 11. Cross-validated AUC as the number of selected features grows (selection repeated inside every fold)."),
          P(f"AUC is flat from only two features upward ({f3(R['k_curve']['auc'][0])} at k = 2 versus {f3(R['k_curve']['all_features_auc'])} with all {R['n_features_after_encoding']}). An L1-regularised selector inside the pipeline keeps {len(R['selected_features'])} features ({', '.join(R['selected_features'])}) and scores {f3(R['k_curve']['l1_selector_auc'])}, the same as using everything. The selector is therefore an option in the pipeline rather than a necessity; the tree-based final model uses all features.")]

    # 8 pipeline
    S += [P("8. The complete preprocessing pipeline", H1),
          P("All steps are chained in a single scikit-learn <font face='Courier'>Pipeline</font>. A raw customer row goes in; a churn probability comes out. Because every step lives inside the pipeline, cross-validation re-fits encoders, scalers, fences and selectors on each training fold, which prevents leakage."),
          fig("12_pipeline_diagram.png", 168, "Figure 12. Pipeline architecture."),
          table([["Stage", "Component", "What it does", "Learned from training data"], ["1", "FeatureEngineer", "Drops CustomerID; adds 12 features", "High-bill threshold (75th percentile)"], ["2a", "Numeric: StandardScaler", "Scales Tenure, MonthlyCharges, TotalCharges, EstimatedLifetimeValue", "Mean and std"],
                 ["2b", "Skewed numeric: OutlierCapper then StandardScaler", "Caps at IQR fences, then scales 5 skewed features", "Fences, mean and std"], ["2c", "OrdinalEncoder", "TenureGroup in lifecycle order; PaperlessBilling 0/1", "Nothing (order is fixed)"],
                 ["2d", "OneHotEncoder", "PaymentMethod and Contract; unseen categories ignored", "Category list"], ["2e", "Passthrough", "Six 0/1 flags unchanged", "Nothing"], ["3", "Selector (optional)", "SelectFromModel with an L1 logistic regression", "Which features to keep"], ["4", "Model", "Logistic regression, random forest or gradient boosting", "Model parameters"]], [14, 50, 66, 40]),
          Spacer(1, 6), P("Using the pipeline takes four lines:"),
          P("import joblib, pandas as pd<br/>pipe = joblib.load('models/churn_pipeline.joblib')<br/>customers = pd.read_csv('new_customers.csv')       # same raw columns as churn_data.csv<br/>customers['churn_probability'] = pipe.predict_proba(customers)[:, 1]", CODE),
          P("<b>End-to-end test.</b> The fitted pipeline was saved, reloaded, and used on raw rows: predictions after reloading are identical to those before, a customer with an unseen payment method (\"Crypto\") is scored without error, and a single row is handled. The processed dataset (<font face='Courier'>data/churn_processed.csv</font>) and a scored customer list (<font face='Courier'>data/churn_risk_scores.csv</font>; in-sample, so illustrative) are written by the notebook.")]

    # 9 evaluation
    S += [P("9. Model evaluation", H1),
          P(f"Five pipelines were compared with 5-fold stratified cross-validation repeated 3 times on the {R['n_train']} training customers."),
          table([["Model", "ROC-AUC", "Avg precision", "F1", "Recall", "Precision"]] + [[m["Model"], f"{f4(m['auc'])} ± {m['auc_sd']:.3f}", f3(m["ap"]), f3(m["f1"]), f3(m["recall"]), f3(m["precision"])] for m in R["cv_models"]], [62, 30, 24, 16, 18, 20]), Spacer(1, 4),
          fig("13_model_comparison.png", 135, "Figure 13. Cross-validated ROC-AUC and average precision."),
          P(f"All four engineered pipelines beat the raw-feature baseline. A paired comparison on identical folds shows the engineered logistic regression ahead by <b>{R['paired']['mean_diff']:+.3f} AUC</b> (better in {R['paired']['folds_better']} of {R['paired']['n_folds']} folds; folds overlap, so the p-value of {R['paired']['p_value']:.1e} is indicative only). The <b>random forest</b> has the best AUC and average precision and was selected by cross-validation. Logistic regression catches more churners (higher recall) at the cost of many false alarms (lower precision); the forest is the opposite."),
          P("9.1 Test-set results", H2),
          table([["Metric", "Raw baseline (0.5)", "Final pipeline (0.5)", f"Final pipeline (tuned {TT['threshold']:.2f})"]] + [[k.replace("_", " "), f3(TB[k]), f3(T[k]), f3(TT["test"][k])] for k in ["ROC_AUC", "Avg_precision", "Precision", "Recall", "F1", "Accuracy"]], [40, 42, 44, 44]), Spacer(1, 4),
          fig("14_test_evaluation.png", 150, "Figure 14. Test-set ROC curve, precision-recall curve and confusion matrix at threshold 0.5."),
          P(f"The test set has only {R['test_churners']} churners, so every test number carries wide uncertainty. At the default 0.5 threshold the forest is precise but misses {conf[1][0]} of {R['test_churners']} churners. The threshold was therefore tuned on <i>training-set out-of-fold</i> predictions (maximising F2, which favours recall), giving <b>{TT['threshold']:.2f}</b>; applied once to the test set it catches {conf_t[1][1]} of {R['test_churners']} churners with {conf_t[0][1]} false alarm. Choosing the threshold from the test set itself would have been a leak."),
          fig("11_k_curve.png", 1, None) if False else Spacer(1, 1)]

    # 10 limitations
    S += [P("10. Honest assessment and limitations", H1),
          P("10.1 The model is mostly a tenure detector", H2),
          P(f"As an ablation, every tenure-derived feature was removed and the model re-evaluated: cross-validated AUC drops from <b>{f3(R['ablation']['with_tenure_auc'])} to {f3(R['ablation']['no_tenure_auc'])}</b>. Monthly charges, contract, payment method and senior status together predict churn only modestly. In this dataset every churner has under a year of tenure, so tenure (or anything built from it) does most of the work, and the headroom for feature engineering is small."),
          P("10.2 Other limitations", H2)] + B([f"<b>Small sample.</b> {R['n_churned']} churners in total ({R['train_churners']} in training, {R['test_churners']} in the test set). Differences of 0.01 AUC are within noise, and test metrics can swing with one customer.",
          "<b>Possible hindsight in feature design.</b> NewMonthToMonth and IsNewCustomer were suggested by exploring this dataset earlier. All thresholds and statistics are learned inside cross-validation, so there is no mechanical leakage, but the <i>idea</i> came from seeing the data. On genuinely new data expect slightly lower scores.",
          "<b>Unreliable TotalCharges.</b> The billing-derived features (PaymentEfficiency, BillingGap, AvgMonthlySpend) inherit this problem and add noise; they would deserve a data fix before use.", "<b>Data appears synthetic.</b> Clean, regular values and zero churn after month 12 are rare in real data. Treat the numbers as a demonstration of method.",
          "<b>Churn is a point-in-time flag.</b> Without sign-up and exit dates, time-to-churn (survival) modelling is not possible.", "<b>Class imbalance was handled with class weights only.</b> Resampling (for example SMOTE) was not tried; with so few churners it could create unrealistic synthetic customers."])

    # 11 decision log
    S += [P("11. Decision log", H1),
          table([["Step", "Options considered", "Decision", "Evidence"],
                 ["Contract encoding", "Label, ordinal, one-hot, frequency, target", "One-hot", f"LR CV AUC {f3(enc.loc['One-hot', 'Logistic regression'])} vs {f3(enc.loc['Ordinal (explicit order)', 'Logistic regression'])} (ordinal)"],
                 ["TenureGroup encoding", "Ordinal, one-hot", "Ordinal", "Levels genuinely ordered"], ["PaperlessBilling encoding", "Label 0/1, one-hot", "Label (0/1)", "Binary column: equivalent, one fewer column"],
                 ["Scaler", "Min-Max, Standard, Robust", "Standard (configurable)", "Gaps small; forest unaffected; convention for regularised models"], ["Outliers in raw columns", "IQR, Z-score", "None found; no action", "0 flagged by either rule"],
                 ["Outliers in engineered ratios", "Keep, cap (IQR / Z), remove, log", "Cap at IQR fences", f"AUC {f3(R['outlier_strategies']['Cap at IQR fences (1.5)'])} vs {f3(R['row_removal']['auc'])} when removed"],
                 ["Engineered features", "12 candidates", "Keep all in pipeline; selection optional", "Billing features add noise but are harmless to the forest; documented"], ["Feature selection", "Corr, F, MI, forest, L1, RFE", "L1 selector available; not required", "AUC flat from k = 2"],
                 ["Final model", "L2 LR, L1 LR, forest, boosting", "Random forest", f"Best CV AUC {f3(cvm['Random forest']['auc'])} and average precision"], ["Decision threshold", "0.5 versus tuned", f"{TT['threshold']:.2f} (from training out-of-fold F2)", "Recall matters more than precision for retention outreach"]], [36, 48, 38, 48])]

    # 12 reproducibility
    S += [P("12. Reproducibility and usage", H1),
          P("Everything is reproducible from the repository. Dependencies are in <font face='Courier'>requirements.txt</font>; random seeds are fixed at 42."),
          P("pip install -r requirements.txt<br/>jupyter nbconvert --to notebook --execute --inplace churn_prediction_pipeline.ipynb<br/>python src/build_docs.py          # rebuilds both markdown documents and this PDF", CODE),
          table([["File", "Purpose"], ["churn_prediction_pipeline.ipynb", "Complete analysis, Days 1 to 7, executed with outputs"], ["churn_data.csv", "Raw dataset (500 customers)"], ["preprocessing_report.md", "Written record of every preprocessing step and decision"],
                 ["feature_engineering_documentation.md", "Catalogue of the 12 engineered features"], ["requirements.txt", "Python dependencies"], ["src/preprocessing.py", "Reusable transformers: FeatureEngineer, OutlierCapper, FrequencyEncoder, build_pipeline"],
                 ["models/churn_pipeline.joblib", "Fitted pipeline (random forest), trained on all 500 customers"], ["data/churn_processed.csv", "Fully preprocessed feature matrix with target"], ["data/churn_risk_scores.csv", "Churn probability per customer (in-sample)"], ["figures/", "14 charts"], ["reports/results.json", "Every number quoted in the documents"]], [62, 108]),
          Spacer(1, 6), P("12.1 Extending the pipeline", H2)] + B(["<b>Add a feature:</b> add a line to <font face='Courier'>FeatureEngineer.transform</font> and list the column in the right group in <font face='Courier'>src/preprocessing.py</font>.", "<b>Change a scaler or outlier rule:</b> <font face='Courier'>build_pipeline(model, scaler='minmax', cap_method='zscore')</font>.", "<b>Swap the model:</b> pass any scikit-learn classifier as the first argument of <font face='Courier'>build_pipeline</font>.", "<b>Retrain on new data:</b> call <font face='Courier'>.fit(X, y)</font> on raw columns; every learned step refits automatically."])
    S += [P("Appendix: glossary", H1),
          table([["Term", "Meaning"], ["Data leakage", "Information from outside the training data (for example test-set statistics) influencing the model, giving over-optimistic scores"], ["Winsorising / capping", "Replacing extreme values with the nearest acceptable limit instead of deleting them"],
                 ["ROC-AUC", "Probability the model ranks a random churner above a random non-churner (0.5 = chance, 1 = perfect)"], ["Average precision", "Area under the precision-recall curve; more informative than ROC-AUC when the positive class is rare"],
                 ["F2 score", "Like F1 but weighting recall twice as much as precision"], ["Ablation", "Removing a component to measure how much it contributes"]], [38, 132])]
    d.multiBuild(S)

# ============================================================== Markdown documents
def build_md():
    L = []; a = L.append
    a("# Preprocessing Report: Customer Churn Prediction\n")
    a(f"**Author:** Gautam Kurpatwar | **Data:** `churn_data.csv` ({R['n_rows']} customers, {R['n_cols']} columns) | **Code:** `churn_prediction_pipeline.ipynb`, `src/preprocessing.py` | **Detailed 15-page report:** `reports/preprocessing_pipeline_report.pdf`\n")
    a("## 1. Overview\n")
    a(f"Goal: convert raw customer records into model-ready features and predict churn ({pc(R['churn_rate'], 1)} of customers). Every learned preprocessing step is fitted on the training split only ({R['n_train']} customers; test set {R['n_test']}) and chained in one scikit-learn pipeline. Seed: 42.\n")
    a("| Requirement | Done |\n|---|---|\n| 3+ encoding methods | 5 compared (label, ordinal, one-hot, frequency, target); pipeline uses one-hot, ordinal, label |\n| 2 scaling techniques | 3 compared (Min-Max, Standard, Robust) |\n| 5+ engineered features | 12 (see `feature_engineering_documentation.md`) |\n| Complete preprocessing pipeline | `build_pipeline()` in `src/preprocessing.py`; saved to `models/churn_pipeline.joblib` |\n| Document all steps | this file |\n")
    a("## 2. Step-by-step record\n")
    a("### Step 1: Data audit\n")
    a(f"- {R['n_rows']} rows, {R['n_cols']} columns; **{R['missing']} missing values, {R['duplicates']} duplicates**; no type conversions needed.\n- `CustomerID` is an identifier and is dropped inside the pipeline.\n- Class balance: {R['n_churned']} churners ({pc(R['churn_rate'], 1)}). Accuracy is therefore not used; ROC-AUC, average precision, recall, precision and F1 are.\n- **Data issue:** `TotalCharges` matches `Tenure x MonthlyCharges` (within 10%) for only {pc(R['totalcharges_consistent'], 1)} of rows. It is kept, but features derived from it are treated with suspicion.\n- Split: stratified {R['n_train']}/{R['n_test']} train/test ({R['train_churners']} and {R['test_churners']} churners). Test set used once.\n")
    a("### Step 2: Categorical encoding\n")
    a("| Column | Type | Encoding used | Reason |\n|---|---|---|---|\n| Contract | Nominal (3) | One-hot | Beat ordinal in CV for logistic regression (churn is not monotone in contract length) |\n| PaymentMethod | Nominal (3) | One-hot | No order; few categories |\n| TenureGroup (engineered) | Ordinal (4) | Ordinal, order 0-12 < 13-24 < 25-48 < 49+ | Levels truly ordered |\n| PaperlessBilling | Binary | Label (No=0, Yes=1) | Two categories |\n")
    a("Encodings compared on `Contract + MonthlyCharges` (cross-validated ROC-AUC, training set):\n")
    a("| Encoding | Logistic regression | Decision tree (depth 3) |\n|---|---|---|")
    for k in enc.index: a(f"| {k} | {f4(enc.loc[k, 'Logistic regression'])} | {f4(enc.loc[k, 'Decision tree (depth 3)'])} |")
    a("\nArbitrary label codes impose a false order and hurt the linear model; the tree is almost indifferent. Frequency and target encoding are documented alternatives for high-cardinality columns. Unseen categories are ignored safely (`handle_unknown='ignore'`).\n")
    a("![Encoding comparison](figures/03_encoding_comparison.png)\n")
    a("### Step 3: Feature scaling\n")
    a("| Scaler | Formula |\n|---|---|\n| Min-Max | (x - min) / (max - min) |\n| Standard | (x - mean) / std |\n| Robust | (x - median) / IQR |\n")
    a("Cross-validated ROC-AUC by scaler and algorithm:\n")
    a("| Algorithm | None | Min-Max | Standard | Robust |\n|---|---|---|---|---|")
    for k in sg.index: a(f"| {k} | " + " | ".join(f4(sg.loc[k, c]) for c in ["none", "minmax", "standard", "robust"]) + " |")
    a("\nScaling is essential for KNN and SVM, helpful for logistic regression, irrelevant for forests. Differences among the three scalers are small. **Decision:** `StandardScaler` (default; configurable via `scaler=`). Fitted on training data only.\n")
    a("### Step 4: Outliers\n")
    a("Rules: **IQR** (outside Q1 - 1.5 IQR, Q3 + 1.5 IQR) and **Z-score** (|z| > 3).\n")
    a("| Feature | Origin | Skew | IQR outliers | Z>3 outliers |\n|---|---|---|---|---|")
    for o in R["outlier_table"]: a(f"| {o['feature']} | {o['origin']} | {o['skew']:.2f} | {o['IQR_outliers']} | {o['Z>3_outliers']} |")
    a(f"\n- Raw columns: **no outliers**. Detector sanity check (5 injected extreme bills): IQR {R['injected']['iqr']}/5, Z-score {R['injected']['z']}/5.\n- Engineered ratios have outliers, but they are mostly brand-new customers: for `ChargePerTenureMonth`, {pc(R['outlier_story']['churn_in'], 0)} of outliers churn versus {pc(R['outlier_story']['churn_out'], 0)} of the rest, and they hold {pc(R['outlier_story']['share_of_all_churners'], 0)} of all churners.\n")
    a("| Strategy | CV ROC-AUC |\n|---|---|")
    for k, v in R["outlier_strategies"].items(): a(f"| {k} | {f4(v)} |")
    a("\n**Decision:** cap the five skewed engineered features at IQR fences (fitted on training data); never delete rows.\n")
    a("### Step 5: Feature engineering\n")
    a("12 features created (full catalogue in `feature_engineering_documentation.md`): " + ", ".join(f"`{c['name']}`" for c in R["fe_catalog"]) + ".\n")
    a(f"Adding all twelve to a raw-feature logistic regression raises CV AUC from {f4(R['fe_gain']['base_auc'])} to {f4(R['fe_gain']['all_auc'])}. Helpful: TenureGroup, IsNewCustomer, NewMonthToMonth. Slightly harmful: PaymentEfficiency, AvgMonthlySpend, LogTotalCharges (built from the unreliable `TotalCharges`).\n")
    a("### Step 6: Feature selection\n")
    a(f"{R['n_features_after_encoding']} candidate columns after encoding. Six methods (correlation, ANOVA F, mutual information, random-forest importance, L1 coefficients, RFE) were ranked and averaged.\n")
    a("| Consensus rank | Feature |\n|---|---|")
    for i, k in enumerate(list(ranks)[:6], 1): a(f"| {i} | {k} |")
    a("\nRedundancies: " + "; ".join(f"`{x}` / `{y}` (r = {r:.2f})" for x, y, r in R["high_corr_pairs"]) + f". CV AUC is flat from 2 features upward. L1 selector keeps {len(R['selected_features'])} ({', '.join(R['selected_features'])}) at AUC {f3(R['k_curve']['l1_selector_auc'])} vs {f3(R['k_curve']['all_features_auc'])} for all features. The selector is an optional pipeline stage.\n")
    a("### Step 7: Pipeline\n")
    a("```\nraw DataFrame\n -> FeatureEngineer          (drop CustomerID, add 12 features, learn high-bill cut-off)\n -> ColumnTransformer\n      numeric (4)          StandardScaler\n      skewed numeric (5)   OutlierCapper(IQR) -> StandardScaler\n      TenureGroup          OrdinalEncoder\n      PaperlessBilling     OrdinalEncoder (No=0, Yes=1)\n      PaymentMethod, Contract  OneHotEncoder(handle_unknown='ignore')\n      6 flags              passthrough\n -> [optional] SelectFromModel(L1 logistic)\n -> classifier -> churn probability\n```\n")
    a("```python\nimport joblib, pandas as pd\npipe = joblib.load('models/churn_pipeline.joblib')\nprobs = pipe.predict_proba(pd.read_csv('churn_data.csv').drop(columns='Churn'))[:, 1]\n```\n")
    a("End-to-end test passed: reloaded pipeline reproduces predictions, handles an unseen payment method and single rows.\n")
    a("## 3. Results\n")
    a("| Model (5-fold x 3 repeats, training set) | ROC-AUC | Avg precision | Recall | Precision |\n|---|---|---|---|---|")
    for m in R["cv_models"]: a(f"| {m['Model']} | {f4(m['auc'])} | {f3(m['ap'])} | {f3(m['recall'])} | {f3(m['precision'])} |")
    a(f"\nSelected by CV: **{R['best_model']}**. Test set ({R['test_churners']} churners): ROC-AUC {f3(T['ROC_AUC'])}, average precision {f3(T['Avg_precision'])}. At threshold 0.5: precision {f3(T['Precision'])}, recall {f3(T['Recall'])}. With the threshold tuned on training out-of-fold predictions ({TT['threshold']:.2f}): precision {f3(TT['test']['Precision'])}, recall {f3(TT['test']['Recall'])}, F1 {f3(TT['test']['F1'])}. Raw-feature baseline on test: ROC-AUC {f3(TB['ROC_AUC'])}, precision {f3(TB['Precision'])}.\n")
    a("![Test evaluation](figures/14_test_evaluation.png)\n")
    a("## 4. Limitations\n")
    a(f"- **Tenure dominates.** Without tenure-derived features CV AUC falls from {f3(R['ablation']['with_tenure_auc'])} to {f3(R['ablation']['no_tenure_auc'])}.\n- Only {R['n_churned']} churners ({R['test_churners']} in the test set): small differences are noise.\n- Two features were suggested by earlier exploration of this dataset (small hindsight effect).\n- `TotalCharges` is unreliable; the data looks synthetic.\n")
    (ROOT/"preprocessing_report.md").write_text("\n".join(L), encoding="utf-8")

    # ------------------------------------------------------------------ feature engineering documentation
    L = []; a = L.append
    a("# Feature Engineering Documentation\n")
    a(f"Customer churn project | 12 engineered features | implemented in `FeatureEngineer` (`src/preprocessing.py`) | descriptive statistics below use all {R['n_rows']} customers; value tests use training-set cross-validation.\n")
    a("## 1. Summary\n")
    a("| # | Feature | Type | Formula | Added AUC* | Consensus rank (of 23) |\n|---|---|---|---|---|---|")
    for i, c in enumerate(R["fe_catalog"], 1): a(f"| {i} | `{c['name']}` | {c['family']} | {c['formula']} | {gains[c['name']]:+.4f} | {ranks[c['name']]['mean_rank']:.1f} |" if c['name'] in ranks else f"| {i} | `{c['name']}` | {c['family']} | {c['formula']} | {gains[c['name']]:+.4f} | - |")
    a(f"\n*AUC change when the feature is added to a logistic regression on the raw columns (baseline CV AUC {f4(R['fe_gain']['base_auc'])}; all twelve together: {f4(R['fe_gain']['all_auc'])}). Positive = helpful.\n")
    a("## 2. Feature catalogue\n")
    desc = {"EstimatedLifetimeValue": "Customer Lifetime Value proxy. Large for long-tenure, high-bill customers.", "PaymentEfficiency": "Ratio near 1 would mean billing matches the plan. Here it is erratic because `TotalCharges` is unreliable.",
            "AvgMonthlySpend": "Another view of spend per month; inherits the TotalCharges problem.", "BillingGap": "Signed difference; negative = billed less than expected.", "ChargePerTenureMonth": "Explodes for customers in their first months; captures 'expensive plan, new relationship'.",
            "LogTotalCharges": "Compresses the range of the cumulative amount.", "IsNewCustomer": "First-year flag; no customer past month 12 churned in this data.", "TenureGroup": "Lifecycle bin; encoded ordinally.", "IsHighCharge": "Top-quartile bill. Cut-off learned on training data only.",
            "IsAutoPay": "Automatic vs manual payment. **Redundant**: exactly the mirror of the Electronic Check indicator (r = -1.0).", "SeniorMonthToMonth": "Senior x month-to-month interaction.", "NewMonthToMonth": "New customer x month-to-month interaction; strongest single signal found."}
    for c in R["fe_catalog"]:
        n_ = c["name"]; a(f"### `{n_}`\n"); a(f"- **Type:** {c['family']}\n- **Formula:** {c['formula']}\n- **Rationale:** {c['why']}\n- **Note:** {desc[n_]}")
        col = fe_full[n_]
        if n_ == "TenureGroup":
            g = pd.crosstab(col, df.Churn.values, normalize="index")[1]; a("- **Churn rate by level:** " + ", ".join(f"{k}: {v:.1%}" for k, v in g.reindex(["0-12", "13-24", "25-48", "49+"]).items()))
        elif col.nunique() <= 2:
            g = df.groupby(col.values).Churn.mean(); a(f"- **Churn rate:** {g.get(0, float('nan')):.1%} when 0, {g.get(1, float('nan')):.1%} when 1 ({int((col == 1).sum())} customers have the flag)")
        else:
            m0, m1 = col[df.Churn == 0], col[df.Churn == 1]; a(f"- **Median (stayed / churned):** {m0.median():,.2f} / {m1.median():,.2f}; skew {col.skew():.2f}; range {col.min():,.2f} to {col.max():,.2f}" + ("; **capped at IQR fences in the pipeline**" if n_ in ["PaymentEfficiency", "BillingGap", "ChargePerTenureMonth", "AvgMonthlySpend", "LogTotalCharges"] else "; scaled (Standard)"))
        a(f"- **Added AUC:** {gains[n_]:+.4f}\n")
    a("## 3. Pipeline treatment by group\n")
    a("| Group | Columns | Treatment |\n|---|---|---|\n| Numeric | Tenure, MonthlyCharges, TotalCharges, EstimatedLifetimeValue | StandardScaler |\n| Skewed numeric | PaymentEfficiency, BillingGap, ChargePerTenureMonth, AvgMonthlySpend, LogTotalCharges | IQR capping, then StandardScaler |\n| Ordinal | TenureGroup | OrdinalEncoder (0-12 < 13-24 < 25-48 < 49+) |\n| Binary | PaperlessBilling | 0/1 |\n| Nominal | PaymentMethod, Contract | One-hot |\n| Flags | SeniorCitizen, IsNewCustomer, IsHighCharge, IsAutoPay, SeniorMonthToMonth, NewMonthToMonth | passthrough |\n")
    a("## 4. Leakage safeguards\n")
    a("- The only statistic `FeatureEngineer` learns is the 75th percentile of `MonthlyCharges` (`IsHighCharge`), computed in `fit()` on the training fold.\n- Capping fences, scaler means and standard deviations, encoder categories and the selector are all fitted inside the pipeline, so cross-validation refits them per fold.\n- No feature uses the target (`Churn`). Target encoding was only *compared* (cross-fitted) and is not in the pipeline.\n- **Hindsight caveat:** `NewMonthToMonth` and `IsNewCustomer` were suggested by earlier exploratory analysis of this dataset.\n")
    a("## 5. Known issues and recommendations\n")
    a("1. **Fix `TotalCharges` at the source.** Four features depend on it (`PaymentEfficiency`, `BillingGap`, `AvgMonthlySpend`, `LogTotalCharges`) and all four slightly reduce accuracy.\n2. **Drop `IsAutoPay`** in a production version: it duplicates the Electronic Check indicator.\n3. **Retest on new data.** Tenure-based features dominate here because every churner is in their first year; that may not hold elsewhere.\n4. **Adding a feature:** edit `FeatureEngineer.transform` and list the column in the matching group in `src/preprocessing.py`.\n")
    (ROOT/"feature_engineering_documentation.md").write_text("\n".join(L), encoding="utf-8")

if __name__ == "__main__":
    build_pdf(); build_md(); print("docs built")
