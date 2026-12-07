"""
generate_report.py
Builds statistical_report.pdf from results.json + figures/ (all produced by statistical_analysis.ipynb).
Requires: reportlab   (pip install reportlab)
Run:      python generate_report.py
"""
import json, os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, Image,
                                PageBreak, KeepTogether, NextPageTemplate, ListFlowable, ListItem)
from reportlab.platypus.tableofcontents import TableOfContents

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
for nm, fn in [("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"), ("DV-BI", "DejaVuSans-BoldOblique.ttf")]:
    pdfmetrics.registerFont(TTFont(nm, os.path.join(FONT_DIR, fn)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

R = json.load(open("results.json"))
NAVY, TEAL, LIGHT, GREY = colors.HexColor("#1F3A5F"), colors.HexColor("#2A7F8E"), colors.HexColor("#EEF3F8"), colors.HexColor("#555555")
W = A4[0] - 4 * cm

# ------------------------------------------------------------------ styles
body = ParagraphStyle("body", fontName="DV", fontSize=9.2, leading=14, alignment=TA_JUSTIFY, spaceAfter=6)
small = ParagraphStyle("small", parent=body, fontSize=8, leading=11, alignment=TA_LEFT, spaceAfter=3)
cap = ParagraphStyle("cap", parent=body, fontName="DV-I", fontSize=8, leading=10.5, alignment=TA_CENTER, textColor=GREY, spaceAfter=10)
h1 = ParagraphStyle("H1", fontName="DV-B", fontSize=16, leading=20, textColor=NAVY, spaceBefore=4, spaceAfter=8, keepWithNext=1)
h2 = ParagraphStyle("H2", fontName="DV-B", fontSize=11.5, leading=15, textColor=TEAL, spaceBefore=9, spaceAfter=4, keepWithNext=1)
h2n = ParagraphStyle("H2n", parent=h2)
h1n = ParagraphStyle("H1n", fontName="DV-B", fontSize=16, leading=20, textColor=NAVY, spaceBefore=4, spaceAfter=8)
h3 = ParagraphStyle("H3", fontName="DV-B", fontSize=9.6, leading=13, textColor=NAVY, spaceBefore=6, spaceAfter=2, keepWithNext=1)
cell = ParagraphStyle("cell", fontName="DV", fontSize=7.8, leading=10, alignment=TA_LEFT)
cellb = ParagraphStyle("cellb", parent=cell, fontName="DV-B", textColor=colors.white)
cellr = ParagraphStyle("cellr", parent=cell, alignment=2)
bullet = ParagraphStyle("bullet", parent=body, spaceAfter=2, alignment=TA_LEFT)

# ------------------------------------------------------------------ helpers
def P(t, s=body): return Paragraph(t, s)
def H1(t): return Paragraph(t, h1)
def H2(t): return Paragraph(t, h2)
def H3(t): return Paragraph(t, h3)
def H2n(t): return Paragraph(t, h2n)
def bullets(items, style=bullet):
    return ListFlowable([ListItem(Paragraph(i, style), leftIndent=12) for i in items], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontName="DV", bulletFontSize=8)
def numbered(items):
    return ListFlowable([ListItem(Paragraph(i, bullet), leftIndent=14) for i in items], bulletType="1", leftIndent=14,
                        bulletFontName="DV-B", bulletFontSize=8.5)
def box(title, text, color=LIGHT, edge=TEAL):
    t = Table([[Paragraph(f"<b>{title}</b><br/>{text}", ParagraphStyle("bx", parent=body, spaceAfter=0, alignment=TA_LEFT))]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return KeepTogether([t, Spacer(1, 6)])

def table(rows, widths, header=True, align_right_from=1, zebra=True, font=7.8):
    data = []
    for i, r in enumerate(rows):
        row = []
        for j, c in enumerate(r):
            if i == 0 and header: row.append(Paragraph(str(c), cellb))
            else: row.append(Paragraph(str(c), cellr if (j >= align_right_from and align_right_from >= 0) else cell))
        data.append(row)
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C5CED8")),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header: st.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if i % 2 == 0: st.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(st))
    return t

def fig(name, caption, width=W):
    path = f"figures/{name}.png"; iw, ih = ImageReader(path).getSize()
    return KeepTogether([Image(path, width=width, height=width * ih / iw), Paragraph(caption, cap)])

def n0(v): return f"{v:,.0f}"
def n1(v): return f"{v:,.1f}"
def n2(v): return f"{v:,.2f}"
def n3(v): return f"{v:,.3f}"
def pct(v, d=1): return f"{v*100:.{d}f}%"
def pf(p): return "&lt; 0.0001" if p < 1e-4 else (f"{p:.1e}" if p < 1e-3 else f"{p:.4f}")

# ------------------------------------------------------------------ document with TOC
class Doc(BaseDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name in ("H1", "H2"):
            lvl = 0 if fl.style.name == "H1" else 1
            key = f"h{self.seq.nextf('toc')}"; self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (lvl, fl.getPlainText(), self.page, key))

def on_body(c, d):
    c.saveState(); c.setFont("DV", 7.5); c.setFillColor(GREY)
    c.drawString(2 * cm, A4[1] - 1.3 * cm, "Statistical Business Analysis - Internship Project Report")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {d.page}")
    c.setStrokeColor(colors.HexColor("#C5CED8")); c.line(2 * cm, A4[1] - 1.45 * cm, A4[0] - 2 * cm, A4[1] - 1.45 * cm)
    c.restoreState()

def on_cover(c, d):
    c.saveState(); c.setFillColor(NAVY); c.rect(0, A4[1] - 9.5 * cm, A4[0], 9.5 * cm, fill=1, stroke=0)
    c.setFillColor(TEAL); c.rect(0, A4[1] - 9.5 * cm, A4[0], 0.25 * cm, fill=1, stroke=0); c.restoreState()

doc = Doc("statistical_report.pdf", pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.1 * cm, bottomMargin=1.9 * cm,
          title="Statistical Business Analysis Report", author="Gautam Kurpatwar", subject="Hypothesis testing, correlation, confidence intervals and regression")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="cover", frames=[frame], onPage=on_cover), PageTemplate(id="body", frames=[frame], onPage=on_body)])

S = []   # story
# ================================================================== COVER
S += [Spacer(1, 2.2 * cm),
      Paragraph("STATISTICAL BUSINESS ANALYSIS", ParagraphStyle("t", fontName="DV-B", fontSize=27, leading=33, textColor=colors.white)),
      Spacer(1, 8),
      Paragraph("Hypothesis testing, correlation, confidence intervals and regression<br/>on sales and customer data",
                ParagraphStyle("st", fontName="DV", fontSize=12.5, leading=18, textColor=colors.HexColor("#D5E4F0"))),
      Spacer(1, 4.4 * cm),
      Paragraph("Internship Project Report", ParagraphStyle("a", fontName="DV-B", fontSize=14, textColor=NAVY, leading=18)),
      Spacer(1, 6),
      Paragraph("Prepared by: <b>Gautam Kurpatwar</b><br/>Date: December 2026", ParagraphStyle("b", parent=body, fontSize=10.5, leading=17, alignment=TA_LEFT)),
      Spacer(1, 1.1 * cm),
      table([["Item", "Detail"],
             ["Project", "Statistical Business Analysis (7-day guided project)"],
             ["Datasets", "business_data.csv - 100 sales orders (Jan-Apr 2024); customer_churn.csv - 500 customers"],
             ["Methods", "Descriptive statistics, distribution fitting, Pearson/Spearman correlation, t-tests, ANOVA, chi-square, confidence intervals, bootstrap, OLS regression"],
             ["Tools", "Python 3 - pandas, NumPy, SciPy, Matplotlib, Seaborn"],
             ["Companion files", "statistical_analysis.ipynb, hypothesis_tests_results.txt, requirements.txt"]],
            [3.2 * cm, W - 3.2 * cm], align_right_from=-1),
      Spacer(1, 0.8 * cm),
      P("<b>Data note:</b> the supplied sales file contains no marketing-spend column, so <i>Marketing_Spend</i> was simulated (fixed seed) to demonstrate the "
        "marketing-versus-revenue analysis. All findings that involve marketing spend are therefore illustrative; every other result uses the original data.", small),
      NextPageTemplate("body"), PageBreak()]

# ================================================================== TOC
S += [Paragraph("Contents", h1n)]
toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t1", fontName="DV-B", fontSize=9.5, leading=15, leftIndent=0, spaceBefore=3),
                                            ParagraphStyle("t2", fontName="DV", fontSize=8.2, leading=11, leftIndent=16, textColor=GREY)]
S += [toc, PageBreak()]

# ================================================================== 1 EXEC SUMMARY
hd, t = R["headline"], {x["id"]: x for x in R["tests"]}
rt = R["t6"]["rates"]; m1 = R["m1"]
S += [H1("1. Executive Summary"),
      P("This report presents a complete statistical analysis of a retail sales dataset (100 orders) and a customer churn dataset (500 customers). "
        "It follows the standard analytics workflow: describe the data, understand its distribution, measure relationships, test hypotheses, quantify uncertainty with "
        "confidence intervals, model sales with regression, and translate the results into business actions."),
      box("STATISTICAL ANALYSIS REPORT - headline results",
          f"Average Sales: <b>{n0(hd['mean'])} ± {n0(hd['moe'])}</b> (95% CI)<br/>"
          f"Correlation (Sales-Marketing): <b>{hd['r']:.2f}</b> ({R['corr_ms']['strength']})<br/>"
          f"Marketing affects sales: p {pf(hd['p'])} ✓ SIGNIFICANT (association; see limitations)<br/>"
          f"Regression: Sales = {n0(hd['intercept'])} + {hd['slope']:.2f} × Marketing_Spend (R² = {m1['r2']:.2f})", color=colors.HexColor("#E6F2F3")),
      H2n("Key findings"),
      bullets([
          f"<b>Typical order value:</b> the average order is {n0(hd['mean'])} (95% CI {n0(hd['ci'][0])} to {n0(hd['ci'][1])}). Sales are right-skewed "
          f"(median {n0(R['desc']['Total_Sales']['Median'])}, coefficient of variation {R['desc']['Total_Sales']['CV (%)']:.0f}%).",
          f"<b>Marketing and sales:</b> a strong, statistically significant positive correlation (r = {hd['r']:.2f}, 95% CI {R['corr_ms']['ci_lo']:.2f} to {R['corr_ms']['ci_hi']:.2f}). "
          f"Orders with above-median spend average {n0(R['t2_groups']['hi_mean'])} versus {n0(R['t2_groups']['lo_mean'])} (Welch t-test p {pf(t['T2']['p'])}, Cohen's d = {t['T2']['effect']:.2f}). "
          f"Each extra 1,000 of spend is associated with about {n0(hd['slope']*1000)} more sales (95% CI {n0(hd['slope_ci'][0]*1000)} to {n0(hd['slope_ci'][1]*1000)}).",
          f"<b>Products and regions:</b> Laptops generate the most revenue ({R['by_product'][0]['Revenue share %']:.1f}%) and the West region the least "
          f"({[r for r in R['by_region'] if r['Region']=='West'][0]['Revenue share %']:.1f}%), but differences in average order value are not statistically significant "
          f"(ANOVA p = {t['T4']['p']:.3f} for products, {t['T3']['p']:.3f} for regions); a rank-based test hints at a West shortfall (p = {R['anova_region']['kw_p']:.3f}).",
          f"<b>Customer churn:</b> month-to-month customers churn at {pct(rt['Month-to-month'])} versus {pct(rt['One year'])} (one-year) and {pct(rt['Two year'])} (two-year) contracts "
          f"(chi-square p {pf(t['T6']['p'])}, Cramér's V = {t['T6']['effect']:.2f}); monthly charges do not differ by contract (p = {t['T7']['p']:.2f}).",
          f"<b>Rigour:</b> eight hypothesis tests were run; after Holm correction for multiple testing, {sum(x['sig_holm'] for x in R['tests'])} remain significant "
          f"(T2, T6, T8). Two results that looked significant at the 5% level (T1 and T5) do not survive the correction."]),
      H2n("Recommendations in brief"),
      numbered(["Validate the marketing effect with a controlled experiment and real spend data before scaling the budget.",
                "Focus retention effort on month-to-month customers in their first year; offer incentives to move them to annual contracts.",
                "Prioritise Laptop and Phone campaigns and investigate the under-performing West region.",
                f"Collect more orders: about {R['n_needed']['10000']:,} are needed to estimate average order value within ±10,000."]),
      PageBreak()]

# ================================================================== 2 INTRO & DATA
S += [H1("2. Introduction, Data and Methodology"),
      H2("2.1 Objectives"),
      P("The project's goal is to turn raw business data into statistically defensible insight. Specifically, it (i) calculates descriptive statistics for the key business "
        "variables, (ii) analyses their distributions, (iii) measures correlations (in particular between marketing spend and revenue), (iv) performs at least three hypothesis "
        "tests - eight were carried out - (v) computes 95% confidence intervals and margins of error, (vi) fits linear regression models, and (vii) converts the findings "
        "into actionable recommendations."),
      H2("2.2 Datasets"),
      table([["File", "Rows", "Variables"],
             ["business_data.csv", "100", "Date, Product (5), Quantity, Price, Customer_ID, Region (4), Total_Sales, Marketing_Spend"],
             ["customer_churn.csv", "500", "CustomerID, Tenure, MonthlyCharges, TotalCharges, Contract (3), PaymentMethod (3), PaperlessBilling, SeniorCitizen, Churn (0/1)"]],
            [3.5 * cm, 1.4 * cm, W - 4.9 * cm], align_right_from=-1),
      Spacer(1, 6),
      P("The sales data cover 1 January to 9 April 2024, with one order per day. The churn file is used for the categorical and proportion-based tests (chi-square, ANOVA on "
        "charges, churn confidence intervals)."),
      H2("2.3 Data quality and an important disclosure"),
      bullets(["There are <b>no missing values and no duplicate rows</b> in either file.",
               "<b>Total_Sales = Quantity × Price</b> holds exactly for all 100 orders; Total_Sales is therefore derived, which matters when interpreting regression fit (Section 9).",
               "<b>Marketing_Spend is simulated.</b> The original sales file does not contain marketing data, so the column was generated as 5,000 + 0.06 × Total_Sales + random noise "
               "(standard deviation 6,000, seed 42; see prepare_data.py). Because it was built from sales, the relationship is partly built in. The methods are valid for real data, "
               "but the marketing conclusions here must not be treated as real-world evidence.",
               "In the churn file, every churned customer has a tenure of 11 months or less (mean exactly 6.0, n = 53), and TotalCharges is not consistent with Tenure × MonthlyCharges. "
               "These are unusual patterns that should be checked at the data source."]),
      H2("2.4 Workflow"),
      table([["Day", "Stage", "Main techniques", "Output"],
             ["1", "Descriptive statistics", "Mean, median, mode, SD, quartiles, skewness, kurtosis, CV", "Section 4"],
             ["2", "Distribution analysis", "Histograms, KDE, Q-Q plots, Shapiro-Wilk, distribution fitting, CLT", "Section 5"],
             ["3", "Correlation", "Pearson, Spearman, covariance, Fisher z interval, heatmap", "Section 6"],
             ["4", "Hypothesis testing", "t-tests, ANOVA, Tukey, chi-square, Mann-Whitney, Kruskal-Wallis, Holm", "Section 7"],
             ["5", "Confidence intervals", "t-interval, bootstrap, Wilson interval, margin of error", "Section 8"],
             ["6", "Regression", "Simple/multiple/log-log OLS, diagnostics, cross-validation", "Section 9"],
             ["7", "Business insights", "Segmentation, trend, recommendations", "Section 10"]],
            [1.0 * cm, 3.6 * cm, W - 6.9 * cm, 2.3 * cm], align_right_from=-1),
      Spacer(1, 4),
      P("All calculations use a 5% significance level (α = 0.05). Every figure and number in this report is produced by <i>statistical_analysis.ipynb</i> and can be reproduced by re-running it."),
      CondPageBreak(9 * cm)]

# ================================================================== 3 THEORY
S += [H1("3. Theoretical Background"),
      P("This section summarises the statistical concepts used in the analysis, with a business reading of each."),
      H2("3.1 Descriptive statistics"),
      P("<b>Measures of centre</b> summarise a typical value: the <i>mean</i> (arithmetic average, pulled by extreme values), the <i>median</i> (middle value, robust) and the "
        "<i>mode</i> (most frequent value, meaningful mainly for discrete data). <b>Measures of spread</b> describe variability: the <i>standard deviation</i> (typical distance from the mean), "
        "the <i>variance</i> (its square), the <i>interquartile range</i> (spread of the middle half) and the <i>coefficient of variation</i> (SD ÷ mean, allowing comparison across "
        "variables with different units). <b>Shape</b> is captured by <i>skewness</i> (asymmetry; positive means a long right tail) and <i>excess kurtosis</i> (tail weight relative to a normal curve). "
        "For revenue data the mean usually exceeds the median because a few large orders stretch the right tail."),
      H2("3.2 Probability distributions and their properties"),
      table([["Distribution", "Typical use", "Key properties"],
             ["Normal", "Measurement errors, averages", "Symmetric; mean = median = mode; 68-95-99.7% of values within 1-2-3 SD"],
             ["Log-normal / Gamma / Weibull", "Revenue, order values, waiting times", "Positive and right-skewed; flexible shapes"],
             ["Binomial(n, p)", "Number of successes (e.g. churners in n customers)", "E[X] = np, Var[X] = np(1−p)"],
             ["Discrete uniform", "Equally likely outcomes", "Every value has probability 1/k"]],
            [4.0 * cm, 5.0 * cm, W - 9.0 * cm], align_right_from=-1),
      Spacer(1, 4),
      P("The <b>Central Limit Theorem</b> states that the distribution of the sample mean approaches a normal distribution as the sample size grows, regardless of the population's shape, with "
        "standard error σ/√n. This is the reason t-tests and confidence intervals remain reasonable for moderately skewed data."),
      H2("3.3 Hypothesis testing, statistical significance and p-values"),
      P("A test begins with a <b>null hypothesis H0</b> (no effect, no difference) and an <b>alternative H1</b>. The <b>p-value</b> is the probability of obtaining a result at least as extreme as the one observed "
        "<i>if H0 were true</i>. If p &lt; α (here 0.05), H0 is rejected and the result is called <i>statistically significant</i>. Two errors are possible: a <b>Type I error</b> (rejecting a true H0; probability α) and "
        "a <b>Type II error</b> (missing a real effect; its complement is <i>power</i>)."),
      box("Common misreadings to avoid",
          "A p-value is <b>not</b> the probability that H0 is true, and it does not measure the size or importance of an effect. A non-significant result is not proof of "
          "'no difference' - it can simply reflect a small sample. When many tests are run, some will look significant by chance, so a multiple-testing correction (Holm) is applied here."),
      H2("3.4 Correlation and covariance"),
      P("<b>Covariance</b> measures whether two variables move together but depends on units. <b>Pearson's r</b> standardises it to the range −1 to +1 and measures <i>linear</i> association; "
        "<b>Spearman's ρ</b> applies the same idea to ranks and is robust to outliers and monotone non-linearity. As a guide, |r| &lt; 0.3 is weak, 0.3-0.7 moderate and &gt; 0.7 strong. "
        "The significance of r is tested with t = r√((n−2)/(1−r²)), and Fisher's z-transformation gives its confidence interval. Correlation does not establish causation."),
      H2("3.5 Confidence intervals and margin of error"),
      P("A 95% confidence interval is built by a procedure that captures the true parameter in 95% of repeated samples. For a mean with unknown σ it equals x̄ ± t × s/√n; the half-width is the "
        "<b>margin of error</b>. Intervals narrow as the sample grows (proportionally to 1/√n) and widen as the confidence level rises. For proportions the Wilson interval is preferred to the simple Wald interval, and "
        "the <b>bootstrap</b> (resampling the data with replacement) provides an assumption-light alternative."),
      H2("3.6 Regression analysis"),
      P("Simple linear regression models Sales = β0 + β1 × Marketing_Spend + ε by ordinary least squares. β1 is the expected change in sales per unit of spend; <b>R²</b> is the proportion of variance explained; "
        "the <b>F-test</b> and coefficient <b>t-tests</b> assess significance. Valid inference requires approximately linear relationships, independent errors (Durbin-Watson ≈ 2), constant variance "
        "(Breusch-Pagan), roughly normal residuals (Shapiro-Wilk) and no highly influential points (Cook's distance). In multiple regression, the variance inflation factor (VIF) checks multicollinearity."),
      CondPageBreak(9 * cm)]

# ================================================================== 4 DESCRIPTIVE
d = R["desc"]
def drow(label, key, f=n2): return [label] + [f(d[v][key]) for v in ["Quantity", "Price", "Total_Sales", "Marketing_Spend"]]
S += [H1("4. Descriptive Statistics (Day 1)"),
      P("Table 4.1 reports the full set of descriptive statistics for the four numeric sales variables."),
      table([["Statistic", "Quantity", "Price", "Total_Sales", "Marketing_Spend"],
             drow("Count", "Count", n0), drow("Mean", "Mean"), drow("Median", "Median"), drow("Mode*", "Mode"), drow("Std deviation", "Std Dev"),
             drow("Variance", "Variance", n2), drow("Minimum", "Min"), drow("Q1 (25%)", "Q1 (25%)"), drow("Q3 (75%)", "Q3 (75%)"), drow("Maximum", "Max"),
             drow("IQR", "IQR"), drow("Skewness", "Skewness"), drow("Excess kurtosis", "Kurtosis (excess)"), drow("CV (%)", "CV (%)", n1), drow("Std error of mean", "Std Error")],
            [3.6 * cm] + [(W - 3.6 * cm) / 4] * 4),
      P(f"<i>Table 4.1 - Descriptive statistics. *Mode is only meaningful for Quantity (value 4); for the continuous variables every value is unique, so the modal class of Total_Sales "
        f"({R['modal_class_total_sales']}) is a better summary. The Marketing_Spend mode of 1,500 is the floor applied when the data were simulated.</i>", small),
      H2("4.1 Reading the numbers"),
      bullets([f"<b>Total_Sales</b> has a mean of {n0(d['Total_Sales']['Mean'])} but a median of only {n0(d['Total_Sales']['Median'])}; with skewness {d['Total_Sales']['Skewness']:.2f} and a CV of "
               f"{d['Total_Sales']['CV (%)']:.0f}%, order values are right-skewed and very variable. The median is the better description of a 'typical' order, the mean of total revenue per order.",
               f"<b>Quantity</b> (1 to 9, mean {d['Quantity']['Mean']:.2f}) and <b>Price</b> (1,308 to 49,930) are close to symmetric but flat: their excess kurtosis (about −1.2) is typical of a uniform distribution.",
               f"<b>Marketing_Spend</b> averages {n0(d['Marketing_Spend']['Mean'])} (SD {n0(d['Marketing_Spend']['Std Dev'])}) with mild right skew ({d['Marketing_Spend']['Skewness']:.2f}); one value exceeds the 1.5 × IQR fence.",
               "By the 1.5 × IQR rule, Quantity, Price and Total_Sales have no outliers - the large orders are part of the natural right tail, not data errors."]),
      H2("4.2 Sales by product and region")]
bp, br = R["by_product"], R["by_region"]
def grow(r, key): return [r[key], n0(r["Orders"]), n0(r["Mean"]), n0(r["Median"]), n0(r["Std"]), n0(r["Revenue"]), f"{r['Revenue share %']:.1f}%"]
hdr = ["{}", "Orders", "Mean", "Median", "Std dev", "Revenue", "Share"]
S += [table([[h.format("Product") if h == "{}" else h for h in hdr]] + [grow(r, "Product") for r in bp], [2.8 * cm] + [(W - 2.8 * cm) / 6] * 6),
      P("<i>Table 4.2 - Order value by product (sorted by revenue).</i>", small),
      table([[h.format("Region") if h == "{}" else h for h in hdr]] + [grow(r, "Region") for r in br], [2.8 * cm] + [(W - 2.8 * cm) / 6] * 6),
      P("<i>Table 4.3 - Order value by region (sorted by revenue).</i>", small),
      fig("01_revenue_by_product_region", "Figure 4.1 - Revenue by product and region (labels show share of total revenue)."),
      P(f"Laptops combine the highest average order ({n0(bp[0]['Mean'])}) with the largest revenue share ({bp[0]['Revenue share %']:.1f}%), followed by Tablets and Phones. Headphones and Monitors together contribute only about "
        f"{bp[3]['Revenue share %'] + bp[4]['Revenue share %']:.0f}% of revenue. North and South produce over 60% of revenue; the West region is the weakest, with a mean order of "
        f"{n0([r for r in br if r['Region']=='West'][0]['Mean'])} and a median of {n0([r for r in br if r['Region']=='West'][0]['Median'])}. The standard deviations are large relative to the means in every group, "
        "which is why formal tests (Section 7) are needed before concluding that any difference is real."),
      H2("4.3 Churn dataset")]
cd = {r["index"]: r for r in R["churn_desc"]}
bc = R["by_contract"]
S += [table([["Variable", "Mean", "Median", "Std dev", "Min", "Max"]] +
            [[v, n1(cd[v]["mean"]), n1(cd[v]["median"]), n1(cd[v]["std"]), n0(cd[v]["min"]), n0(cd[v]["max"])] for v in ["Tenure", "MonthlyCharges", "TotalCharges"]],
            [3.6 * cm] + [(W - 3.6 * cm) / 5] * 5),
      P("<i>Table 4.4 - Numeric variables in the churn dataset (n = 500).</i>", small),
      P(f"The overall churn rate is <b>{pct(R['churn_rate'])}</b> (53 of 500 customers). By contract: month-to-month {pct(bc[0]['Churn_rate'])} ({int(bc[0]['Churned'])} of {int(bc[0]['Customers'])}), "
        f"one-year {pct(bc[1]['Churn_rate'])} ({int(bc[1]['Churned'])} of {int(bc[1]['Customers'])}) and two-year {pct(bc[2]['Churn_rate'])} ({int(bc[2]['Churned'])} of {int(bc[2]['Customers'])})."),
      CondPageBreak(9 * cm)]

# ================================================================== 5 DISTRIBUTIONS
nm = {r["Variable"]: r for r in R["normality"]}
S += [H1("5. Data Distribution Analysis (Day 2)"),
      P("Histograms with kernel density curves show the shape of each variable; red dashed and black dash-dot lines mark the mean and median."),
      fig("02_histograms_density", "Figure 5.1 - Histograms with density estimates for the four numeric variables."),
      P(f"Total_Sales has a clear right tail, with the mean to the right of the median. Quantity and Price are flat across their ranges rather than bell-shaped. Marketing_Spend is moderately right-skewed."),
      H2("5.1 Testing for normality"),
      table([["Variable", "Shapiro W", "Shapiro p", "D'Agostino K²", "D'Agostino p", "Skewness", "Normal?"]] +
            [[v, n3(nm[v]["Shapiro W"]), pf(nm[v]["Shapiro p"]), n2(nm[v]["D'Agostino K2"]), pf(nm[v]["D'Agostino p"]), n2(nm[v]["Skew"]), nm[v]["Normal at 5%?"]] for v in nm],
            [3.4 * cm] + [(W - 3.4 * cm) / 6] * 6),
      P("<i>Table 5.1 - Normality tests (H0: the data are normally distributed). All variables reject normality at the 5% level.</i>", small),
      fig("03_qq_plots", "Figure 5.2 - Normal Q-Q plots; points that follow the red line indicate normality."),
      P("The Q-Q plots show the Total_Sales points curving above the line in the upper tail (right skew) and the flat variables (Quantity, Price) forming an S-shape. "
        f"Taking logarithms of Total_Sales is a common remedy, but here it <b>over-corrects</b>: skewness moves from {nm['Total_Sales']['Skew']:+.2f} to {nm['Log_Total_Sales']['Skew']:+.2f} and normality is still rejected "
        f"(Shapiro p = {nm['Log_Total_Sales']['Shapiro p']:.4f}). A log transform therefore does not fully rescue the normal assumption for this variable."),
      H2("5.2 Which distribution describes order values?")]
fits = R["dist_fits"]
S += [table([["Distribution", "Log-likelihood", "AIC", "KS statistic", "KS p-value"]] + [[f["Distribution"], n1(f["Log-likelihood"]), n1(f["AIC"]), n3(f["KS statistic"]), n3(f["KS p-value"])] for f in fits],
            [4 * cm] + [(W - 4 * cm) / 4] * 4),
      P(f"<i>Table 5.2 - Candidate distributions for Total_Sales, ranked by AIC (lower is better).</i>", small),
      P(f"By AIC the <b>{fits[0]['Distribution']}</b> ({n1(fits[0]['AIC'])}) and <b>{fits[1]['Distribution']}</b> ({n1(fits[1]['AIC'])}) distributions fit best, with the "
        f"{fits[2]['Distribution']} and {fits[3]['Distribution']} close behind and the {fits[4]['Distribution']} clearly worst ({n1(fits[4]['AIC'])}). The Kolmogorov-Smirnov p-values are all above 0.10; because n = 100 gives that test "
        "little power (and it is conservative when parameters are estimated from the same data), AIC and the Shapiro-Wilk result are more informative here.")]
pr = R["prob"]
S += [H2("5.3 Probability calculations and the Central Limit Theorem"),
      table([["Question", "Answer"],
             [f"P(order value &gt; {pr['threshold']:,}) - observed in data", pct(pr["empirical"])],
             ["Same probability under the fitted normal model", pct(pr["normal"])],
             ["Same probability under the fitted log-normal model", pct(pr["lognormal"])],
             [f"Quantity vs discrete uniform (chi-square goodness of fit)", f"χ² = {pr['quantity_chi2']:.2f}, p = {pr['quantity_p']:.3f} (consistent with uniform)"],
             ["Binomial(n = 50, p = 0.106): expected churners and SD", f"{pr['binom_mean']:.2f} and {pr['binom_sd']:.2f}"],
             ["P(8 or more churners among 50 customers)", pct(pr["binom_ge8"])],
             ["P(2 or fewer churners among 50 customers)", pct(pr["binom_le2"])],
             ["CLT: skewness of single orders → means of 30 orders", f"{pr['clt_pop_skew']:.2f} → {pr['clt_means_skew']:.2f}"],
             ["CLT: SD of simulated sample means vs σ/√n", f"{n0(pr['clt_sd_of_means'])} vs {n0(pr['clt_theory_se'])}"]],
            [W * 0.62, W * 0.38], align_right_from=1),
      P("<i>Table 5.3 - Probability properties illustrated with the data.</i>", small),
      fig("04_distribution_fits_clt", "Figure 5.3 - Fitted densities for Total_Sales (top left), binomial churn distribution (top right), Central Limit Theorem in action (bottom left) and empirical versus fitted CDFs (bottom right)."),
      P("The Central Limit Theorem demonstration is the key practical result: although individual orders are skewed, the averages of repeated samples of 30 orders are almost symmetric and their spread "
        "matches the theoretical standard error. This supports using t-based tests and intervals for means on this dataset, particularly for the larger groups, while the non-parametric "
        "tests in Section 7 provide a check for the smaller ones."),
      CondPageBreak(9 * cm)]

# ================================================================== 6 CORRELATION
pe, sp = R["pearson"], R["spearman"]; cm_ = R["corr_ms"]
cols = ["Quantity", "Price", "Marketing_Spend", "Total_Sales"]
S += [H1("6. Correlation Analysis (Day 3)"),
      table([["Pearson r"] + cols] + [[a] + [n3(pe[b][a]) for b in cols] for a in cols], [3.4 * cm] + [(W - 3.4 * cm) / 4] * 4),
      P("<i>Table 6.1 - Pearson correlation matrix.</i>", small),
      table([["Spearman ρ"] + cols] + [[a] + [n3(sp[b][a]) for b in cols] for a in cols], [3.4 * cm] + [(W - 3.4 * cm) / 4] * 4),
      P("<i>Table 6.2 - Spearman rank correlation matrix.</i>", small),
      fig("05_correlation_heatmaps", "Figure 6.1 - Correlation heatmaps (Pearson left, Spearman right)."),
      H2("6.1 Marketing spend and sales"),
      table([["Measure", "Value"],
             ["Pearson r", f"{cm_['r']:.3f} ({cm_['strength']})"],
             ["p-value (H0: ρ = 0)", pf(cm_["p"])],
             ["95% confidence interval for r (Fisher z)", f"[{cm_['ci_lo']:.3f}, {cm_['ci_hi']:.3f}]"],
             ["Spearman ρ", f"{cm_['rho']:.3f} (p {pf(cm_['p_rho'])})"],
             ["Coefficient of determination r²", pct(cm_["r2"])],
             ["Covariance (Marketing_Spend, Total_Sales)", n0(R["cov"]["Total_Sales"]["Marketing_Spend"])]],
            [W * 0.6, W * 0.4]),
      P("<i>Table 6.3 - Correlation between marketing spend and sales.</i>", small),
      P(f"Marketing spend and sales are <b>strongly and significantly correlated</b> (r = {cm_['r']:.2f}); spend is linearly associated with {pct(cm_['r2'],0)} of the variation in order value. The positive covariance "
        f"({n0(R['cov']['Total_Sales']['Marketing_Spend'])}) shows the variables move in the same direction, but only the standardised correlation allows a judgement of strength. Spearman's ρ ({cm_['rho']:.2f}) is lower than Pearson's r, "
        "suggesting that a handful of very large orders (with high spend) pull the linear coefficient up; the relationship is still clearly positive when only ranks are used."),
      fig("06_scatter_relationships", "Figure 6.2 - Total_Sales against marketing spend, price and quantity, with fitted lines."),
      box("Interpretation caution",
          "Quantity, Price and Total_Sales are correlated partly because Total_Sales = Quantity × Price. Marketing_Spend also correlates with Quantity and Price (about 0.5 each) only because the simulated "
          "spend was built from Total_Sales, whereas Quantity and Price themselves are uncorrelated (r = 0.01). With real data, a correlation like this would not show whether spend <i>causes</i> sales or "
          "whether bigger orders attract bigger budgets."),
      H2("6.2 Correlations in the churn data")]
cc = R["churn_corr"]; ccols = ["Tenure", "MonthlyCharges", "TotalCharges", "Churn"]
S += [table([["Pearson r"] + ccols] + [[a] + [n3(cc[b][a]) for b in ccols] for a in ccols], [3.4 * cm] + [(W - 3.4 * cm) / 4] * 4),
      P("<i>Table 6.4 - Correlation matrix for the churn dataset.</i>", small),
      P(f"Tenure is the only variable noticeably related to churn (r = {cc['Churn']['Tenure']:.2f}): customers who leave have short tenures. Monthly charges show only a weak positive link with churn (r = {cc['Churn']['MonthlyCharges']:.2f}), and "
        "TotalCharges is essentially uncorrelated with every other variable (|r| &lt; 0.05), which again suggests it was not computed as Tenure × MonthlyCharges."),
      CondPageBreak(9 * cm)]

# ================================================================== 7 HYPOTHESIS TESTS
S += [H1("7. Hypothesis Testing (Day 4)"),
      P("Eight tests were carried out at α = 0.05. Where assumptions are in doubt (skewed data, unequal variances) Welch's t-test is used instead of the pooled t-test and a non-parametric test is reported alongside. "
        "Effect sizes accompany every p-value, and Holm-adjusted p-values control the family-wise error rate across the eight tests."),
      table([["ID", "Test", "Statistic", "p-value", "Effect size", "Holm p", "Result"]] +
            [[x["id"], x["title"], f"{x['stat_label']} = {x['stat']:.2f}", pf(x["p"]), f"{x['effect_label']} = {x['effect']:.2f}" if x["effect_label"] != "eta-squared" else f"η² = {x['effect']:.3f}",
              pf(x["p_holm"]), "<b>Significant</b>" if x["sig_holm"] else "Not significant"] for x in R["tests"]],
            [0.9 * cm, 4.8 * cm, 2.0 * cm, 1.8 * cm, 2.8 * cm, 1.7 * cm, W - 14.0 * cm], align_right_from=2),
      P("<i>Table 7.1 - Summary of the eight hypothesis tests. 'Result' is judged on the Holm-adjusted p-value at 5%.</i>", small)]
T = t
def test_block(x, extra_note=""):
    ex = "; ".join(f"{k}: {v}" for k, v in x["extra"].items())
    return [H3(f"{x['id']} - {x['title']}"),
            P(f"<b>H0:</b> {x['h0']}. <b>H1:</b> {x['h1']}.<br/><b>Test:</b> {x['test']}; {x['stat_label']} = {x['stat']:.3f} (df {x['dof']}), p {pf(x['p'])} "
              f"(Holm-adjusted {pf(x['p_holm'])}).<br/><b>Details:</b> {ex}.<br/><b>Interpretation:</b> {x['interpretation']} {extra_note}")]
S += [H2("7.1 Tests on sales data"),
      *test_block(T["T1"], "After multiple-testing correction this result is no longer significant, so it should be regarded as weak evidence that average orders exceed the target."),
      *test_block(T["T2"], f"The groups also have very different variances (Levene p &lt; 0.0001), which is why Welch's version was used. The study had power of {R['t2_groups']['power']:.2f} to detect an effect this large."),
      *test_block(T["T3"]), *test_block(T["T4"]),
      fig("07_hypothesis_test_visuals", "Figure 7.1 - Distribution of sales by region and product, churn rate by contract, and sales for high versus low marketing spend.")]
S += [H2("7.2 Tests on customer data"),
      *test_block(T["T5"], "The raw p-value is just below 0.05 but the Holm-adjusted value is just above it, so this is borderline evidence. Note also that all churned customers have a tenure of at most 11 months, so higher charges may simply be a feature of newer customers."),
      *test_block(T["T6"]), *test_block(T["T7"]), H2("7.3 Correlation test"), *test_block(T["T8"]),
      H2("7.4 Multiple testing and what survives"),
      P(f"Five of the eight tests are significant on raw p-values, but only <b>{sum(x['sig_holm'] for x in R['tests'])}</b> remain significant after Holm's correction: the marketing-spend comparison (T2), "
        "the contract-versus-churn association (T6) and the marketing-sales correlation (T8). The one-sample test against the 100,000 target (T1) and the monthly-charges comparison (T5) lose significance. "
        "The regional and product ANOVAs are not significant under either criterion; for regions, however, the Kruskal-Wallis test (p = 0.030) and the visibly lower West median suggest a possible shortfall that a larger sample could confirm. "
        "Tukey's post-hoc comparisons found no individual pair of regions or products to be significantly different."),
      box("Statistical versus practical significance",
          "T1 is significant before correction but its effect size is small (d = 0.24), while T2 is both significant and large (d = 1.33). Always read the effect size with the p-value: "
          "with enough data even trivial differences become 'significant', and with few data large differences can fail to reach significance."),
      CondPageBreak(9 * cm)]

# ================================================================== 8 CONFIDENCE INTERVALS
ci = {r["Metric"]: r for r in R["ci_table"]}
S += [H1("8. Confidence Intervals and Margin of Error (Day 5)"),
      table([["Metric", "Mean", "95% CI lower", "95% CI upper", "Margin of error", "MOE % of mean"]] +
            [[k, n1(v["Mean"]), n1(v["95% CI lower"]), n1(v["95% CI upper"]), n1(v["Margin of error"]), f"{v['MOE as % of mean']:.1f}%"] for k, v in ci.items()],
            [3.4 * cm] + [(W - 3.4 * cm) / 5] * 5),
      P("<i>Table 8.1 - 95% confidence intervals for the means of the key sales metrics.</i>", small),
      P(f"<b>Average Sales: {n0(hd['mean'])} ± {n0(hd['moe'])} (95% CI)</b>. We are 95% confident, in the repeated-sampling sense, that the long-run mean order value lies between {n0(hd['ci'][0])} and {n0(hd['ci'][1])}. "
        f"The margin of error is {ci['Total_Sales']['MOE as % of mean']:.0f}% of the mean - wide because order values vary so much (CV = 81%)."),
      H2("8.1 Effect of confidence level and the bootstrap")]
lv = R["ci_levels"]; bt = R["boot"]
S += [table([["Confidence level", "Lower", "Upper", "Margin of error"]] + [[l["Confidence"], n0(l["Lower"]), n0(l["Upper"]), n0(l["MOE"])] for l in lv], [4 * cm] + [(W - 4 * cm) / 3] * 3),
      P("<i>Table 8.2 - Total_Sales mean at 90%, 95% and 99% confidence: higher confidence demands a wider interval.</i>", small),
      P(f"The bootstrap (10,000 resamples) gives a 95% interval for the mean of {n0(bt['mean_ci'][0])} to {n0(bt['mean_ci'][1])}, almost identical to the t-interval - evidence that the t-interval is trustworthy despite the skew. "
        f"For the <b>median</b> (sample value {n0(bt['median'])}), the bootstrap interval is {n0(bt['median_ci'][0])} to {n0(bt['median_ci'][1])}; the median is lower and its interval is a less outlier-sensitive guide to a typical order."),
      H2("8.2 Intervals by product and region")]
cp, cr = R["ci_product"], R["ci_region"]
S += [table([["Product", "n", "Mean", "Lower", "Upper", "MOE"]] + [[r["Product"], n0(r["n"]), n0(r["Mean"]), n0(r["Lower"]), n0(r["Upper"]), n0(r["MOE"])] for r in cp], [3.4 * cm] + [(W - 3.4 * cm) / 5] * 5),
      P("<i>Table 8.3 - 95% confidence intervals for mean order value by product.</i>", small),
      table([["Region", "n", "Mean", "Lower", "Upper", "MOE"]] + [[r["Region"], n0(r["n"]), n0(r["Mean"]), n0(r["Lower"]), n0(r["Upper"]), n0(r["MOE"])] for r in cr], [3.4 * cm] + [(W - 3.4 * cm) / 5] * 5),
      P("<i>Table 8.4 - 95% confidence intervals for mean order value by region.</i>", small),
      P("With only 15-28 orders per group, margins of error are 33,000-53,000. The intervals overlap heavily, which is the same message as the non-significant ANOVAs: the data cannot yet distinguish products or regions with confidence. "
        "(Overlapping intervals do not by themselves prove equality, but they warn against over-reading the group means.)"),
      H2("8.3 Churn proportion")]
ch, cc2 = R["churn_ci"], R["churn_ci_contract"]
S += [P(f"The overall churn rate is <b>{pct(ch['rate'],2)}</b> (53 of 500) with a Wilson 95% interval of {pct(ch['lo'],1)} to {pct(ch['hi'],1)} (the simple Wald margin of error would be ±{pct(ch['wald_moe'],1)}). By contract:"),
      table([["Contract", "n", "Churn rate", "Wilson 95% lower", "Wilson 95% upper"]] + [[r["Contract"], n0(r["n"]), pct(r["Churn rate"]), pct(r["Wilson lower"]), pct(r["Wilson upper"])] for r in cc2],
            [4 * cm] + [(W - 4 * cm) / 4] * 4),
      P("<i>Table 8.5 - Churn rate by contract with Wilson confidence intervals. The month-to-month interval does not overlap those of the longer contracts, in line with the chi-square result.</i>", small),
      H2("8.4 How much data is enough?"),
      P(f"The sample size needed for a margin of error E at 95% confidence is n = (1.96 σ / E)². Using the observed standard deviation: ±20,000 needs about {R['n_needed']['20000']} orders, ±10,000 needs about "
        f"{R['n_needed']['10000']:,}, and ±5,000 needs about {R['n_needed']['5000']:,}. Halving the margin of error requires four times the data."),
      fig("08_confidence_intervals", "Figure 8.1 - 95% confidence intervals for mean sales by product (top left) and region (top right), margin of error versus sample size (bottom left) and churn rate by contract (bottom right)."),
      CondPageBreak(9 * cm)]

# ================================================================== 9 REGRESSION
cf = {r["index"]: r for r in m1["coef"]}; dg = R["diag1"]; m2 = R["m2"]; m3 = R["m3"]; vd = R["validation"]
def coef_table(model):
    return table([["Term", "Coefficient", "Std error", "t", "p-value", "95% CI lower", "95% CI upper"]] +
                 [[r["index"], n2(r["Coef"]), n2(r["Std Err"]), n2(r["t"]), pf(r["p-value"]), n2(r["CI lower"]), n2(r["CI upper"])] for r in model["coef"]],
                 [3.7 * cm] + [(W - 3.7 * cm) / 6] * 6)
S += [H1("9. Regression Analysis (Day 6)"),
      H2("9.1 Simple linear regression: Total_Sales on Marketing_Spend"),
      coef_table(m1),
      P("<i>Table 9.1 - OLS estimates for the simple model.</i>", small),
      table([["Model statistic", "Value"],
             ["R² / adjusted R²", f"{m1['r2']:.4f} / {m1['adj_r2']:.4f}"],
             ["F-test", f"F({m1['dfm']}, {m1['dfr']}) = {m1['F']:.2f}, p {pf(m1['pF'])}"],
             ["Residual standard error (RMSE) / MAE", f"{n0(m1['rmse'])} / {n0(m1['mae'])}"]],
            [W * 0.55, W * 0.45]),
      P("<i>Table 9.2 - Goodness of fit.</i>", small),
      P(f"The fitted equation is <b>Total_Sales = {n0(hd['intercept'])} + {hd['slope']:.2f} × Marketing_Spend</b>. The slope is highly significant: each additional unit of spend is associated with {hd['slope']:.2f} more units of sales "
        f"(95% CI {hd['slope_ci'][0]:.2f} to {hd['slope_ci'][1]:.2f}), or about {n0(hd['slope']*1000)} per 1,000 spent. R² = {m1['r2']:.2f}: marketing spend accounts for {pct(m1['r2'],0)} of the variation in order value, and the remaining "
        f"{pct(1-m1['r2'],0)} is due to other factors (product, quantity, region, customer). The negative intercept's interval includes zero and has no business meaning at zero spend; predictions should stay within the observed range of roughly 1,500 to 30,000."),
      H2("9.2 Checking the assumptions"),
      table([["Check", "Result", "Verdict"],
             ["Normality of residuals (Shapiro-Wilk)", f"W = {dg['shapiro_W']:.3f}, p = {dg['shapiro_p']:.3f}", "Satisfied"],
             ["Constant variance (Breusch-Pagan)", f"LM = {dg['bp_lm']:.2f}, p = {dg['bp_p']:.3f}", "Not rejected"],
             ["Independence (Durbin-Watson)", f"{dg['dw']:.2f} (ideal ≈ 2)", "Satisfied"],
             ["Influence (Cook's distance)", f"max = {dg['max_cook']:.2f}; {dg['n_influential']} points above 4/n", "No concerning points (all &lt; 0.5)"]],
            [5.5 * cm, 6.0 * cm, W - 11.5 * cm], align_right_from=-1),
      P("<i>Table 9.3 - Regression diagnostics.</i>", small),
      fig("09_regression_analysis", "Figure 9.1 - Regression line with confidence/prediction bands (top left), residuals versus fitted values (top right), residual Q-Q plot (bottom left) and multiple-model fit (bottom right)."),
      P("The formal tests do not flag any violation, but the residual plot shows some structure: residuals are mostly negative for mid-range fitted values and positive at both ends, hinting at mild curvature "
        "(sales rising faster than linearly at high spend). The quartile analysis in Section 10 shows the same pattern. With only 100 points the formal tests have limited power to detect this."),
      H2("9.3 Predictions")]
pd_ = R["pred"]
S += [table([["Marketing spend", "Predicted sales", "95% CI for mean", "95% PI for a single order"]] +
            [[n0(r["Marketing spend"]), n0(r["Predicted sales"]), f"{n0(r['95% CI (mean) low'])} - {n0(r['95% CI (mean) high'])}",
              f"{n0(r['95% PI (single order) low'])} - {n0(r['95% PI (single order) high'])}"] for r in pd_],
            [3.4 * cm, 3.4 * cm, (W - 6.8 * cm) / 2, (W - 6.8 * cm) / 2]),
      P("<i>Table 9.4 - Predicted sales for selected spend levels. The confidence interval describes the average order at that spend; the much wider prediction interval describes an individual order (negative lower bounds simply reflect that a linear model does not know sales cannot fall below zero).</i>", small),
      H2("9.4 Multiple regression and log-log model"),
      coef_table(m2),
      P("<i>Table 9.5 - Multiple regression: Total_Sales on Marketing_Spend, Quantity and Price.</i>", small),
      P(f"Adding Quantity and Price raises R² to <b>{m2['r2']:.2f}</b> (adjusted {m2['adj_r2']:.2f}; F-test p {pf(m2['pF'])}). This improvement is largely <i>arithmetic</i>, since Total_Sales is exactly Quantity × Price (a linear model can only approximate a product), and should not be read as a discovery. "
        f"Marketing's coefficient falls to {n2(m2['coef'][1]['Coef'])} per unit (standardised beta {m2['std_beta'][0]:.2f}, versus {m2['std_beta'][1]:.2f} for Quantity and {m2['std_beta'][2]:.2f} for Price) because spend is partly correlated with the other two variables. "
        f"All VIFs are below 2 ({', '.join(f'{v:.2f}' for v in m2['vif'])}), so multicollinearity is not a concern."),
      coef_table(m3),
      P("<i>Table 9.6 - Log-log model: ln(Total_Sales) on ln(Marketing_Spend).</i>", small),
      P(f"The log-log model estimates an <b>elasticity of {m3['elasticity']:.2f}</b>: a 1% increase in spend is associated with a {m3['elasticity']:.2f}% increase in sales - roughly proportional. Its R² ({m3['r2']:.2f}) is on the log scale and cannot be compared directly with the linear models."),
      H2("9.5 Out-of-sample validation"),
      P(f"On an 80/20 hold-out split (train {vd['n_train']}, test {vd['n_test']}) the simple model achieves test R² = {vd['holdout_r2']:.2f} (RMSE {n0(vd['holdout_rmse'])}). Five-fold cross-validation gives a more stable estimate: "
        f"R² = {vd['cv1_mean']:.2f} ± {vd['cv1_sd']:.2f} for the simple model and {vd['cv2_mean']:.2f} ± {vd['cv2_sd']:.2f} for the multiple model. The gap between the hold-out value and the cross-validated average shows how much a single small test set can mislead; "
        "the honest expectation for predicting new orders from marketing spend alone is therefore moderate accuracy, with wide prediction intervals."),
      CondPageBreak(9 * cm)]

# ================================================================== 10 INSIGHTS
sq = R["spend_quartiles"]; mo = R["monthly"]
S += [H1("10. Insights and Recommendations (Day 7)"),
      H2("10.1 What the data say"),
      table([["#", "Insight", "Evidence"],
             ["1", f"Average order value is {n0(hd['mean'])} ± {n0(hd['moe'])}; the distribution is right-skewed, so the median ({n0(d['Total_Sales']['Median'])}) is a better 'typical order'.", "Sections 4, 8"],
             ["2", f"Marketing spend and sales move together strongly (r = {hd['r']:.2f}); high-spend orders are worth {R['t2_groups']['hi_mean']/R['t2_groups']['lo_mean']:.1f}× low-spend orders.", "T2, T8, Section 9"],
             ["3", f"Each extra 1,000 of spend is associated with ≈ {n0(hd['slope']*1000)} extra sales (95% CI {n0(hd['slope_ci'][0]*1000)}-{n0(hd['slope_ci'][1]*1000)}).", "Section 9"],
             ["4", "Laptops lead revenue and average order value; Headphones and Monitors lag - but product differences are not statistically significant.", "Table 4.2, T4"],
             ["5", "West is the weakest region (median order less than half of North's); evidence is suggestive, not conclusive.", "Table 4.3, T3"],
             ["6", f"Month-to-month customers churn at {pct(rt['Month-to-month'])}, about 3-5× the rate of contract customers; this is not explained by price.", "T6, T7"],
             ["7", "All observed churn occurs in the first 11 months of tenure.", "Section 2.3"],
             ["8", "Only 3 of 8 tests survive multiple-testing correction; effect sizes should be reported with p-values.", "Table 7.1"]],
            [0.8 * cm, W - 3.8 * cm, 3.0 * cm], align_right_from=-1),
      Spacer(1, 6),
      H2("10.2 Marketing quartiles and monthly trend"),
      table([["Spend quartile", "Orders", "Avg spend", "Avg sales", "Sales per unit of spend"]] +
            [[r["Spend_Quartile"], n0(r["Orders"]), n0(r["Avg_Spend"]), n0(r["Avg_Sales"]), n1(r["Sales per unit of spend"])] for r in sq],
            [3.6 * cm] + [(W - 3.6 * cm) / 4] * 4),
      P("<i>Table 10.1 - Average order value by marketing-spend quartile.</i>", small),
      P(f"Average order value rises from {n0(sq[0]['Avg_Sales'])} in the lowest spend quartile to {n0(sq[3]['Avg_Sales'])} in the highest, and the increase is steepest at the top (more than doubling from Q3 to Q4), consistent with the mild curvature seen in the residuals. "
        f"Monthly averages fluctuate (order value {n0(mo[1]['Avg_Order_Value'])} in February versus {n0(mo[2]['Avg_Order_Value'])} in March) alongside average spend, but April holds only 9 days of data and no trend is claimed."),
      fig("10_business_insights", "Figure 10.1 - Average order value by marketing-spend quartile and monthly averages."),
      H2("10.3 Recommendations"),
      numbered([
          "<b>Test marketing causally before scaling.</b> The strong association is promising, but observational data cannot show that spend drives sales. Run an A/B or region-split experiment and record actual spend per order or campaign; "
          "then re-run the notebook on the real data.",
          "<b>Prioritise Laptops and Phones</b> in campaigns, where average order values are highest, and treat Headphones and Monitors as volume or accessory lines.",
          "<b>Investigate the West region.</b> Its median order is about 44,000 versus about 113,000 in North; review pricing, product mix and sales coverage there, and collect more orders to confirm the gap.",
          "<b>Reduce churn by converting month-to-month customers to annual plans</b> through incentives, and concentrate retention programmes on the first year of the customer relationship, when all observed churn occurred.",
          "<b>Do not rely on discounts as the retention lever.</b> Charges are the same across contract types, and the link between higher charges and churn is modest and does not survive multiple-testing correction.",
          f"<b>Collect more data.</b> About {R['n_needed']['10000']:,} orders are needed for ±10,000 precision on average order value; group-level conclusions need larger samples still.",
          "<b>Report effect sizes, intervals and adjusted p-values</b> to stakeholders, not just 'significant / not significant'."]),
      CondPageBreak(9 * cm)]

# ================================================================== 11 LIMITATIONS & CONCLUSION
S += [H1("11. Limitations and Future Work"),
      bullets(["<b>Simulated marketing data.</b> Marketing_Spend was generated from sales with a fixed seed, so the strength of the marketing-sales relationship (including r, the slope and R²) reflects the simulation, not real marketing performance. This is the most important limitation.",
               "<b>Small, short sample.</b> 100 orders over about 14 weeks (April is partial) limit power for group comparisons and leave wide intervals.",
               "<b>Derived target variable.</b> Total_Sales equals Quantity × Price, which inflates the fit of the multiple regression.",
               "<b>Churn data irregularities.</b> The tenure pattern among churned customers and the inconsistency of TotalCharges should be verified at source.",
               "<b>Observational design.</b> Associations cannot establish causation; confounders (seasonality, product mix, customer type) are not controlled.",
               "<b>Multiple testing.</b> Eight tests were run; the Holm correction was applied, but exploratory subgroup results should still be confirmed on new data."]),
      H2n("Future work"),
      bullets(["Replace the simulated spend with real campaign data and re-run the notebook end to end.",
               "Add a time-series view (weekly sales, lagged marketing effect) and region/product fixed effects.",
               "Model churn directly with logistic regression using tenure, contract, charges and demographics.",
               "Power-plan the next data collection using the sample-size results in Section 8.4."]),
      H1("12. Conclusion"),
      P(f"The analysis shows that average order value is about {n0(hd['mean'])} with a 95% margin of error of ±{n0(hd['moe'])}; that order values are right-skewed and highly variable; and that - in the data as supplied - marketing spend is strongly "
        f"associated with sales (r = {hd['r']:.2f}, p {pf(hd['p'])}; slope ≈ {hd['slope']:.1f} sales per unit of spend, R² = {m1['r2']:.2f}). "
        f"Differences between products and regions are not statistically significant on this sample, although the West region merits attention. In the customer data, contract type is the clearest driver of churn: "
        f"month-to-month customers churn at {pct(rt['Month-to-month'])}, several times the rate of customers on longer contracts, independent of price. After correcting for multiple testing, three of eight hypothesis tests remain significant."),
      P("The project demonstrates the full statistical workflow - describing, visualising, testing, estimating and modelling - and, equally important, how to report uncertainty honestly: with confidence intervals, effect sizes, adjusted p-values and explicit "
        "limitations. Because the marketing variable is simulated, the most valuable next step is to repeat the analysis with real marketing data."),
      CondPageBreak(9 * cm)]

# ================================================================== APPENDIX
S += [H1("Appendix A. Glossary"),
      table([["Term", "Meaning"],
             ["p-value", "Probability of a result at least as extreme as observed if the null hypothesis were true."],
             ["Significance level (α)", "Threshold for rejecting H0; 0.05 here (5% Type I error rate)."],
             ["Effect size", "Magnitude of a difference or association (Cohen's d, η², Cramér's V, r)."],
             ["Cohen's d", "Difference of two means in pooled-SD units; 0.2 small, 0.5 medium, 0.8 large."],
             ["η² (eta-squared)", "Share of total variance explained by group membership in ANOVA."],
             ["Cramér's V", "Strength of association between two categorical variables (0 to 1)."],
             ["Confidence interval", "Range produced by a method that covers the true value in 95% of repeated samples."],
             ["Margin of error", "Half-width of a confidence interval."],
             ["Welch t-test", "Two-sample t-test that does not assume equal variances."],
             ["ANOVA / Tukey HSD", "Test for differences among 3+ means / pairwise follow-up comparisons."],
             ["Mann-Whitney / Kruskal-Wallis", "Rank-based alternatives to the t-test / ANOVA."],
             ["Holm correction", "Step-down adjustment of p-values that controls the family-wise error rate."],
             ["Bootstrap", "Resampling method for estimating the sampling distribution of a statistic."],
             ["R², adjusted R²", "Proportion of variance explained by a regression, without/with penalty for extra predictors."],
             ["VIF", "Variance inflation factor; values above 5-10 indicate problematic multicollinearity."],
             ["Cook's distance", "Measure of how strongly a single observation influences a regression."]],
            [4.5 * cm, W - 4.5 * cm], align_right_from=-1),
      H1("Appendix B. Project files and reproducibility"),
      table([["File", "Purpose"],
             ["statistical_analysis.ipynb", "Complete executed notebook: all seven days of analysis with outputs and charts."],
             ["business_data.csv", "Sales data with the simulated Marketing_Spend column."],
             ["customer_churn.csv", "Customer churn data (supplementary input for tests T5-T7 and churn intervals)."],
             ["hypothesis_tests_results.txt", "Full results of the eight hypothesis tests (hypotheses, statistics, p-values, effect sizes, interpretation)."],
             ["statistical_report.pdf", "This report."],
             ["requirements.txt", "Python dependencies."],
             ["prepare_data.py / sales_data.csv", "Script and original data used to build business_data.csv (documents the simulation)."],
             ["generate_report.py / results.json / figures/", "Report generator, numeric results exported by the notebook, and all chart images."]],
            [5.2 * cm, W - 5.2 * cm], align_right_from=-1),
      Spacer(1, 6),
      P("<b>To reproduce:</b> install the packages in requirements.txt, run <i>statistical_analysis.ipynb</i> from top to bottom (it creates figures/, results.json and hypothesis_tests_results.txt), then run "
        "<i>python generate_report.py</i> to rebuild this PDF. All random procedures (bootstrap, CLT simulation, train/test split, marketing-spend simulation) use fixed seeds, so results are exactly repeatable.")]

def keep_tables(story):
    out, i = [], 0
    while i < len(story):
        f = story[i]
        if isinstance(f, Table) and len(f._cellvalues) <= 14:
            grp = [f]
            if i + 1 < len(story) and isinstance(story[i + 1], Paragraph) and story[i + 1].style.name == "small":
                grp.append(story[i + 1]); i += 1
            out.append(KeepTogether(grp))
        else: out.append(f)
        i += 1
    return out
S = keep_tables(S)
doc.multiBuild(S)
print("Wrote statistical_report.pdf")
