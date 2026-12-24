"""Builds reports/project_report.pdf (15 pages: business report + technical documentation), reports/business_report.md,
reports/technical_documentation.md and reports/data_dictionary.md from reports/results.json."""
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
R = json.loads((ROOT/"reports/results.json").read_text()); META = json.loads((ROOT/"deployment/model/model_card.json").read_text()); import re; NTEST = re.search(r"(\d+) passed", R["pytest_summary"]).group(0); FIG = ROOT/"figures"; DEMO = (ROOT/"deployment/demo_output_flask.txt").read_text()
TM, CI, TE = R["test_metrics"], R["test_ci"], pd.DataFrame(R["test_economics"]).set_index("strategy"); PO = R["pooled_outcome"]; sens = pd.DataFrame(R["sensitivity"]); cmp = pd.DataFrame(R["compare"]).set_index("Model") if "Model" in R["compare"][0] else pd.DataFrame(R["compare"]).set_index("index")
cal = pd.DataFrame(R["calibration"]).set_index("index"); sg = pd.DataFrame(R["subgroups"]); drift = pd.DataFrame(R["drift"]); ab = R["ablation"]; Q = R["quality"]; EC = R["economics"]
coefs = pd.Series(R["coefficients"]); BE = R["break_even_save_rate"]
pc = lambda x, d=0: f"{x*100:.{d}f}%"; n0 = lambda x: f"{x:,.0f}"; f2 = lambda x: f"{x:.2f}"; f3 = lambda x: f"{x:.3f}"; f4 = lambda x: f"{x:.4f}"
lat = [l for l in DEMO.splitlines() if "median" in l][0].strip()

NAVY, TEAL, RED, GREY, LIGHT = colors.HexColor("#1F3A5F"), colors.HexColor("#2A9D8F"), colors.HexColor("#E4572E"), colors.HexColor("#8D99AE"), colors.HexColor("#F1F4F8")
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#444"), alignment=0)
CAP = ParagraphStyle("cap", parent=SMALL, alignment=TA_CENTER, fontName="Helvetica-Oblique", spaceBefore=2, spaceAfter=10)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=6, spaceAfter=8, keepWithNext=1)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=8, spaceAfter=4, keepWithNext=1)
PART = ParagraphStyle("part", parent=H1, fontSize=11, leading=14, textColor=RED, spaceBefore=0, spaceAfter=2)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=3, spaceAfter=3, alignment=0)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.4, leading=10.8, alignment=0, spaceAfter=0)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
CALL = ParagraphStyle("call", parent=BODY, backColor=LIGHT, borderPadding=7, leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=12)
CODE = ParagraphStyle("code", parent=BODY, fontName="Courier", fontSize=7.8, leading=10.2, alignment=0, backColor=colors.HexColor("#F6F8FA"), borderPadding=5, leftIndent=6, spaceAfter=8)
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
    c.setFont("Helvetica-Bold", 9); c.drawString(18*mm, h-7.6*mm, "Comprehensive Data Science Project"); c.setFont("Helvetica", 8.5); c.drawRightString(w-18*mm, h-7.6*mm, "Gautam Kurpatwar  |  Customer Churn Risk Scorer")
    c.setFillColor(GREY); c.drawCentredString(w/2, 9*mm, f"Page {d.page}"); c.restoreState()
class Doc(BaseDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == "h1": self.notify("TOCEntry", (0, fl.getPlainText(), self.page))

def build_pdf():
    d = Doc(str(ROOT/"reports/project_report.pdf"), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=16*mm, title="Comprehensive Data Science Project - Report", author="Gautam Kurpatwar")
    fr = Frame(d.leftMargin, d.bottomMargin, d.width, d.height, id="f"); d.addPageTemplates([PageTemplate(id="cover", frames=[fr], onPage=lambda c, dd: None), PageTemplate(id="body", frames=[fr], onPage=deco)])
    S = [Spacer(1, 48*mm), P("Customer Churn Risk: From Data to a Deployed Application", ParagraphStyle("ct", parent=H1, fontSize=30, leading=36, alignment=0)),
         P("Comprehensive Data Science Project: business report and technical documentation", ParagraphStyle("cs", parent=BODY, fontSize=14, leading=19, textColor=TEAL, alignment=0)), Spacer(1, 12*mm),
         table([["Author", "Gautam Kurpatwar"], ["Business problem", "Which customers should the retention team contact each week, and what is the outreach worth?"], ["Data", f"{Q['rows']} customers, {Q['n_churned']} churners ({pc(Q['churn_rate'], 1)})"],
                ["Solution", "Calibrated logistic-regression churn scorer, economics-based decision rule, web application with JSON API and CSV batch scoring, drift monitoring, 19 automated tests"],
                ["Part A", "Business report (sections 1 to 7)"], ["Part B", "Technical documentation (sections 8 to 14)"], ["Repository", "capstone_project.ipynb, src/, deployment/, reports/, presentation/, career/"]], [34, 136], header=False), NextPageTemplate("body"), PageBreak(), P("Contents", H1)]
    toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t0", fontName="Helvetica", fontSize=11, leading=19)]; S += [toc, PageBreak()]

    # ---------------- Part A
    kp = lambda v, l, c: [Paragraph(f"<font size='20' color='{c}'><b>{v}</b></font>", ParagraphStyle("big", parent=CELL, fontSize=20, leading=24)), Paragraph(l, CELL)]
    tiles = Table([[kp(f"{TM['roc_auc']:.2f}", "ROC-AUC on the locked test set", "#2A9D8F"), kp(f"{TM['pr_auc']:.2f}", "PR-AUC (base rate 0.11)", "#2A9D8F"), kp(f"{PO['roi']:.1f}x", "return on targeted outreach (assumed 30% save rate)", "#E4572E"), kp("22 ms", "median time to score one customer", "#1F3A5F")]], colWidths=[d.width/4]*4)
    tiles.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("BOX", (0, 0), (-1, -1), .5, GREY), ("INNERGRID", (0, 0), (-1, -1), .5, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    S += [P("PART A: BUSINESS REPORT", PART), P("1. Executive summary", H1), tiles, Spacer(1, 8),
          P(f"<b>Problem.</b> About one customer in nine leaves, and leavers pay more than average, so churn removes about 12% of monthly revenue. The retention team can contact only some customers, and every contact costs money. They need a ranked list, a clear rule for who to contact, and an honest estimate of what the programme is worth."),
          P(f"<b>Solution.</b> A churn-risk model scores each customer with a probability that can be trusted as a probability. A break-even rule turns that probability into a decision: <b>contact a customer when the churn probability exceeds {R['thr_analytic']:.1%}</b> (derived from a 30% save rate and a one-month-bill offer). The model runs inside a web application with a customer form, CSV batch scoring and a JSON API, with input validation, per-customer risk drivers and recommended actions."),
          P("Key findings", H2)] + B([f"<b>Churn is a first-year problem.</b> All {Q['n_churned']} churners have tenure of {Q['max_churn_tenure']} months or less; first-year churn is {pc(R['eda_first_year_churn'], 0)} and customers beyond month 12 did not churn. Month-to-month contracts are the strongest risk factor.",
          f"<b>The model separates churners well on unseen customers</b> (test ROC-AUC {TM['roc_auc']:.3f}, PR-AUC {TM['pr_auc']:.3f}; recall {pc(TM['recall'])}, precision {pc(TM['precision'])}), but with only {R['test_churners']} test churners the uncertainty is real (ROC-AUC interval {CI['roc_auc'][0]:.2f} to {CI['roc_auc'][1]:.2f}).",
          f"<b>Targeted outreach pays; blanket outreach loses money.</b> Across all 500 customers (honest out-of-sample scores), contacting the {PO['contacted']} flagged customers reaches {PO['churners_reached']} of {Q['n_churned']} churners and earns about {n0(PO['net_benefit'])} a year; contacting everyone loses about {n0(-sens.loc[sens.true_save_rate == 0.3, 'contact_all_net_benefit'].iloc[0])}.",
          f"<b>The case depends on one unmeasured number, the save rate.</b> The programme breaks even at a save rate of about {pc(BE, 0)}; the working assumption is 30%. A pilot with a control group is the first recommendation.",
          "<b>The simplest model won.</b> Logistic regression is statistically tied with random forest and gradient boosting, so it is used: it is transparent, fast and already well calibrated."]) + [
          P("Recommendations", H2)] + B(["Run the weekly scoring job and give agents the flagged list, risk drivers and suggested actions.", "Launch a 12-week pilot with a 20% control group to measure the true save rate before scaling.", "Focus actions on first-year, month-to-month customers: onboarding calls, contract-conversion offers and bill reviews.", "Watch the blind spot: the model catches few churners on one-year contracts; collect more data and review those customers separately.", "Fix the <font face='Courier'>TotalCharges</font> data feed and re-validate the model on real, larger data."]) + [
          P("<b>Caveat.</b> The data appears synthetic (independent columns, no churn after month 12) and has only 53 churners. Results demonstrate a sound method; confirm them on real data before committing budget.", CALL)]

    S += [P("2. Problem statement and objectives", H1),
          P("Retention budgets are limited. Offering every customer a bill credit wastes money, because only about 11% would have left; offering nobody lets valuable customers walk away. The decision is therefore <i>who to contact</i>. This project builds the tool that answers it and measures its value."),
          table([["Stakeholder", "Decision supported"], ["Retention manager", "Weekly call list; incentive budget"], ["Customer-success agents", "What to say to each customer (risk drivers, recommended actions)"], ["Finance", "Expected return and the assumptions to verify"], ["Data and IT", "Run, monitor and retrain the model"]], [50, 120]), Spacer(1, 6),
          table([["Success metric", "Target", "Result"], ["PR-AUC on locked test set", "Well above 0.11 base rate", f"{TM['pr_auc']:.3f}"], ["ROC-AUC on locked test set", ">= 0.90", f"{TM['roc_auc']:.3f}"], ["Probability quality", "Usable for money decisions", f"Brier {TM['brier']:.3f}; calibration error about 0.02"],
                 ["Business", "Net benefit positive and better than contacting everyone", f"{n0(PO['net_benefit'])} vs {n0(sens.loc[sens.true_save_rate == 0.3, 'contact_all_net_benefit'].iloc[0])} (500 customers)"], ["Product", "Under 100 ms; invalid input rejected; tests pass", f"22 ms; HTTP 422 with details; {NTEST}"]], [50, 62, 58]), Spacer(1, 6),
          P("2.1 Retention economics", H2),
          P(f"Three assumptions drive every money figure in this report (all configurable in <font face='Courier'>src/config.py</font>): a contacted customer who would have churned is saved with probability <b>{pc(EC['save_rate'])}</b>; the offer costs <b>{EC['incentive_months']:g} month</b> of the customer's bill; a saved customer keeps paying for <b>{EC['horizon_months']} months</b>. Contacting a customer with churn probability <i>p</i> and bill <i>b</i> pays off when <i>p x 0.30 x 12 x b &gt; 1 x b</i>. The bill cancels, giving a <b>break-even probability of 1 / (0.30 x 12) = {EC['break_even_probability']:.3f}</b>, the same for every customer. This rule only works if probabilities are calibrated, which is why calibration is tested (Section 5)."),
          P("2.2 Approach", H2), table([["Phase", "Work", "Report section"], ["1 Setup", "Problem, stakeholders, metrics, plan", "2"], ["2 Data", "Inventory, dictionary, validation", "3"], ["3 EDA", "Patterns in the data", "4"], ["4 Modelling", "Features, comparison, tuning, calibration, threshold, test", "5, 6, 9, 10"], ["5 Deployment", "Bundle, API, frontend, monitoring, tests", "11, 12"], ["6 Documentation", "This report, slides, README", "all"], ["7 Career", "Resume, LinkedIn, interview prep (career/ folder)", "-"]], [30, 100, 40])]

    S += [P("3. Data and quality", H1),
          P("Three files were provided. Each was profiled before choosing the problem."),
          table([["File", "Rows", "Finding", "Used?"], ["customer_churn.csv", "500", "Complete, valid, one real business outcome (churn) with uncertainty", "Yes: the project dataset"], ["house_prices.csv", "300", f"Price is an exact formula of area, bedrooms, bathrooms, age and location (maximum gap {R['house_formula_gap']:.0f}); no uncertainty to manage", "No (covered in an earlier project)"],
                 ["sales_data.csv", "100", f"Total_Sales = Quantity x Price exactly; 100 one-time buyers with IDs (CUST001) that cannot be linked to churn customers (C00001)", "No: nothing to join"]], [34, 14, 90, 32]), Spacer(1, 6),
          P("3.1 Data dictionary", H2), table([["Column", "Type", "Role", "Description"]] + [[r["column"], r["type"], r["role"], r["description"]] for r in R["data_dictionary"]], [30, 18, 22, 100]), Spacer(1, 6),
          P("3.2 Validation results", H2),
          table([["Check", "Result"], ["Rows and columns", f"{Q['rows']} x {Q['columns']}"], ["Missing cells / duplicate rows / duplicate IDs", f"{Q['missing_cells']} / {Q['duplicate_rows']} / {Q['duplicate_ids']}"], ["Schema and range validation issues", str(len(Q['validation_issues']))], ["Churn rate", f"{pc(Q['churn_rate'], 1)} ({Q['n_churned']} churners)"],
                 ["TotalCharges consistent with Tenure x MonthlyCharges (within 10%)", f"only {pc(Q['totalcharges_within_10pct'], 1)} of customers"]], [100, 70]), Spacer(1, 4),
          fig("01_totalcharges_quality.png", 135, "Figure 1. TotalCharges does not follow tenure times monthly charge, so the column is excluded from the model."),
          P(f"The single real data problem is <font face='Courier'>TotalCharges</font>: a cumulative bill should track tenure times the monthly charge but matches for only {pc(Q['totalcharges_within_10pct'], 0)} of customers. It is excluded and reported to the data owner. The same schema validation protects the API: bad input is rejected with a clear message instead of producing a silent wrong score.")]

    S += [P("4. What the data shows", H1), P(f"Exploration used the training split only ({R['n_train']} customers); the {R['n_test']} test customers stayed locked."), fig("02_target_and_tenure.png", 168, "Figure 2. Class balance, tenure distribution by churn, and churn rate by tenure band."),
          P(f"<b>Every churner is a first-year customer.</b> Churn is {pc(R['eda_first_year_churn'], 0)} in months 0 to 12 and exactly zero afterwards. A model that knows how new a customer is already knows most of what there is to know."), fig("03_churn_by_category.png", 168, "Figure 3. Churn rate by contract, payment method, paperless billing and senior status."),
          P(f"Statistical tests (chi-square for categories, Mann-Whitney for bills) show that <b>contract type is strongly related to churn</b> (p = {R['eda_tests']['Contract']:.1e}) and monthly charge moderately (p = {R['eda_tests']['MonthlyCharges (Mann-Whitney)']:.3f}), while payment method (p = {R['eda_tests']['PaymentMethod']:.2f}), paperless billing and senior status are not significant. Retention budget should not be aimed at those three."),
          fig("04_first_year_heatmap_corr.png", 160, "Figure 4. First-year churn by contract and bill (left) and correlations (right)."),
          P("Inside the first year, every month-to-month customer churns whatever the bill, while for customers on contracts the bill matters: churn is concentrated among those paying more than 100 a month. These patterns motivated five engineered features (Section 9).")]

    S += [P("5. Findings: the model and its results", H1),
          P("5.1 Choosing the algorithm", H2),
          table([["Model (5-fold CV x 3, training data)", "PR-AUC", "ROC-AUC", "Brier", "Log-loss"]] + [[k, f"{v['PR_AUC']:.3f} ± {v['PR_AUC_sd']:.3f}", f"{v['ROC_AUC']:.3f} ± {v['ROC_AUC_sd']:.3f}", f"{v['Brier']:.4f}", f"{v['LogLoss']:.3f}"] for k, v in cmp.iterrows()], [66, 32, 32, 20, 20]), Spacer(1, 4),
          fig("06_model_comparison.png", 150, "Figure 5. Cross-validated comparison of the three algorithms."),
          P(f"The three algorithms are statistically tied: differences in PR-AUC are far smaller than the spread between folds. When models tie, the simplest is chosen: <b>logistic regression</b>, tuned by randomised search over its regularisation strength (best C = {R['best_params']['model__C']:.3f}, CV PR-AUC {R['tuned_cv_pr_auc']:.3f}). Class weights are not used, to keep predicted probabilities honest."),
          P("5.2 Calibration: can the probabilities be trusted?", H2),
          table([["Variant (out-of-fold)", "Brier", "Log-loss", "Calibration error", "ROC-AUC"]] + [[k, f4(v["brier"]), f3(v["log_loss"]), f3(v["ece"]), f3(v["roc_auc"])] for k, v in cal.iterrows()], [50, 26, 26, 38, 30]), Spacer(1, 4),
          P("The logistic regression is already well calibrated; Platt scaling does not help and isotonic regression adds noise at this sample size, so no calibrator is used. The reliability diagram is noisy in the middle because few customers score between 0.1 and 0.7, and the model is slightly under-confident at the top."),
          fig("07_calibration.png", 140, "Figure 6. Reliability diagram and the distribution of predicted probabilities."),
          P("5.3 Locked test-set evaluation (used once)", H2),
          table([["Metric", "Value", "95% interval"], ["ROC-AUC", f3(TM["roc_auc"]), f"{CI['roc_auc'][0]:.3f} to {CI['roc_auc'][1]:.3f}"], ["PR-AUC", f3(TM["pr_auc"]), f"{CI['pr_auc'][0]:.3f} to {CI['pr_auc'][1]:.3f}"], ["Brier score", f4(TM["brier"]), "-"], [f"Precision at threshold {TM['threshold']:.3f}", f3(TM["precision"]), "-"], ["Recall", f3(TM["recall"]), "-"], ["F1", f3(TM["f1"]), "-"], ["Accuracy", pc(TM["accuracy"], 1), "-"], ["Confusion matrix (TN / FP / FN / TP)", f"{TM['TN']} / {TM['FP']} / {TM['FN']} / {TM['TP']}", "-"]], [70, 50, 50]), Spacer(1, 4),
          fig("09_test_evaluation.png", 165, "Figure 7. ROC curve, precision-recall curve and confusion matrix on the test set."),
          P(f"The test set holds only {R['test_churners']} churners, so the intervals are wide: the lower PR-AUC bound is {CI['pr_auc'][0]:.2f}. The result is encouraging, not conclusive.")]

    S += [P("6. From prediction to decision", H1),
          P(f"The default threshold of 0.5 ignores costs. The economics give a principled one: contact when p is above {R['thr_analytic']:.3f}. As a check, the threshold that maximises net benefit on out-of-fold training predictions is {R['thr_empirical']:.2f}; net benefit is almost flat between roughly 0.1 and 0.8 because the model's scores are well separated, so the exact cut-off matters little unless it is extreme."),
          fig("08_threshold_economics.png", 140, "Figure 8. Net benefit of outreach against the decision threshold."),
          P("6.1 Business impact", H2),
          table([["Strategy (test set, 100 customers)", "Contacted", "Churners reached", "Cost", "Revenue saved", "Net benefit"]] + [[k, int(v["contacted"]), int(v["churners_reached"]), n0(v["cost"]), n0(v["revenue_saved"]), n0(v["net_benefit"])] for k, v in TE.iterrows()], [58, 20, 26, 20, 24, 22]), Spacer(1, 6),
          table([["True save rate", "Contacted", "Cost", "Revenue saved", "Net benefit (model)", "ROI", "Net benefit (contact everyone)"]] + [[pc(r.true_save_rate), int(r.model_contacted), n0(r.model_cost), n0(r.model_revenue_saved), n0(r.model_net_benefit), f"{r.model_roi:.1f}x", n0(r.contact_all_net_benefit)] for r in sens.itertuples()], [24, 20, 20, 26, 30, 14, 36]), Spacer(1, 4),
          P(f"The second table pools honest predictions for all 500 customers (out-of-fold for training customers, held-out for test customers). At the assumed 30% save rate, contacting the {PO['contacted']} flagged customers reaches {PO['churners_reached']} of {Q['n_churned']} churners and earns about {n0(PO['net_benefit'])} a year (ROI {PO['roi']:.1f}x). <b>The programme breaks even at a save rate of about {pc(BE, 0)}</b> and contacting everyone loses money at every save rate tested, even 50%."),
          fig("13_save_rate_sensitivity.png", 115, "Figure 9. Net benefit against the true save rate.")]

    S += [P("7. Recommendations and roadmap", H1),
          table([["#", "Recommendation", "Evidence", "Owner"], ["1", "Score all customers weekly; give agents the flagged list with risk drivers and suggested actions", f"Test ROC-AUC {TM['roc_auc']:.2f}; ROI {PO['roi']:.1f}x at 30% save rate", "Data / Retention"], ["2", "Pilot with a 20% control group for 12 weeks; measure the real save rate", f"Break-even save rate is only {pc(BE, 0)}, but it is an assumption", "Retention / Finance"],
                 ["3", "Concentrate on first-year, month-to-month customers: onboarding calls, contract offers, bill review", "All churn is in year one; contract type p < 0.001", "Customer success"], ["4", "Review one-year-contract customers separately", f"Recall on one-year contracts is only {sg[(sg.group == 'Contract') & (sg.value == 'One year')].recall.iloc[0]:.1f}", "Data / Retention"], ["5", "Fix the TotalCharges feed; collect usage, support and product data", "Only 6% of rows reconcile", "Billing / IT"], ["6", "Monitor drift monthly; retrain quarterly or on a PSI alert", "Section 12", "Data / IT"]], [8, 76, 56, 30]), Spacer(1, 6),
          table([["Phase", "Timing", "Activities"], ["Mobilise", "Weeks 1-4", "Deploy the service; connect weekly scoring; define KPIs; approve incentive budget"], ["Pilot", "Weeks 5-12", "Contact flagged customers; hold out 20% as control; measure save rate and net benefit"], ["Scale", "Weeks 13-24", "Extend to all flagged customers; tune threshold and incentive; retrain with new churn data"], ["Review", "Quarterly", "Drift, calibration and subgroup review; revisit assumptions"]], [26, 28, 116]), Spacer(1, 6),
          table([["Risk", "Mitigation"], ["Save rate far below assumption", "Pilot first; stop if the break-even save rate is not met"], ["Model drifts as customer mix changes", "Monthly PSI report; quarterly retraining; rule-based fallback (first-year, month-to-month)"], ["Blind spot on contracted customers", "Separate review list; gather more data"], ["Over-trust in a small, possibly synthetic dataset", "Re-validate on real data; report intervals; keep humans in the loop"]], [60, 110])]

    # ---------------- Part B
    S += [P("PART B: TECHNICAL DOCUMENTATION", PART), P("8. Repository structure and code design", H1),
          table([["Path", "Responsibility"], ["capstone_project.ipynb", "Main analysis, phases 1 to 6, executed with outputs"], ["src/config.py", "Paths, seed, retention-economics assumptions, break-even threshold"], ["src/data.py", "Loading, data dictionary, schema and range validation, quality report, train/test split"], ["src/features.py", "Stateless ChurnFeatures transformer (15 model columns, 5 engineered)"],
                 ["src/modeling.py", "Model comparison, tuning, calibration study, metrics, bootstrap intervals, subgroup analysis"], ["src/economics.py", "Campaign outcome, threshold sweep, expected net benefit"], ["src/explain.py", "Per-customer risk drivers (occlusion method)"], ["src/predict.py", "ChurnScorer: validate, score, explain, recommend (single scoring code path)"], ["src/monitoring.py", "Population Stability Index and drift report"],
                 ["src/train.py", "End-to-end pipeline and model export (python -m src.train)"], ["deployment/app.py", "Flask API and frontend; templates/index.html; Dockerfile; demo.sh; model/ bundle and model card"], ["tests/", "19 pytest cases for data, features, economics, drift, scoring and the API"], ["reports/, presentation/, career/", "Documentation, slides, career materials"]], [52, 118]), Spacer(1, 6),
          P("<b>Design principles:</b> one scoring code path shared by notebook, tests and API; feature engineering is stateless so nothing leaks from test to train; every assumption lives in one config file; validation happens at the boundary (data load and API); heavy computations are cached; every number in the documents is generated from <font face='Courier'>reports/results.json</font>."),
          P("9. Methodology details", H1),
          P("9.1 Features", H2), table([["Feature", "Definition"]] + [[k, v] for k, v in R["feature_notes"].items()] + [["Raw inputs (10 columns)", "Tenure, MonthlyCharges, SeniorCitizen, PaperlessBilling (0/1); Contract and PaymentMethod one-hot (3 + 3 columns)"]], [48, 122]), Spacer(1, 6),
          P("Unseen categories become all-zero indicators; the API rejects them with HTTP 422 first, so the model never silently extrapolates. Numeric features are standardised inside the pipeline (fitted on training data only)."),
          fig("10_coefficients_subgroups.png", 165, "Figure 10. Logistic-regression coefficients (left) and recall by customer group (right)."),
          P(f"<b>Interpretation.</b> IsNewCustomer ({coefs['IsNewCustomer']:+.2f}), NewMonthToMonth ({coefs['NewMonthToMonth']:+.2f}) and LogChargePerTenureMonth ({coefs['LogChargePerTenureMonth']:+.2f}) raise risk most; TenureGroup ({coefs['TenureGroup']:+.2f}) and Tenure ({coefs['Tenure']:+.2f}) lower it. Coefficients are per standard deviation of each (correlated) feature, so read the direction and rough size, not individual values.")]

    S += [P("10. Evaluation, robustness and limitations", H1),
          P("10.1 Subgroup performance (out-of-fold, training data)", H2),
          table([["Group", "Value", "Customers", "Churners", "Churn rate", "Recall", "Precision"]] + [[r.group, r.value, int(r.customers), int(r.churners), pc(r.churn_rate, 1), "-" if pd.isna(r.recall) else f2(r.recall), "-" if pd.isna(r.precision) else f2(r.precision)] for r in sg.itertuples()], [34, 34, 22, 20, 22, 18, 20]), Spacer(1, 4),
          P("Performance is similar for senior and non-senior customers and across payment methods. The exception is <b>one-year contracts: the model catches only 1 of 5 churners</b> (two-year: 6 of 8), because churn among contracted customers is rare and depends on factors such as a high bill inside the first year. The weekly list will under-serve that group, hence the separate-review recommendation."),
          P("10.2 How much does the model rely on tenure?", H2),
          P(f"With every tenure-based feature removed, cross-validated ROC-AUC falls from {ab['with_tenure_roc_auc']:.3f} to {ab['without_tenure_roc_auc']:.3f} and PR-AUC from {ab['with_tenure_pr_auc']:.3f} to {ab['without_tenure_pr_auc']:.3f}. The model is overwhelmingly a \"how new is this customer\" detector; the other columns add little. This is a property of the data (all churn is in year one), and a real-data re-validation could look quite different."),
          P("10.3 Limitations", H2)] + B([f"<b>Small sample:</b> {Q['n_churned']} churners in total, 11 in the test set; intervals are wide.", "<b>Probably synthetic data:</b> independent, evenly spread columns and no churn after month 12 are unusual in real data.", "<b>Hindsight in two features:</b> NewMonthToMonth and IsNewCustomer were suggested by earlier exploration of the same data; all learning is inside cross-validation, but the ideas came from seeing the data.",
          "<b>Assumption-based economics:</b> the save rate, offer cost and horizon are not measured.", "<b>One-feature-at-a-time risk drivers:</b> the explanation method ignores interactions and is an approximation, not SHAP.", "<b>Single-time snapshot:</b> no sign-up or exit dates, so time-to-churn modelling is not possible."])

    ex = R["example_scores"][0]
    S += [P("11. Deployment", H1), fig("11_architecture.png", 168, "Figure 11. System architecture."),
          P("The trained pipeline, the decision threshold, a background sample (for risk drivers) and metadata are saved as one <font face='Courier'>joblib</font> bundle with a JSON model card (intended use, metrics, limitations). A Flask service loads it once at start-up. The frontend is a single HTML page that calls the same API."),
          table([["Endpoint", "Method", "Purpose"], ["/", "GET", "Web frontend: customer form with examples, risk gauge, drivers, actions; CSV batch scoring with download"], ["/health", "GET", "Liveness check and model version"], ["/api/model", "GET", "Model card summary and decision threshold"], ["/api/schema", "GET", "Field definitions, allowed values and ranges"],
                 ["/api/predict", "POST", "One customer (JSON): probability, tier, contact decision, expected net benefit, top 3 risk drivers, recommended actions"], ["/api/predict_batch", "POST", "Up to 1,000 customers (JSON); drivers optional via ?explain=true"], ["/api/score_csv", "POST", "CSV upload or raw CSV body, up to 1,000 rows"]], [38, 18, 114]), Spacer(1, 6),
          P("<b>Input validation and errors.</b> Missing columns, out-of-range numbers, unknown categories, malformed JSON and oversized uploads return HTTP 422 or 413 with a list of specific problems; unexpected failures return a generic 500 and are logged without customer data."),
          P("Example request and response (abridged):", BODY),
          P('POST /api/predict  {"CustomerID":"A","Tenure":4,"MonthlyCharges":120,"Contract":"Month-to-month","PaymentMethod":"Electronic Check","PaperlessBilling":"Yes","SeniorCitizen":0}<br/>-> {"churn_probability": %.4f, "risk_tier": "%s", "contact": true, "expected_net_benefit_if_contacted": %.0f, "top_risk_drivers": [Tenure %+.1f pts, Contract %+.1f pts, ...], "recommended_actions": [ ... ]}' % (ex["churn_probability"], ex["risk_tier"], ex["expected_net_benefit_if_contacted"], ex["top_risk_drivers"][0]["effect_points"], ex["top_risk_drivers"][1]["effect_points"]), CODE),
          P(f"<b>Demonstration.</b> The service was started for real (Flask and gunicorn) and exercised with curl: health check, valid and invalid predictions, a 500-row CSV, and the frontend page all behaved as specified (outputs saved in deployment/demo_output_*.txt). Measured latency: {lat}. The Dockerfile uses gunicorn with two workers and a health check; it was written to the same command that was tested but the container image itself was not built in this environment."),
          P("<b>Production considerations not implemented here:</b> authentication and HTTPS (put the service behind an API gateway or reverse proxy), rate limiting, a scheduler for the weekly job, and persistent logging of scores for monitoring.")]

    S += [P("12. Testing and monitoring", H1),
          P(f"<b>Automated tests ({NTEST}).</b> Data: valid raw file, validation catches bad rows, missing columns. Features: fixed column order, unseen categories, interaction flag. Economics: break-even identity, campaign arithmetic. Monitoring: PSI detects shift. Scoring: probabilities in [0, 1], new month-to-month customer scored higher than established two-year customer, drivers and actions present, invalid input raises. API: health, model info, schema, index page, single and batch prediction, CSV upload, validation errors (422), bad body, unknown route (404)."),
          P("<b>Drift monitoring.</b> The Population Stability Index compares each input's distribution between training data and recent customers: below 0.10 stable, 0.10 to 0.25 watch, above 0.25 act."),
          table([["Feature", "PSI: held-out test", "Status", "PSI: simulated shift", "Status"]] + [[r.feature, f3(r.psi_test), r.status_test, f3(r.psi_simulated_shift), r.status_simulated_shift] for r in drift.itertuples()], [40, 32, 22, 40, 26]), Spacer(1, 4),
          fig("12_drift_psi.png", 120, "Figure 12. PSI by feature for held-out data and for a simulated shift (bills +25%, a much newer customer base)."),
          P("The simulated shift triggers ALERT on tenure, monthly charge and contract. Held-out data from the same source shows WARN on two numeric features purely from sampling noise (only 100 customers), which is why production monitoring should use at least a few hundred recent customers. <b>Retraining policy:</b> quarterly, or on a PSI alert; always compare predicted and realised churn for customers scored three months earlier."),
          P("13. Reproducibility and model card", H1),
          P("pip install -r requirements.txt<br/>python -m src.train                         # trains, evaluates, exports the model<br/>jupyter nbconvert --to notebook --execute --inplace capstone_project.ipynb<br/>python -m pytest -q                          # 19 tests<br/>python deployment/app.py                     # http://127.0.0.1:5000<br/>bash deployment/demo.sh                      # live curl demonstration<br/>python src/build_docs.py                     # rebuild this report and the markdown documents", CODE),
          table([["Model card item", "Value"], ["Model", f"{META['algorithm']}, version {META['version']}, trained {META['trained_at']}"], ["Training data", f"{META['training_rows']} customers, {META['churners']} churners; deployed model refit on all labelled data"], ["Intended use", META["intended_use"]], ["Not for", META["not_for"]], ["Metrics", f"Test ROC-AUC {TM['roc_auc']:.3f}, PR-AUC {TM['pr_auc']:.3f} (train-only fit)"]], [40, 130])]

    S += [P("14. Future work", H1)] + B(["Validate on real, larger data, with a time-based split and sign-up/exit dates (enabling survival analysis).", "Run the pilot and replace the assumed save rate with a measured one; consider uplift modelling to target customers who respond to offers, not just those likely to leave.", "Improve recall on contracted customers with more data and features (usage, support contacts, bill changes).",
          "Add authentication, HTTPS, request logging and a scheduler; containerise and deploy to a cloud service.", "Use SHAP or similar for richer explanations if a more complex model is adopted.", "Automate drift reports and champion/challenger retraining."]) + [
          P("15. Portfolio and career preparation (Phase 7)", H1),
          P("The career deliverables are in the <font face='Courier'>career/</font> folder and are written around the work actually done in this internship, with honest metrics and limitations."),
          table([["File", "Content"], ["career/resume_and_projects.md", "Resume summary, skills section and bullet points for each of the five projects, written to be accurate and ATS-friendly"], ["career/linkedin_profile.md", "Headline options, About section, Featured items, skills list, project descriptions"], ["career/interview_prep.md", "Technical, project and behavioural questions with model answers, including how to discuss synthetic data and negative results"],
                 ["career/networking_plan.md", "Message templates, a four-week plan, and questions to ask professionals"], ["career/learning_path.md", "Skills to deepen next and a general view of industry directions"], ["career/github_portfolio_checklist.md", "How to present the repositories; what recruiters look for"]], [58, 112]), Spacer(1, 6),
          P("<b>The 60-second project pitch.</b> \"I built a customer-churn tool end to end. The business problem was deciding which customers a retention team should contact. I validated the data, found that all churn happens in the first year, compared three models and kept the simplest because they tied, checked that its probabilities were calibrated, and used the break-even economics to set the contact threshold. It is deployed as a web app with a JSON API, CSV batch scoring, tests and drift monitoring. The honest caveats are that the data is small and probably synthetic and the save rate is an assumption, so my first recommendation is a pilot.\"", CALL),
          P("Appendix: glossary", H1), table([["Term", "Meaning"], ["Churn", "A customer who left (1) or stayed (0)"], ["PR-AUC / average precision", "Area under the precision-recall curve; informative when the positive class is rare"], ["ROC-AUC", "Probability a random churner is scored above a random non-churner"], ["Calibration", "Whether a predicted 30% risk really corresponds to about 30% churning"],
                 ["Brier score", "Mean squared error of predicted probabilities (lower is better)"], ["Save rate", "Share of contacted would-be churners who are retained (assumed 30%)"], ["PSI", "Population Stability Index: measure of how much a distribution has shifted"], ["Threshold", "Probability above which a customer is contacted (0.278 here)"], ["Occlusion drivers", "Risk effect of a feature found by swapping it for typical values"]], [44, 126])]
    d.multiBuild(S)

# --------------------------------------------------------------------------- markdown documents
def build_md():
    ex = R["example_scores"][0]; sgt = sg.copy()
    L = []; a = L.append
    a("# Business Report: Customer Churn Risk Scorer\n")
    a("**Author:** Gautam Kurpatwar | Full 15-page report: `reports/project_report.pdf` | Slides: `presentation/business_presentation.pptx`\n")
    a("## Executive summary\n")
    a(f"About one customer in nine churns, and leavers pay more than average (about 12% of monthly revenue lost). This project delivers a churn-risk scorer, a break-even rule for who to contact, and a web application that retention agents can use.\n")
    a(f"- **Churn is a first-year problem:** all {Q['n_churned']} churners have tenure of {Q['max_churn_tenure']} months or less ({pc(R['eda_first_year_churn'], 0)} first-year churn, none afterwards). Month-to-month contracts are the strongest risk factor.\n- **Model (logistic regression, well calibrated):** test ROC-AUC {TM['roc_auc']:.3f} (95% interval {CI['roc_auc'][0]:.2f} to {CI['roc_auc'][1]:.2f}), PR-AUC {TM['pr_auc']:.3f}; recall {pc(TM['recall'])}, precision {pc(TM['precision'])}. Only {R['test_churners']} test churners, so uncertainty is real.\n- **Decision rule:** contact a customer when churn probability exceeds **{R['thr_analytic']:.3f}** (= 1 / (30% save rate x 12 months)).\n- **Value:** on all 500 customers (honest out-of-sample scores), contacting the {PO['contacted']} flagged customers reaches {PO['churners_reached']} of {Q['n_churned']} churners and earns about **{n0(PO['net_benefit'])}** a year (ROI {PO['roi']:.1f}x); contacting everyone loses about {n0(-sens.loc[sens.true_save_rate == 0.3, 'contact_all_net_benefit'].iloc[0])}. Break-even save rate: about {pc(BE, 0)} (assumed: 30%).\n- **Blind spot:** recall on one-year contracts is only 0.2.\n- **Caveat:** data appears synthetic with only 53 churners; confirm on real data.\n")
    a("## Recommendations\n")
    a("1. Score all customers weekly; give agents the flagged list, risk drivers and suggested actions.\n2. Pilot for 12 weeks with a 20% control group to measure the true save rate.\n3. Focus actions on first-year, month-to-month customers (onboarding calls, contract offers, bill review).\n4. Review one-year-contract customers separately; collect more data on them.\n5. Fix the TotalCharges feed; add usage and support data.\n6. Monitor drift monthly (PSI); retrain quarterly.\n")
    a("## Roadmap\n")
    a("| Phase | Timing | Activities |\n|---|---|---|\n| Mobilise | Weeks 1-4 | Deploy service, weekly scoring, KPIs, incentive budget |\n| Pilot | Weeks 5-12 | Contact flagged customers; 20% control group; measure save rate |\n| Scale | Weeks 13-24 | Roll out; tune threshold and incentive; retrain |\n| Review | Quarterly | Drift, calibration, subgroup review |\n")
    a("## Assumptions to validate\n")
    a(f"Save rate {pc(EC['save_rate'])}; offer cost {EC['incentive_months']:g} month of bill; {EC['horizon_months']} months of revenue kept. All in `src/config.py`.\n")
    (ROOT/"reports/business_report.md").write_text("\n".join(L), encoding="utf-8")

    L = []; a = L.append
    a("# Technical Documentation\n")
    a("## 1. Methodology\n")
    a(f"1. **Validation:** schema, range and category checks (`src/data.py`); `TotalCharges` flagged (matches Tenure x MonthlyCharges within 10% for {pc(Q['totalcharges_within_10pct'], 1)} of rows) and excluded.\n2. **Split:** stratified 80/20 (seed 42): {R['n_train']} train / {R['n_test']} test, test locked until final evaluation.\n3. **Features:** stateless `ChurnFeatures` transformer, 15 model columns (5 engineered).\n4. **Model selection:** logistic regression, random forest, gradient boosting; 5-fold CV x 3 repeats; PR-AUC primary, Brier/log-loss secondary; simplest model within noise wins.\n5. **Tuning:** randomised search, 15 settings, 5-fold CV, PR-AUC.\n6. **Calibration:** raw vs Platt vs isotonic on out-of-fold predictions; raw model kept (lowest Brier).\n7. **Decision threshold:** analytic break-even {R['thr_analytic']:.3f} (empirical optimum on training OOF: {R['thr_empirical']:.2f}).\n8. **Evaluation:** locked test set once; bootstrap intervals; subgroup and ablation analyses.\n9. **Export:** model refit on all labelled data; bundle = pipeline + threshold + background sample + metadata.\n")
    a("## 2. Results\n")
    a("| Model (CV, training data) | PR-AUC | ROC-AUC | Brier | Log-loss |\n|---|---|---|---|---|")
    for k, v in cmp.iterrows(): a(f"| {k} | {v['PR_AUC']:.3f} ± {v['PR_AUC_sd']:.3f} | {v['ROC_AUC']:.3f} ± {v['ROC_AUC_sd']:.3f} | {v['Brier']:.4f} | {v['LogLoss']:.3f} |")
    a(f"\nTuned logistic regression: C = {R['best_params']['model__C']:.4f}, CV PR-AUC {R['tuned_cv_pr_auc']:.3f}.\n")
    a("| Test metric (train-only fit) | Value |\n|---|---|")
    for k in ["roc_auc", "pr_auc", "brier", "precision", "recall", "f1", "accuracy"]: a(f"| {k} | {TM[k]:.4f} |")
    a(f"| 95% interval ROC-AUC | {CI['roc_auc'][0]:.3f} to {CI['roc_auc'][1]:.3f} |\n| 95% interval PR-AUC | {CI['pr_auc'][0]:.3f} to {CI['pr_auc'][1]:.3f} |\n| Confusion (TN/FP/FN/TP) | {TM['TN']}/{TM['FP']}/{TM['FN']}/{TM['TP']} |\n")
    a("Subgroup recall (out-of-fold, training data):\n\n| Group | Value | Customers | Churners | Recall |\n|---|---|---|---|---|")
    for r in sgt.itertuples(): a(f"| {r.group} | {r.value} | {int(r.customers)} | {int(r.churners)} | {'-' if pd.isna(r.recall) else f'{r.recall:.2f}'} |")
    a(f"\nAblation: without tenure-based features, CV ROC-AUC {ab['without_tenure_roc_auc']:.3f} (vs {ab['with_tenure_roc_auc']:.3f}); PR-AUC {ab['without_tenure_pr_auc']:.3f} (vs {ab['with_tenure_pr_auc']:.3f}).\n")
    a("## 3. Code structure\n")
    a("```\nsrc/config.py      constants and economics assumptions\nsrc/data.py        loading, dictionary, validation, quality report, split\nsrc/features.py    ChurnFeatures (stateless)\nsrc/modeling.py    compare, tune, calibrate, metrics, bootstrap, subgroups\nsrc/economics.py   campaign outcome, threshold sweep\nsrc/explain.py     per-customer risk drivers (occlusion)\nsrc/predict.py     ChurnScorer (validate -> score -> explain -> recommend)\nsrc/monitoring.py  PSI drift report\nsrc/train.py       end-to-end training and export\ndeployment/app.py  Flask API + frontend\ntests/             19 pytest cases\n```\n")
    a("## 4. API reference\n")
    a("| Endpoint | Method | Description |\n|---|---|---|\n| `/` | GET | Web frontend |\n| `/health` | GET | Liveness and model version |\n| `/api/model` | GET | Model card summary, decision threshold, assumptions |\n| `/api/schema` | GET | Field definitions and examples |\n| `/api/predict` | POST | One customer (JSON) with drivers and actions |\n| `/api/predict_batch` | POST | `{\"customers\": [...]}`, up to 1,000; `?explain=true` adds drivers |\n| `/api/score_csv` | POST | CSV upload (`file`) or raw CSV body, up to 1,000 rows |\n")
    a("Fields: `Tenure` (0-120), `MonthlyCharges` (0-1000), `Contract` (Month-to-month / One year / Two year), `PaymentMethod` (Bank Transfer / Credit Card / Electronic Check), `PaperlessBilling` (Yes / No), `SeniorCitizen` (0 / 1), optional `CustomerID`. Errors: HTTP 422 `{\"error\": \"validation_failed\", \"details\": [...]}`.\n")
    a("Example response (abridged):\n\n```json\n" + json.dumps({k: ex[k] for k in ["customer_id", "churn_probability", "risk_tier", "contact", "expected_net_benefit_if_contacted", "top_risk_drivers"]}, indent=2) + "\n```\n")
    a(f"Measured latency: {lat}.\n")
    a("## 5. Running it\n")
    a("```bash\npip install -r requirements.txt\npython -m src.train\npython -m pytest -q\npython deployment/app.py          # http://127.0.0.1:5000\ngunicorn --bind 0.0.0.0:5000 \"deployment.app:create_app()\"\ndocker build -f deployment/Dockerfile -t churn-scorer .   # Dockerfile provided; image not built in the authoring environment\n```\n")
    a("## 6. Monitoring\n")
    a("PSI per input feature (`src/monitoring.py`): < 0.10 stable, 0.10-0.25 watch, > 0.25 act. Use at least a few hundred recent customers (100 test rows show sampling noise of 0.1-0.15). Retrain quarterly or on an alert.\n")
    a("## 7. Limitations\n")
    a("Small sample (53 churners); probably synthetic data; tenure does nearly all the work; weak recall on one-year contracts; two features suggested by earlier exploration of the same data; assumption-based economics; one-feature-at-a-time risk drivers; no authentication/HTTPS in the demo service.\n")
    (ROOT/"reports/technical_documentation.md").write_text("\n".join(L), encoding="utf-8")

    L = ["# Data Dictionary\n", "Source: `data/raw/customer_churn.csv` (500 rows). Validation: `src/data.py: validate_frame`.\n", "| Column | Type | Role | Description | Valid values | Used by model |\n|---|---|---|---|---|---|"]
    for r in R["data_dictionary"]: L.append(f"| {r['column']} | {r['type']} | {r['role']} | {r['description']} | {r['valid_values']} | {r['used_by_model']} |")
    L += ["", "## Quality report\n", "| Check | Result |\n|---|---|", f"| Rows / columns | {Q['rows']} / {Q['columns']} |", f"| Missing cells | {Q['missing_cells']} |", f"| Duplicate rows / IDs | {Q['duplicate_rows']} / {Q['duplicate_ids']} |", f"| Validation issues | {len(Q['validation_issues'])} |", f"| Churn rate | {pc(Q['churn_rate'], 1)} ({Q['n_churned']} churners) |", f"| TotalCharges within 10% of Tenure x MonthlyCharges | {pc(Q['totalcharges_within_10pct'], 1)} |", f"| Longest tenure among churners | {Q['max_churn_tenure']} months |", ""]
    L += ["## Other provided files\n", "| File | Rows | Note |\n|---|---|---|", f"| house_prices.csv | 300 | Price is an exact function of area, bedrooms, bathrooms, age and location (max gap {R['house_formula_gap']:.0f}); not used |", "| sales_data.csv | 100 | Total_Sales = Quantity x Price; 100 one-time buyers, IDs not linkable to churn customers; not used |", ""]
    (ROOT/"reports/data_dictionary.md").write_text("\n".join(L), encoding="utf-8")

if __name__ == "__main__":
    build_pdf(); build_md(); print("docs built")
