"""Builds reports/executive_summary.pdf and reports/technical_report.pdf from data/results.json + figures/."""
import json, pathlib, pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                PageBreak, KeepTogether, NextPageTemplate)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = pathlib.Path(__file__).resolve().parent.parent
R = json.loads((ROOT/"data/results.json").read_text())
df = pd.read_csv(ROOT/"data/cleaned_data.csv")
FIG = ROOT/"figures"
NAVY, TEAL, RED, GREY, LIGHT = colors.HexColor("#1F3A5F"), colors.HexColor("#2A9D8F"), colors.HexColor("#E4572E"), colors.HexColor("#8D99AE"), colors.HexColor("#F1F4F8")

ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#444444"), alignment=0)
CAP = ParagraphStyle("cap", parent=SMALL, alignment=TA_CENTER, fontName="Helvetica-Oblique", spaceBefore=2, spaceAfter=10)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=4, spaceAfter=8, keepWithNext=1)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=8, spaceAfter=4, keepWithNext=1)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=3, spaceAfter=3, alignment=0)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.6, leading=11, alignment=0, spaceAfter=0)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
CALL = ParagraphStyle("call", parent=BODY, fontSize=10, leading=14, backColor=LIGHT, borderColor=TEAL, borderWidth=0, borderPadding=7, leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=12)

def P(t, s=BODY): return Paragraph(t, s)
def B(items): return [Paragraph(i, BUL, bulletText="\u2022") for i in items]
def fig(name, w=165, cap=None, maxh=None):
    from PIL import Image as PI
    im = PI.open(FIG/name); r = im.height/im.width; h = w*r
    if maxh and h>maxh: w=maxh/r; h=maxh
    out = [Image(str(FIG/name), width=w*mm, height=h*mm)]
    if cap: out.append(P(cap, CAP))
    return KeepTogether(out)
def table(data, widths, header=True, zebra=True, fs=8.6):
    rows = [[Paragraph(str(c), CELLB if (header and i==0) else CELL) for c in r] for i,r in enumerate(data)]
    t = Table(rows, colWidths=[w*mm for w in widths], repeatRows=1 if header else 0)
    st = [("VALIGN",(0,0),(-1,-1),"TOP"),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#CCD3DD")),
          ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),("LEFTPADDING",(0,0),(-1,-1),5)]
    if header: st.append(("BACKGROUND",(0,0),(-1,0),NAVY))
    if zebra:
        for i in range(1,len(rows)):
            if i%2==0: st.append(("BACKGROUND",(0,i),(-1,i),LIGHT))
    t.setStyle(TableStyle(st)); return t

pct = lambda x,d=1: f"{x*100:.{d}f}%"
num = lambda x: f"{x:,.0f}"
sc = {s["Scenario"].split(" ")[0]: s for s in R["scenarios"]}
seg = {s["Segment"][0]: s for s in R["segments"]}
NEWC = df[df.Tenure<=12]
CONTR = NEWC[NEWC.Contract!="Month-to-month"]
lowbill, highbill = CONTR[CONTR.MonthlyCharges<=100], CONTR[CONTR.MonthlyCharges>100]
def xt(col):
    g = df.groupby(col, observed=True).Churn.agg(["size","sum","mean"]).reset_index()
    return [[str(r[col]), int(r["size"]), int(r["sum"]), pct(r["mean"])] for _,r in g.iterrows()]

# ---------- page decorations ----------
def deco(title):
    def f(c, d):
        c.saveState(); w,h = A4
        c.setFillColor(NAVY); c.rect(0,h-12*mm,w,12*mm,fill=1,stroke=0)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold",9); c.drawString(18*mm,h-7.6*mm,title)
        c.setFont("Helvetica",8.5); c.drawRightString(w-18*mm,h-7.6*mm,"Gautam Kurpatwar  |  Capstone: Customer Churn & Retention")
        c.setFillColor(GREY); c.setFont("Helvetica",8.5); c.drawCentredString(w/2,9*mm,f"Page {d.page}"); c.restoreState()
    return f

class Doc(BaseDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name in ("h1","h2"):
            if fl.style.name=="h1": self.notify("TOCEntry",(0, fl.getPlainText(), self.page))

# =====================================================================
# EXECUTIVE SUMMARY (1 page)
# =====================================================================
def exec_summary():
    out = ROOT/"reports/executive_summary.pdf"
    d = BaseDocTemplate(str(out), pagesize=A4, leftMargin=16*mm, rightMargin=16*mm, topMargin=17*mm, bottomMargin=13*mm,
                        title="Executive Summary - Customer Churn & Retention", author="Gautam Kurpatwar")
    d.addPageTemplates([PageTemplate(id="p", frames=[Frame(d.leftMargin,d.bottomMargin,d.width,d.height,id="f",leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)], onPage=deco("Executive Summary"))])
    S = []
    S.append(P("Customer Churn: Fix the First Year", ParagraphStyle("t", parent=H1, fontSize=21, leading=25, spaceAfter=2)))
    S.append(P("Executive summary of the end-to-end analysis of 500 subscription customers", SMALL))
    S.append(Spacer(1,4))
    BIG = ParagraphStyle("big", parent=CELL, fontSize=21, leading=25, fontName="Helvetica-Bold")
    def kpi(v, label, col): return [Paragraph(f"<font color='{col}'>{v}</font>", BIG), Paragraph(label, CELL)]
    kp = [[kpi(pct(R['churn_rate']), f"overall churn<br/>({R['n_churned']} of {R['n_customers']} customers)", "#E4572E"),
           kpi(pct(R['mrr_lost_pct']), f"of monthly revenue lost<br/>({num(R['churned_mrr'])} of {num(R['total_mrr'])})", "#E4572E"),
           kpi(pct(R['first_year_churn'],0), "first-year churn<br/>vs 0% after month 12", "#E4572E"),
           kpi(f"{R['lr_test_auc']:.2f}", "model ROC-AUC<br/>(hold-out sample)", "#2A9D8F")]]
    t = Table(kp, colWidths=[d.width/4]*4); t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),LIGHT),("BOX",(0,0),(-1,-1),0.5,GREY),("INNERGRID",(0,0),(-1,-1),0.5,colors.white),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7),("LEFTPADDING",(0,0),(-1,-1),8)]))
    S += [t, Spacer(1,6)]
    S.append(P("The problem", H2))
    S.append(P(f"The business loses about one in nine customers, and those customers pay more than average (churners average {R['avg_mrr_churner']:.0f} per month versus 112 for retained customers), so churn removes {pct(R['mrr_lost_pct'])} of recurring revenue. Leadership asked: <i>who leaves, when, why, and what should we do?</i>"))
    S.append(P("What we found", H2))
    S += B([f"<b>Churn is a first-year problem.</b> All {R['n_churned']} churners left within 11 months. Customers who pass month 12 did not churn at all (0 of 416). First-year customers churn at {pct(R['first_year_churn'],0)}.",
            f"<b>Month-to-month contracts are the trigger.</b> All {R['mtm_fy_churned']} first-year month-to-month customers churned, against {pct(R['contracted_fy_rate'],0)} for first-year customers on 1- or 2-year contracts (p &lt; 0.001).",
            "<b>Higher bills raise risk.</b> Churners pay about 18 more per month than retained customers (statistically significant).",
            "<b>Not drivers:</b> payment method, paperless billing and senior-citizen status show no significant effect, so campaigns built on them would waste budget.",
            f"<b>The risk can be predicted early.</b> A logistic-regression score flags churners with {pct(R['lr_recall'],0)} recall on unseen customers (AUC {R['lr_test_auc']:.2f}); a 3-level decision tree gives the same story as plain rules."])
    S.append(Spacer(1,3))
    S.append(fig("fig11_segments.png", w=150))
    S.append(P("Recommendations", H2))
    S += B(["<b>Launch a 12-month onboarding programme</b> (day-7 call; check-ins at months 1, 3, 6, 9).",
            "<b>Move new month-to-month customers to 1-year contracts</b> with a first-year incentive.",
            "<b>Bill-fit review at month 2</b> for new customers on the highest plans.",
            "<b>Run the churn-risk score weekly</b> and give the High-risk list to retention agents.",
            "<b>Fix the TotalCharges billing feed</b> (recorded totals do not match tenure x monthly bill)."])
    S.append(P(f"<b>Expected impact (illustrative):</b> cutting churn by 30% retains about {sc['Target']['Customers retained']} customers and protects roughly <b>{num(sc['Target']['Annual revenue saved'])}</b> of annual revenue against a programme cost of about {num(sc['Target']['Programme cost'])} (ROI {sc['Target']['ROI']:.1f}x). "
               "Figures rest on stated assumptions and a 500-customer snapshot; validate with finance before committing budget.", CALL))
    d.build(S)

# =====================================================================
# TECHNICAL REPORT
# =====================================================================
def tech_report():
    out = ROOT/"reports/technical_report.pdf"
    d = Doc(str(out), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=16*mm,
            title="Technical Report - Customer Churn & Retention Analysis", author="Gautam Kurpatwar")
    fr = Frame(d.leftMargin,d.bottomMargin,d.width,d.height,id="f")
    d.addPageTemplates([PageTemplate(id="cover", frames=[fr], onPage=lambda c,dd:None),
                        PageTemplate(id="body", frames=[fr], onPage=deco("Technical Report"))])
    S = []
    # ---- cover
    S.append(Spacer(1,55*mm))
    S.append(P("Customer Churn &amp; Retention Analysis", ParagraphStyle("ct", parent=H1, fontSize=30, leading=36, textColor=NAVY, alignment=0)))
    S.append(P("Technical Report: end-to-end business analysis with recommendations and implementation plan", ParagraphStyle("cs", parent=BODY, fontSize=14, leading=19, textColor=TEAL, alignment=0)))
    S.append(Spacer(1,14*mm))
    S.append(table([["Project","Complete Business Analysis Project (Capstone)"],["Author","Gautam Kurpatwar"],["Dataset","500 customers, 9 raw fields (data/raw_data.csv)"],
                    ["Methods","Data-quality audit, EDA, hypothesis tests, logistic regression, decision tree, segmentation, ROI scenarios"],
                    ["Tools","Python 3 (pandas, NumPy, SciPy, statsmodels, scikit-learn, matplotlib, seaborn), Jupyter"],
                    ["Repository","Notebooks 1-3 and capstone_analysis.ipynb reproduce every number and chart in this report"]],[32,138],header=False))
    S += [NextPageTemplate("body"), PageBreak()]
    # ---- TOC
    S.append(P("Contents", H1))
    toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t0", fontName="Helvetica", fontSize=11, leading=22, leftIndent=0),
                                               ParagraphStyle("t1", fontName="Helvetica", fontSize=9.5, leading=14, leftIndent=14, textColor=colors.HexColor("#444444"))]
    S += [toc, PageBreak()]

    # ---- 1 Introduction
    S.append(P("1. Introduction and business problem", H1))
    S.append(P("Subscription businesses grow only if they keep the customers they win. This project analyses a customer-level snapshot of 500 subscribers of a monthly-billed service and asks a practical management question: <b>who is leaving, when, why, and what should the business do about it?</b> The work follows the five phases of the capstone brief: planning, data preparation, exploratory analysis, advanced analysis, and insights with recommendations."))
    S.append(P("1.1 Objectives", H2))
    S += B(["Quantify churn and the monthly recurring revenue (MRR) it removes.","Identify which customer characteristics are statistically linked to churn, and which are not.",
            "Build and validate a model that flags at-risk customers early.","Translate findings into prioritised recommendations, an implementation plan, KPIs and an expected financial return."])
    S.append(P("1.2 Success metrics", H2))
    S.append(table([["Metric","Baseline (this analysis)","Target"],
        ["Overall churn rate",pct(R['churn_rate']),"Reduce by 25-30% within two quarters of launch"],
        ["First-year churn rate",pct(R['first_year_churn']),"Below 45% (about 30% relative reduction)"],
        ["MRR lost to churn",f"{num(R['churned_mrr'])} per month ({pct(R['mrr_lost_pct'])} of MRR)","Reduce proportionally to churn"],
        ["Model ROC-AUC (hold-out)",f"{R['lr_test_auc']:.2f}","At least 0.80 (achieved); monitor monthly"]],[48,62,60]))
    S.append(Spacer(1,6))
    S.append(P("1.3 Scope and a note on the data", H2))
    S.append(P("The analysis uses one dataset, <font face='Courier'>customer_churn.csv</font> (500 rows), which meets the project's 500-row minimum. It is a cross-section: each customer appears once with a churn flag, so we can study <i>who</i> churned and at what tenure, but we cannot observe month-by-month behaviour over time. The values look clean and highly regular, which suggests the file may be simulated or heavily processed. The report therefore treats results as a rigorous demonstration of method on this data, and flags where conclusions need confirmation on live business data."))

    S.append(P("1.4 Analytical approach", H2))
    S.append(P("Five analysis techniques are applied, each answering a specific business question. Notebook references point to the repository."))
    S.append(table([["Technique","Business question","Where"],
        ["Data-quality audit and logic checks","Can we trust the data, and which fields should be used?","Notebook 1"],
        ["Exploratory analysis and visualisation","What do churners look like, and when do they leave?","Notebook 2"],
        ["Hypothesis testing (chi-square, Mann-Whitney U)","Which differences are real rather than chance?","Notebook 3, section 1"],
        ["Logistic regression and decision tree","Can we predict churn early, and with what rules?","Notebook 3, sections 2-3"],
        ["Segmentation and ROI scenario modelling","Where should money be spent and what return is plausible?","Notebook 3, sections 4-5"]],[62,80,28]))
    # ---- 2 Data
    S.append(P("2. Data description and quality audit", H1))
    S.append(P("2.1 Fields", H2))
    S.append(table([["Field","Type","Description"],["CustomerID","Text","Unique customer identifier (C00001 to C00500)"],["Tenure","Integer","Months as a customer (1 to 71)"],
        ["MonthlyCharges","Integer","Current monthly bill (20 to 199 currency units)"],["TotalCharges","Integer","Cumulative amount billed, as recorded"],["Contract","Category","Month-to-month, One year, Two year"],
        ["PaymentMethod","Category","Credit Card, Electronic Check, Bank Transfer"],["PaperlessBilling","Category","Yes / No"],["SeniorCitizen","Binary","1 = senior citizen"],["Churn","Binary","1 = customer churned (target variable)"]],[36,22,112]))
    S.append(P("2.2 Quality checks", H2))
    a = R["audit"]
    S.append(table([["Check","Result"],["Rows / columns",f"{a['rows']} / {a['columns']}"],["Missing values",str(a["missing_cells"])],["Duplicate rows / duplicate customer IDs",f"{a['duplicate_rows']} / {a['duplicate_customer_ids']}"],
        ["Zero or negative tenure",str(a["negative_or_zero_tenure"])],["Churn values other than 0/1",str(a["churn_not_0_1"])],["IQR outliers (Tenure, MonthlyCharges)",f"{R['outliers']['Tenure']} / {R['outliers']['MonthlyCharges']}"],
        ["TotalCharges consistent with Tenure x MonthlyCharges (within 10%)",f"Only {pct(R['dq_within10'])} of rows"]],[110,60]))
    S.append(Spacer(1,6))
    S.append(P(f"<b>Key data-quality finding.</b> A cumulative bill should be roughly tenure multiplied by the monthly charge. In this file only {pct(R['dq_within10'])} of customers satisfy that within 10%, and the correlation between the two quantities is {R['dq_corr']:.2f}, i.e. none. A customer with three months of tenure can show thousands in cumulative charges (Figure 1). <b>TotalCharges was therefore excluded from modelling</b>; including it would add noise rather than signal. In a real engagement this would be escalated to the owner of the billing data.", CALL))
    S.append(fig("fig01_data_quality_totalcharges.png", 150, "Figure 1. Recorded TotalCharges versus the expected Tenure x MonthlyCharges. Points should hug the dashed line but do not."))

    # ---- 3 Cleaning
    S.append(P("3. Data preparation and feature engineering", H1))
    S.append(P("The raw file needed little repair, so preparation focused on typing, validation and useful derived fields. Every step is coded in <font face='Courier'>notebooks/1_data_cleaning.ipynb</font> and the output is saved as <font face='Courier'>data/cleaned_data.csv</font>."))
    S.append(table([["Step","Action","Outcome"],["Typing","Categorical fields cast to category; flags cast to integer","Consistent dtypes"],
        ["Validation","Missing, duplicate, range and logic checks","No structural errors; TotalCharges flagged"],
        ["TenureBand","Bins 0-12, 13-24, 25-48, 49-72 months","Lifecycle-stage analysis"],["NewCustomer","Flag for Tenure <= 12","First-year segment"],
        ["ChargeBand","Quartiles of MonthlyCharges (Low to High)","Price-sensitivity analysis"],["MRR_AtRisk","MonthlyCharges x Churn","Revenue lost to churn"]],[30,85,55]))
    S.append(Spacer(1,4))
    S.append(P("The cleaned dataset has 500 rows and 14 columns. The scored output (<font face='Courier'>data/scored_customers.csv</font>) adds each customer's risk tier and action segment, ready to be used by a retention team."))

    # ---- 4 EDA
    S.append(P("4. Exploratory data analysis", H1))
    S.append(P("4.1 Size of the problem", H2))
    S.append(P(f"{R['n_churned']} of {R['n_customers']} customers churned ({pct(R['churn_rate'])}; bootstrap 95% interval {pct(R['overall_ci'][0])} to {pct(R['overall_ci'][1])}). Because churners pay more than average, they account for {pct(R['mrr_lost_pct'])} of monthly recurring revenue: {num(R['churned_mrr'])} out of {num(R['total_mrr'])} per month, or about {num(R['annual_loss'])} per year."))
    S.append(fig("fig02_churn_overview.png", 150, "Figure 2. Churn is about 1 in 9 customers but 12% of recurring revenue."))
    S.append(P("4.2 Tenure: when customers leave", H2))
    S.append(P(f"Tenure is the clearest pattern in the data. The longest-tenured churner left at month 11 and the average churner left at month 6, versus an average tenure of 40 months for retained customers. Among the 84 first-year customers, {pct(R['first_year_churn'],0)} churned (Wilson 95% interval {pct(R['first_year_ci'][0],0)} to {pct(R['first_year_ci'][1],0)}). Among customers beyond month 12 (416 customers) there was no churn. Churn is spread across months 1 to 11 rather than concentrated at one moment (Figure 4), so retention effort has to cover the whole first year, not a single milestone."))
    S.append(fig("fig03_tenure.png", 165, "Figure 3. Every churner sits to the left of the 12-month line."))
    S.append(fig("fig04_first_year_monthly.png", 130, "Figure 4. First-year churn rate by tenure month (labels show customers at risk; month 12 has a single customer)."))
    S.append(P("4.3 Contract, payment method and billing", H2))
    S.append(P("Overall, month-to-month customers churn at 20.6%, against 4.3% for one-year and 6.9% for two-year contracts. Payment method shows modest differences (Bank Transfer 6.9%, Electronic Check 11.0%, Credit Card 13.5%) that are not statistically significant, and paperless billing (11.1% vs 10.1%) and senior status (10.0% vs 11.2%) show essentially no difference."))
    S.append(fig("fig05_categorical_churn.png", 168, "Figure 5. Churn rate by contract type, payment method and paperless billing."))
    S.append(P("4.4 Price sensitivity", H2))
    S.append(P("Churners pay more per month (mean 129.8 versus 111.7). Churn climbs from 6.3% in the lowest-charge quartile to 14.4% in the second-highest quartile, then eases slightly in the top quartile (12.2%). The relationship is positive but not perfectly monotonic."))
    S.append(fig("fig06_price.png", 160, "Figure 6. Monthly charges for churned vs retained customers, and churn by charge quartile."))
    S.append(P("4.5 Where risk concentrates", H2))
    S.append(P(f"Combining the two strongest signals shows the risk pocket clearly. Among first-year customers, every month-to-month customer churned regardless of price band. Among first-year customers on a 1- or 2-year contract, the bill made the difference: <b>{int(lowbill.Churn.sum())} of {len(lowbill)} churned when the monthly bill was 100 or less, versus {int(highbill.Churn.sum())} of {len(highbill)} ({pct(highbill.Churn.mean(),0)}) when it was above 100</b>. Total charges are unrelated to churn (correlation 0.00), consistent with the data-quality finding above."))
    S.append(fig("fig07_heatmap_first_year.png", 118, "Figure 7. First-year churn by contract and charge band (percentage and customers)."))
    S.append(fig("fig08_correlation.png", 95, "Figure 8. Correlation matrix. Tenure has the strongest link with churn (-0.51)."))

    S.append(P("4.6 Customer profile: churned versus retained", H2))
    g = df.groupby("ChurnLabel")
    S.append(table([["Characteristic","Churned (53)","Retained (447)"],
        ["Average tenure (months)", f"{g.Tenure.mean()['Churned']:.1f}", f"{g.Tenure.mean()['Retained']:.1f}"],
        ["Median tenure (months)", f"{g.Tenure.median()['Churned']:.0f}", f"{g.Tenure.median()['Retained']:.0f}"],
        ["Average monthly charge", f"{g.MonthlyCharges.mean()['Churned']:.1f}", f"{g.MonthlyCharges.mean()['Retained']:.1f}"],
        ["Median monthly charge", f"{g.MonthlyCharges.median()['Churned']:.0f}", f"{g.MonthlyCharges.median()['Retained']:.0f}"],
        ["On month-to-month contract", "66.0%", "30.2%"],["On one-year contract","15.1%","39.8%"],["On two-year contract","18.9%","30.0%"],
        ["Senior citizens", pct(df[df.Churn==1].SeniorCitizen.mean()), pct(df[df.Churn==0].SeniorCitizen.mean())]],[70,50,50]))
    S.append(Spacer(1,4))
    S.append(P("The typical churner is a recent customer (median six months) on a month-to-month plan paying a higher-than-average bill. Age profile (senior status) does not distinguish the groups."))

    # ---- 5 Hypothesis
    S.append(P("5. Statistical testing", H1))
    S.append(P("Visual patterns were confirmed with formal tests at a 5% significance level. Categorical drivers were tested with the chi-square test of independence (effect size: Cramer's V). Numeric drivers were compared between churned and retained customers with the Mann-Whitney U test, chosen over the t-test because tenure is far from normally distributed among churners (effect size: rank-biserial correlation)."))
    rows = [["Variable","Test","Statistic","p-value","Effect size","Significant?"]]+[[t["Variable"],t["Test"],t["Statistic"],t["p_value"],t["Effect_size"],t["Significant (a=0.05)"]] for t in R["tests"]]
    S.append(table(rows,[32,32,24,26,26,30]))
    S.append(Spacer(1,6))
    S += B(["<b>Tenure</b> (effect 0.93) and <b>contract type</b> (V = 0.24) are strongly associated with churn.",
            "<b>Monthly charges</b> are significant (p = 0.018) with a small-to-moderate effect (0.20).",
            "<b>Payment method, paperless billing and senior status are not significant</b> (p = 0.14, 0.83, 0.80). Retention budget should not be targeted on them."])
    S.append(P(f"<b>Controlling for tenure.</b> Because contract type could simply reflect tenure, we repeated the contract test on first-year customers only. The association remained very strong (chi-square p = {R['fy_chi2_p']:.1e}): month-to-month first-year customers churned {pct(R['mtm_fy_rate'],0)} of the time ({R['mtm_fy_churned']} of {R['mtm_fy_n']}) versus {pct(R['contracted_fy_rate'],0)} for contracted ones, a risk ratio of {R['mtm_fy_rate']/R['contracted_fy_rate']:.1f}."))

    # ---- 6 Models
    S.append(P("6. Predictive modelling", H1))
    S.append(P("6.1 Set-up", H2))
    S.append(P(f"Predictors: tenure, monthly charges, contract, payment method, paperless billing, senior status (TotalCharges excluded). The data was split 75/25 into training (375) and hold-out test (125; {R['test_churners']} churners) samples, stratified on churn, and models were also assessed with 5-fold stratified cross-validation. Class weights were balanced so the minority class (churners) is not ignored."))
    S.append(P("6.2 Logistic regression", H2))
    S.append(P(f"The regularised logistic regression achieved a cross-validated ROC-AUC of {R['lr_cv_auc']:.3f} (sd {R['lr_cv_sd']:.3f}) and {R['lr_test_auc']:.3f} on the hold-out sample. At the default 0.5 threshold it caught every churner in the test set (recall {pct(R['lr_recall'],0)}) with precision of {pct(R['lr_precision'],0)}: 9 retained customers were flagged unnecessarily (Figure 10). For a retention programme, missing a churner costs more than a wasted check-in call, so a high-recall setting is appropriate."))
    S.append(P("Standardised coefficients (Figure 10) show tenure as the dominant protective factor, followed by one-year and two-year contracts. Higher monthly charges push risk up. Payment method and paperless billing coefficients are close to zero, in line with the hypothesis tests. A statsmodels fit shows the same signs; tenure's odds ratio is extreme because the classes are almost perfectly separated by tenure, so individual odds ratios should be read directionally rather than literally."))
    S.append(P("6.3 Decision tree", H2))
    S.append(P(f"A depth-3 tree (cross-validated AUC {R['tree_cv_auc']:.3f}, hold-out {R['tree_test_auc']:.3f}) gives rules a manager can use without a model:"))
    S += B(["Tenure over 11 months: <b>retained</b>, whatever the contract.","Tenure up to 11 months on a month-to-month or two-year contract: <b>churn</b> (the tree treats the whole branch as high risk).",
            "Tenure up to 11 months on a one-year contract: churn only if the monthly bill is above 100."])
    S.append(P(f"<b>A sharper rule from the data.</b> The depth-3 tree is deliberately shallow and lumps all two-year customers together. Looking directly at first-year customers gives a cleaner picture: customers on a 1- or 2-year contract with a bill of 100 or less did not churn ({int(lowbill.Churn.sum())} of {len(lowbill)}), while every month-to-month customer did ({R['mtm_fy_churned']} of {R['mtm_fy_n']}) and contracted customers with bills above 100 churned at {pct(highbill.Churn.mean(),0)}. In plain words: <i>a new customer is at risk if they are on month-to-month, or if their bill is above 100.</i> This two-line rule is the easiest version to hand to a retention team."))
    S.append(fig("fig09_decision_tree.png", 165, "Figure 9. Decision tree (depth 3). Blue leaves predict churn, orange leaves predict retention."))
    S.append(fig("fig10_model_performance.png", 172, "Figure 10. ROC curves, confusion matrix (logistic regression) and standardised coefficients."))
    S.append(P("<b>Interpreting model quality honestly.</b> AUC values near 0.99 are unusually high. They arise because every churner in this file has tenure below 12 months, so one feature almost separates the classes. Two cautions follow: (1) the model is mostly a new-customer detector, so its added value over the simple rule 'tenure up to 11 months on a month-to-month contract' is modest; and (2) with only 53 churners, test results rest on 13 positive cases and should be re-validated on a larger, time-split sample before production use.", CALL))

    # ---- 7 Segmentation
    S.append(P("7. Customer segmentation and revenue at risk", H1))
    S.append(P("To turn the analysis into action, customers were grouped into three practical segments using the simple rules found above, and also scored into probability-based risk tiers."))
    S.append(table([["Segment","Customers","Churned","Churn rate","Monthly revenue","Revenue lost (monthly)"]]+
        [[s["Segment"],s["customers"],s["churned"],pct(s["churn_rate"],0),num(s["mrr"]),num(s["churned_mrr"])] for s in R["segments"]],[56,22,22,24,24,22]))
    S.append(Spacer(1,6))
    S.append(P("Risk tiers from the logistic score line up with reality: the High tier (81 customers) contains 52 of the 53 churners (64% churn rate), the Medium tier one, and the Low tier none. Segment A (new customers on month-to-month plans) is small, 7% of customers, but already accounts for 61% of the revenue lost to churn."))
    S.append(fig("fig11_segments.png", 160, "Figure 11. Churn rate and lost monthly revenue by action segment."))

    # ---- 8 Impact
    S.append(P("8. Business impact and ROI scenarios", H1))
    S.append(P(f"Customers who churn pay an average of {R['avg_mrr_churner']:.0f} per month, so each retained customer is worth about {R['avg_mrr_churner']*12:,.0f} of revenue over 12 months. The scenarios below apply a 15%, 30% and 45% reduction in churn to a cohort that behaves like this sample. Programme cost assumes a one-month bill credit for each first-year customer ({num(R['cost_incentive'])}) plus 25 per first-year customer for outreach ({num(R['cost_fixed'])})."))
    rows = [["Scenario","Customers retained","Annual revenue saved","Programme cost","Net benefit","ROI"]]+[[s["Scenario"],s["Customers retained"],num(s["Annual revenue saved"]),num(s["Programme cost"]),num(s["Net benefit"]),f"{s['ROI']:.2f}x"] for s in R["scenarios"]]
    S.append(table(rows,[46,26,30,26,24,18]))
    S.append(Spacer(1,6))
    S.append(fig("fig12_roi_scenarios.png", 130, "Figure 12. Annual revenue saved under three churn-reduction scenarios versus programme cost."))
    S.append(P("<b>How to read this table.</b> The programme roughly breaks even if churn falls by 15%, and returns about 1.1x its cost at the 30% target. These are planning estimates built on stated assumptions (incentive size, outreach cost, 12 months of retained revenue), not forecasts. Costs are deliberately conservative because the incentive is paid to every first-year customer, including those who would have stayed. A pilot with a control group (Section 10) is the way to replace assumptions with measured results.", CALL))

    S.append(P("8.1 Sensitivity to the cost assumptions", H2))
    S.append(P("Because the incentive size is the largest cost driver, the table shows net benefit across churn-reduction levels and incentive sizes (outreach cost fixed at 25 per first-year customer; each retained customer worth 12 months of the average churner's bill)."))
    n_fy, avg_fy = len(NEWC), NEWC.MonthlyCharges.mean()
    hdr = ["Churn reduction"]+[f"Credit = {m:g} month{'s' if m!=1 else ''} of bill" for m in (0,0.5,1,1.5)]
    rows = [hdr]
    for red in (0.10,0.15,0.20,0.30,0.45):
        saved = round(R["n_churned"]*red)*R["avg_mrr_churner"]*12
        rows.append([f"{int(red*100)}% ({round(R['n_churned']*red)} customers)"]+[num(saved-(m*avg_fy*n_fy+25*n_fy)) for m in (0,0.5,1,1.5)])
    S.append(table(rows,[40,32,32,32,32]))
    S.append(Spacer(1,4))
    tgt = len(NEWC[(NEWC.Contract=="Month-to-month")|(NEWC.MonthlyCharges>100)])
    tgt_ch = int(NEWC[(NEWC.Contract=="Month-to-month")|(NEWC.MonthlyCharges>100)].Churn.sum())
    S.append(P(f"Net benefit is positive in most cells once churn falls by 20% or more, and at a 15% reduction it stays positive unless the credit reaches one and a half months of bill. Cost can also be trimmed by targeting: the two-line rule from Section 6.3 (month-to-month, or bill above 100) selects {tgt} of the {n_fy} first-year customers yet contains {tgt_ch} of the {R['n_churned']} churners, so incentives and outreach cost about {pct(1-tgt/n_fy,0)} less with no churner left out of scope in this sample. Out of sample, some churners will fall outside the rule, so a broader safety net for the first 90 days is sensible."))
    # ---- 9 Recommendations
    S.append(P("9. Recommendations", H1))
    S.append(table([["#","Recommendation","Evidence","Owner"],
        ["1","<b>12-month onboarding and early-life programme:</b> welcome call at day 7; check-ins at months 1, 3, 6 and 9; proactive help with set-up and billing questions.","100% of churn occurs before month 12; no clear single drop-off month.","Customer Success"],
        ["2","<b>Convert new month-to-month customers to 1-year contracts</b> with a first-year incentive (for example, one month's credit or a price lock).",f"{R['mtm_fy_churned']}/{R['mtm_fy_n']} first-year month-to-month churned vs {pct(R['contracted_fy_rate'],0)} on contracts.","Sales / Pricing"],
        ["3","<b>Bill-fit review at month 2</b> for new customers on the highest-priced plans; offer plan-fit options before dissatisfaction builds.","Churners pay about 18 more per month (p = 0.018); highest risk among bills above 100.","Pricing / Support"],
        ["4","<b>Deploy the churn-risk score</b> as a weekly list; High-tier customers get priority outreach.","Hold-out AUC 0.99, recall 100%; High tier holds 52 of 53 churners.","Data / MIS"],
        ["5","<b>Do not target payment method, paperless billing or senior status.</b>","Differences are not statistically significant.","Marketing"],
        ["6","<b>Repair the TotalCharges feed</b> and add data-validation rules to billing exports.","Only 6% of rows reconcile with tenure x monthly bill.","Billing / IT"]],[8,76,56,30]))

    # ---- 10 Implementation
    S.append(P("10. Implementation plan", H1))
    S.append(P("10.1 Roadmap", H2))
    S.append(table([["Phase","Timing","Key activities","Deliverable"],
        ["Mobilise","Weeks 1-4","Appoint owner; approve incentive budget; fix TotalCharges feed; define weekly churn-score job; agree KPI dashboard","Charter, data fix, baseline KPIs"],
        ["Pilot","Weeks 5-12","Launch onboarding programme and contract-conversion offer for new customers; randomly hold out 20% as a control group; run weekly risk list","Pilot results vs control"],
        ["Scale","Weeks 13-24","Roll out what worked to all new customers; refine incentive size and bill-fit rules; retrain model on the new data","Full roll-out, updated model"],
        ["Optimise","Month 7 onward","Quarterly model review; test additional levers (plan fit, service quality); extend lifecycle programme beyond year 1 if churn emerges","Quarterly retention review"]],[22,24,86,38]))
    S.append(P("10.2 KPIs and monitoring", H2))
    S.append(table([["KPI","Definition","Baseline","Review"],
        ["First-year churn","Churned first-year customers / first-year customers",pct(R['first_year_churn'],0),"Monthly"],
        ["Month-to-month share of new customers","New customers on month-to-month plans / all new customers","42% (35 of 84)","Monthly"],
        ["Contract conversion rate","New month-to-month customers converting to a contract","Not measured","Monthly"],
        ["Revenue lost to churn","MRR of customers lost per month",f"{num(R['churned_mrr'])} in this sample","Monthly"],
        ["Model health","Hold-out AUC and recall on recent customers",f"{R['lr_test_auc']:.2f} / {pct(R['lr_recall'],0)}","Quarterly"]],[40,70,34,26]))
    S.append(P("10.3 Risks and mitigations", H2))
    S.append(table([["Risk","Impact","Mitigation"],
        ["Incentives given to customers who would have stayed","Lower ROI","Target by risk tier; measure against the control group; cap incentive size"],
        ["Model degrades as customer mix changes","Missed churners","Quarterly retraining; monitor recall; keep the simple rule-based segments as fallback"],
        ["Small sample (53 churners) overstates certainty","Wrong decisions","Pilot with control; re-run analysis on full customer base and a time-based split"],
        ["Contract push reduces sign-ups","Lower acquisition","Offer choice (price lock vs credit); track acquisition alongside churn"],
        ["Data errors (TotalCharges) hide other issues","Bad inputs","Add validation checks to billing exports; log and review exceptions"]],[60,28,82]))

    # ---- 11 Limitations
    S.append(P("11. Limitations and further work", H1))
    S += B(["<b>Snapshot data.</b> One row per customer cannot show behaviour over time; survival analysis (Kaplan-Meier, Cox) needs sign-up and churn dates.",
            "<b>Small number of churners.</b> 53 events limit the precision of model estimates and the number of predictors that can be reliably used.",
            "<b>Unusually clean patterns.</b> Zero churn after month 12 and 100% churn in one segment are rarely seen in real data, so findings should be re-tested on production data.",
            "<b>Missing drivers.</b> Service usage, support tickets, competitor pricing and satisfaction scores were not available but typically explain much of churn.",
            "<b>Cost assumptions.</b> Incentive and outreach costs are illustrative and should be replaced with finance-approved numbers.",
            "<b>Correlation, not causation.</b> A contract-conversion offer should be tested experimentally before assuming it will cut churn."])
    S.append(P("12. Reproducibility", H1))
    S.append(P("All results come from code in this repository. Install dependencies with <font face='Courier'>pip install -r requirements.txt</font>, then run the three notebooks in order (or the consolidated <font face='Courier'>capstone_analysis.ipynb</font>). Random seeds are fixed (42) for the train/test split, cross-validation, bootstrap and decision tree. Notebook 1 writes <font face='Courier'>data/cleaned_data.csv</font> and <font face='Courier'>data/results.json</font>; Notebook 3 appends model metrics and writes <font face='Courier'>data/scored_customers.csv</font>. The PDF reports and the presentation are generated from <font face='Courier'>data/results.json</font> by scripts in <font face='Courier'>src/</font>, so documents and analysis cannot drift apart."))
    S.append(P("Appendix A: churn rate by every segment variable", H1))
    S.append(P("Counts and churn rates for each categorical or banded variable (full data, 500 customers)."))
    for title,col in [("Contract","Contract"),("Payment method","PaymentMethod"),("Paperless billing","PaperlessBilling"),("Senior citizen (1 = yes)","SeniorCitizen"),("Tenure band","TenureBand"),("Monthly-charge quartile","ChargeBand")]:
        S.append(KeepTogether([P(title, H2), table([[title,"Customers","Churned","Churn rate"]]+xt(col),[70,32,32,36])]))
    S.append(P("Appendix B: model details", H1))
    S.append(P(f"<b>Logistic regression</b> (L2 regularisation C = 0.5, standardised inputs, balanced class weights). Hold-out results on {R['test_n']} customers ({R['test_churners']} churners): ROC-AUC {R['lr_test_auc']:.3f}; precision {R['lr_precision']:.2f}; recall {R['lr_recall']:.2f}; F1 {R['lr_f1']:.2f}. Five-fold cross-validated AUC {R['lr_cv_auc']:.3f} (sd {R['lr_cv_sd']:.3f}). Standardised coefficients:"))
    S.append(table([["Feature","Coefficient","Direction"]]+[[k,f"{v:.3f}","raises churn risk" if v>0 else "lowers churn risk"] for k,v in sorted(R["coef"].items(), key=lambda kv: kv[1])],[70,35,50]))
    S.append(Spacer(1,6))
    S.append(P(f"<b>Decision tree</b> (max depth 3, minimum 8 customers per leaf, balanced class weights). Hold-out ROC-AUC {R['tree_test_auc']:.3f}; precision {R['tree_precision']:.2f}; recall {R['tree_recall']:.2f}; five-fold cross-validated AUC {R['tree_cv_auc']:.3f}."))
    S.append(P("<b>Risk tiers</b> (from the full-data logistic score): High = probability above 0.6, Medium = 0.2 to 0.6, Low = below 0.2.", BODY))
    S.append(table([["Risk tier","Customers","Actual churners","Actual churn rate","Monthly revenue"]]+[[t["RiskTier"],t["customers"],t["churned"],pct(t["actual_churn_rate"]),num(t["mrr"])] for t in R["risk_tiers"]],[30,30,34,38,38]))
    S.append(Spacer(1,6))
    S.append(P("Appendix C: glossary", H1))
    S.append(table([["Term","Meaning"],["Churn","A customer who has left the service (Churn = 1)"],["MRR","Monthly recurring revenue: the sum of customers' monthly charges"],
        ["ROC-AUC","Probability that the model ranks a random churner above a random retained customer (0.5 = chance, 1.0 = perfect)"],["Recall","Share of actual churners the model catches"],["Precision","Share of flagged customers who actually churn"],
        ["Chi-square test","Tests whether two categorical variables are associated"],["Mann-Whitney U","Rank-based test comparing a numeric variable between two groups"],["Cramer's V","Strength of association for a chi-square test (0 to 1)"],["Wilson interval","Confidence interval for a proportion that behaves well with small samples"]],[36,134]))
    d.multiBuild(S)

if __name__ == "__main__":
    exec_summary(); tech_report(); print("reports built")
