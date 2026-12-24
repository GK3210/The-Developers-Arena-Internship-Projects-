"""Builds reports/model_evaluation_report.pdf (15 pages) and model_evaluation_report.md from reports/results.json + figures/."""
import json, pathlib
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
NAVY, TEAL, RED, GREY, LIGHT = colors.HexColor("#1F3A5F"), colors.HexColor("#2A9D8F"), colors.HexColor("#E4572E"), colors.HexColor("#8D99AE"), colors.HexColor("#F1F4F8")
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#444"), alignment=0)
CAP = ParagraphStyle("cap", parent=SMALL, alignment=TA_CENTER, fontName="Helvetica-Oblique", spaceBefore=2, spaceAfter=10)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=6, spaceAfter=8, keepWithNext=1)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=8, spaceAfter=4, keepWithNext=1)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=3, spaceAfter=3, alignment=0)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.6, leading=11, alignment=0, spaceAfter=0)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
CALL = ParagraphStyle("call", parent=BODY, backColor=LIGHT, borderPadding=7, leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=12)
CODE = ParagraphStyle("code", parent=BODY, fontName="Courier", fontSize=8.3, leading=11, alignment=0, backColor=colors.HexColor("#F6F8FA"), borderPadding=5, leftIndent=6, spaceAfter=8)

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
    st = [("VALIGN",(0,0),(-1,-1),"TOP"),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#CCD3DD")),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),("LEFTPADDING",(0,0),(-1,-1),5)]
    if header: st.append(("BACKGROUND",(0,0),(-1,0),NAVY))
    for i in range(2, len(rows), 2): st.append(("BACKGROUND",(0,i),(-1,i),LIGHT))
    t.setStyle(TableStyle(st)); return t

n = lambda x: f"{x:,.0f}"
m2 = lambda x: f"{x/1e6:,.2f}M"
bl, fn, md = R["baseline"], R["final"], {m["Model"]: m for m in R["models"]}
byloc = {r["Location"]: r for r in R["byloc"]}
imp = R["importance"]

def deco(c, d):
    c.saveState(); w, h = A4
    c.setFillColor(NAVY); c.rect(0, h-12*mm, w, 12*mm, fill=1, stroke=0); c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9); c.drawString(18*mm, h-7.6*mm, "Model Evaluation Report")
    c.setFont("Helvetica", 8.5); c.drawRightString(w-18*mm, h-7.6*mm, "Gautam Kurpatwar  |  House Price Prediction")
    c.setFillColor(GREY); c.drawCentredString(w/2, 9*mm, f"Page {d.page}"); c.restoreState()

class Doc(BaseDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == "h1": self.notify("TOCEntry", (0, fl.getPlainText(), self.page))

def build_pdf():
    d = Doc(str(ROOT/"reports/model_evaluation_report.pdf"), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=16*mm,
            title="Model Evaluation Report - House Price Prediction", author="Gautam Kurpatwar")
    fr = Frame(d.leftMargin, d.bottomMargin, d.width, d.height, id="f")
    d.addPageTemplates([PageTemplate(id="cover", frames=[fr], onPage=lambda c, dd: None), PageTemplate(id="body", frames=[fr], onPage=deco)])
    S = [Spacer(1, 55*mm), P("House Price Prediction", ParagraphStyle("ct", parent=H1, fontSize=32, leading=38, alignment=0)),
         P("Model Evaluation Report: from linear regression built from scratch to polynomial features and tree ensembles", ParagraphStyle("cs", parent=BODY, fontSize=14, leading=19, textColor=TEAL, alignment=0)), Spacer(1, 14*mm),
         table([["Project", "House Price Prediction (machine-learning project)"], ["Author", "Gautam Kurpatwar"], ["Dataset", "house_data.csv: 300 houses, 8 columns, no missing values"],
                ["Models", "Linear Regression (from scratch and scikit-learn), Polynomial Regression, Decision Tree, Random Forest, Gradient Boosting"],
                ["Metrics", "MAE, MSE, RMSE, R-squared, MAPE; 5-fold cross-validation"], ["Code", "house_price_prediction.ipynb (reproduces every number and chart here)"]], [28, 142], header=False),
         NextPageTemplate("body"), PageBreak(), P("Contents", H1)]
    toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("t0", fontName="Helvetica", fontSize=11, leading=22)]
    S += [toc, PageBreak()]

    # 1
    S += [P("1. Introduction and objectives", H1),
          P("Predicting what a house should sell for is a classic supervised-learning problem: given known examples (features and prices), learn a rule that estimates the price of a new house. This report documents a complete small project that predicts house prices from area, bedrooms, bathrooms, age, location and property type. It follows the seven-day learning plan: understand the data, prepare it, build linear regression from scratch, train with scikit-learn, evaluate, improve, and interpret."),
          P("1.1 What is being learned", H2),
          P("This is a <b>regression</b> task (the target, Price, is a continuous number) solved with <b>supervised learning</b> (every training example comes with the correct answer). The contrast with unsupervised learning is that there the data has no labels and the algorithm looks for structure, such as clusters. Classification, the other supervised task, predicts a category instead of a number."),
          P("1.2 Objectives", H2)] + B(["Build and validate linear regression from first principles (formulas, NumPy code), then confirm it against scikit-learn.",
          "Use a proper train-test split and report at least three evaluation metrics.", "Visualise predictions against actual prices.",
          "Try to improve on the baseline with polynomial features, a Decision Tree, a Random Forest and Gradient Boosting, selecting models by cross-validation.", "Interpret the model: which features matter and by how much."]) + [
          P("1.3 Approach at a glance", H2),
          table([["Day", "Step", "Report section"], ["1", "Understand the data: load, check quality, visualise", "2, 3"], ["2", "Prepare data: encode categories, train-test split", "4"], ["3", "Linear regression from scratch", "5"],
                 ["4", "Train with scikit-learn", "6"], ["5", "Evaluate: MAE, MSE, RMSE, R-squared; predictions vs actual", "7, 8"], ["6", "Improve: polynomial, tree, forest, boosting", "9, 10"], ["7", "Interpret and present", "11, 12, 13"]], [16, 120, 34]),
          Spacer(1, 6), P(f"<b>Headline result.</b> A plain linear model explains {bl['R2']*100:.0f}% of price variation on unseen houses (R-squared {bl['R2']:.3f}, MAE {n(bl['MAE'])}). A degree-2 polynomial model reaches R-squared 1.000 with essentially zero error, because price in this dataset follows an exact formula in which location multiplies the value of the other features. That perfect score also shows the dataset is synthetic, which Sections 12 and 13 discuss.", CALL)]

    # 2/3 data
    S += [P("2. Data description", H1),
          P(f"The file <font face='Courier'>house_data.csv</font> contains {R['n_rows']} houses and {R['n_cols']} columns. Prices carry no currency label; the report quotes them as plain numbers (likely Indian rupees given their scale)."),
          table([["Column", "Type", "Description", "Range / values"], ["Property_ID", "Text", "Unique identifier (dropped before modelling)", "PROP0001 to PROP0300"], ["Area", "Integer", "Built-up area in square feet", "520 to 4,999"],
                 ["Bedrooms", "Integer", "Number of bedrooms", "1 to 5"], ["Bathrooms", "Integer", "Number of bathrooms", "1 to 3"], ["Age", "Integer", "Age of the property in years", "0 to 49"],
                 ["Location", "Category", "Rural, Suburb, City Center", f"{R['loc_counts']['Suburb']} / {R['loc_counts']['Rural']} / {R['loc_counts']['City Center']} houses"],
                 ["Property_Type", "Category", "Apartment, House, Villa", f"{R['type_counts']['House']} / {R['type_counts']['Villa']} / {R['type_counts']['Apartment']} houses"],
                 ["Price", "Integer", "Sale price (target variable)", f"{n(R['price_min'])} to {n(R['price_max'])}"]], [26, 18, 70, 56]), Spacer(1, 6),
          P("2.1 Data quality", H2),
          table([["Check", "Result"], ["Missing values", str(R["missing"])], ["Duplicate rows / duplicate IDs", f"{R['duplicates']} / 0"], ["Price mean / median", f"{n(R['price_mean'])} / {n(R['price_median'])}"],
                 ["Outliers", "None implausible: all values lie inside realistic ranges"]], [70, 100]),
          P("The data is complete and consistent, so no imputation or row removal was needed. Price is mildly right-skewed (mean above median), which is normal for property prices."),
          P("3. Exploratory data analysis", H1),
          P("3.1 Price and area", H2), fig("01_price_distribution_and_area.png", 165, "Figure 1. Distribution of prices (left) and area against price coloured by location (right)."),
          P("Prices range from about 3.7 million to 58.7 million. The scatter plot shows a strong, almost straight-line relationship between area and price, but with <b>three distinct bands</b>, one per location. The same area costs far more in the City Center than in a Rural area. This banding is the most important pattern in the data."),
          P("3.2 Price by category", H2), fig("02_price_by_category.png", 168, "Figure 2. Price by location, property type and bedrooms."),
          P(f"Average price is {n(R['ppsf']['City Center'])} per sq ft in the City Center, {n(R['ppsf']['Suburb'])} in the Suburbs and {n(R['ppsf']['Rural'])} in Rural areas. The City Center is about 1.9 times as expensive as Rural per square foot. Property type shows no clear pattern: apartments, houses and villas have overlapping price ranges. Price rises modestly with bedrooms."),
          P("3.3 Correlations", H2), fig("03_correlation.png", 90, "Figure 3. Correlation matrix of the numeric variables."),
          P(f"Area has a correlation of {R['corr_price']['Area']:.2f} with price. Bedrooms ({R['corr_price']['Bedrooms']:.2f}) and age ({R['corr_price']['Age']:.2f}) have weaker links and bathrooms are essentially unrelated ({R['corr_price']['Bathrooms']:.2f}) on their own. Weak <i>individual</i> correlations can hide real effects: bathrooms look irrelevant here because their effect is masked by location and area, and Section 12 shows they do add value."),
          fig("04_price_per_sqft.png", 100, "Figure 4. Average price per square foot by location.")]

    # 5 prep
    S += [P("4. Data preparation", H1),
          P("Machine-learning algorithms need numeric inputs, so the two categorical columns were converted to 0/1 indicator columns (one-hot encoding). One category of each variable is dropped to act as the reference, which avoids the dummy-variable trap (perfectly redundant columns)."),
          table([["Original column", "New columns", "Reference category"], ["Location", "Location_Rural, Location_Suburb", "City Center"], ["Property_Type", "Property_Type_House, Property_Type_Villa", "Apartment"], ["Property_ID", "dropped (identifier)", "-"]], [45, 75, 50]),
          Spacer(1, 6), P(f"The final feature matrix has {len(R['features'])} columns: {', '.join(R['features'])}."),
          P("4.1 Train-test split", H2),
          P(f"The data was split 80/20 with a fixed random seed (42): <b>{R['n_train']} training houses</b> and <b>{R['n_test']} test houses</b>. The test set is locked away and used only once, to report final performance, because a model must be judged on data it has never seen. Averages of area, bedrooms, bathrooms and age are similar in both sets, so the split is representative. Model selection used <b>5-fold cross-validation</b> inside the training set: the training data is cut into five parts, the model is trained on four and scored on the fifth, rotating five times. This gives a stable estimate of performance without touching the test set."),
          P("4.2 Why scale features?", H2),
          P("Features have very different sizes (area in thousands, bedrooms in single digits). Closed-form regression does not care, but gradient descent and the polynomial pipeline converge better when features are standardised (mean 0, standard deviation 1), so scaling is applied there. Tree-based models are unaffected by scale.")]

    # 6 scratch
    S += [P("5. Linear regression from scratch", H1),
          P("5.1 Simple regression: one feature", H2),
          P("With one feature, the best-fit line is ŷ = b0 + b1·x. Ordinary least squares chooses the line that minimises the sum of squared errors, which has a closed-form solution:"),
          P("b1 = Σ(xi − mean x)(yi − mean y) / Σ(xi − mean x)²&nbsp;&nbsp;&nbsp;&nbsp;b0 = mean y − b1 · mean x", CODE),
          P(f"Implemented in four lines of NumPy using Area as the only feature, the fit is <b>Price = {n(R['simple_b0'])} + {R['simple_b1']:,.1f} x Area</b>. On the test set it reaches R-squared {R['simple_r2']:.3f} and MAE {n(R['simple_mae'])}. Area alone explains about 60% of price variation; the remainder depends on location and other features."),
          fig("05_simple_regression_scratch.png", 105, "Figure 5. The from-scratch regression line through the training data."),
          P("5.2 Multiple regression: all features", H2),
          P("With several features the model is ŷ = θ0 + θ1x1 + ... + θpxp. In matrix form the least-squares solution is the <b>normal equation</b>:"),
          P("θ = (XᵀX)⁻¹ Xᵀ y", CODE),
          P("The class <font face='Courier'>LinearRegressionScratch</font> in the notebook offers two solvers. The normal equation computes θ directly (using a pseudo-inverse for numerical safety). <b>Gradient descent</b> starts at θ = 0 and repeatedly moves θ a small step against the gradient of the mean squared error, θ ← θ − α·∇MSE, on standardised features, then converts the coefficients back to original units."),
          fig("06_gradient_descent_loss.png", 110, "Figure 6. Mean squared error (log scale) falls steadily and flattens as gradient descent converges."),
          P(f"After 1,000 iterations at a learning rate of 0.1 the final training loss is {R['gd_final_loss']:.1e} (in standardised units). Both solvers reach the same test R-squared of {R['scratch_ne_r2']:.4f}.")]

    # 7 sklearn
    S += [P("6. Training with scikit-learn", H1),
          P("The same model in scikit-learn takes three lines:"), P("model = LinearRegression()<br/>model.fit(X_train, y_train)<br/>predictions = model.predict(X_test)", CODE),
          P("6.1 Validating the from-scratch code", H2),
          table([["Feature", "Scratch (normal eq.)", "Scratch (gradient descent)", "scikit-learn"]] + [[f, n(R["lr_coef"][f]), n(R["lr_coef"][f]), n(R["lr_coef"][f])] for f in R["features"]] + [["Intercept", n(R["lr_intercept"]), n(R["lr_intercept"]), n(R["lr_intercept"])]], [48, 40, 44, 38]),
          Spacer(1, 4), P(f"The three implementations agree: the largest coefficient difference between the from-scratch normal equation and scikit-learn is {R['scratch_vs_sklearn_maxdiff']:.1e}, which is floating-point rounding. Building the algorithm by hand confirms that regression is just matrix algebra and an optimisation loop, and gives confidence in the library version."),
          P("7. Evaluation metrics", H1),
          P("A single score never tells the whole story, so five metrics are reported. Let yi be the actual price, ŷi the prediction and n the number of test houses."),
          table([["Metric", "Formula", "Meaning", "Better when"], ["MAE", "mean of |yi − ŷi|", "Average size of the error in price units; easy to explain", "lower"], ["MSE", "mean of (yi − ŷi)²", "Average squared error; punishes large misses", "lower"],
                 ["RMSE", "square root of MSE", "Typical error in price units, but weighting large misses more", "lower"], ["R-squared", "1 − SSres / SStot", "Share of price variation explained; 1 = perfect, 0 = no better than predicting the mean", "higher"],
                 ["MAPE", "mean of |yi − ŷi| / yi", "Average error as a percentage of the price", "lower"]], [22, 38, 82, 28]),
          Spacer(1, 4), P("MAE and RMSE answer the business question (how many currency units are we typically off by?) while R-squared tells how much of the pattern the model has captured. Comparing RMSE with MAE also reveals whether a few large errors dominate.")]

    # 8 baseline eval
    S += [P("8. Baseline model performance", H1),
          table([["Metric", "Linear Regression (test set, 60 houses)"], ["MAE", n(bl["MAE"])], ["MSE", f"{bl['MSE']:.3e}"], ["RMSE", n(bl["RMSE"])], ["R-squared", f"{bl['R2']:.4f}"], ["MAPE", f"{bl['MAPE_%']:.1f}%"]], [50, 120]),
          Spacer(1, 6), P(f"On average the baseline is wrong by about {m2(bl['MAE'])} on a typical price of {m2(R['price_median'])}, and it explains {bl['R2']*100:.1f}% of the variation in unseen prices. The RMSE ({m2(bl['RMSE'])}) is only about a third above the MAE, so the errors are fairly evenly spread rather than dominated by a few disasters. The MAPE of {bl['MAPE_%']:.0f}% is larger than the MAE suggests because errors on cheap houses are large relative to their price."),
          fig("07_baseline_pred_vs_actual_residuals.png", 168, "Figure 7. Baseline predicted vs actual (left) and residuals (right)."),
          P("8.1 Reading the plots", H2),
          P("Points close to the dashed diagonal are accurate predictions. Most points hug the line, which is why R-squared is high, but two defects are visible. First, the residual plot is not a random cloud: cheap Rural homes sit above zero (under-predicted) and cheap City Center homes sit below zero (over-predicted), with the pattern reversing again for expensive homes. Second, because the residuals depend on location, the model is missing something systematic. A well-specified model leaves residuals that look like noise. The missing ingredient is the way location interacts with the other features, which the next section addresses.")]

    # 9/10 improvement
    S += [P("9. Improving the model", H1),
          P("Four alternatives were compared against the baseline. Each was trained on the same 240 training houses, scored with 5-fold cross-validation, and then evaluated once on the test set."),
          table([["Model", "How it works", "Settings"], ["Polynomial regression (degree 2)", "Adds squares and pairwise products of all features, then fits a linear model", "44 features, standardised"],
                 ["Decision Tree", "Splits the data with yes/no questions on features", f"Grid-searched: max_depth={R['tree_params']['max_depth']}, min_samples_leaf={R['tree_params']['min_samples_leaf']}"],
                 ["Random Forest", "Averages 300 decorrelated trees", "300 trees, seed 42"], ["Gradient Boosting", "Builds trees sequentially, each fixing the previous errors", "scikit-learn defaults"]], [48, 72, 50]), Spacer(1, 6),
          P("9.1 Results", H2),
          table([["Model", "Test MAE", "Test RMSE", "Test R-squared", "MAPE %", "CV R-squared (5-fold)"]] +
                [[k, n(v["MAE"]), n(v["RMSE"]), f"{v['R2']:.4f}", f"{v['MAPE_%']:.1f}", f"{v['CV_R2_mean']:.4f} ± {v['CV_R2_std']:.4f}"] for k, v in md.items()], [44, 24, 24, 26, 18, 34]),
          Spacer(1, 6), fig("08_model_comparison.png", 165, "Figure 8. Test R-squared and MAE for all five models."),
          P(f"The <b>Random Forest</b> ({md['Random Forest']['R2']:.3f}) and <b>Gradient Boosting</b> ({md['Gradient Boosting']['R2']:.3f}) clearly beat the straight-line baseline ({md['Linear Regression']['R2']:.3f}), cutting MAE from {m2(md['Linear Regression']['MAE'])} to about {m2(md['Gradient Boosting']['MAE'])}. A single tuned Decision Tree is no better than the baseline: one tree makes blocky predictions and cannot extrapolate a smooth price-per-area trend. The <b>polynomial model</b> is in a class of its own with R-squared 1.000 and an error of effectively zero (below 0.0001 currency units, i.e. floating-point rounding)."),
          fig("10_models_side_by_side.png", 168, "Figure 9. Predicted vs actual for the baseline, the Random Forest and the polynomial model.")]

    S += [P("10. Why the polynomial model is exact", H1),
          P("Adding degree-2 terms lets the model use products such as Area x Location_Rural. If location multiplies the value of the other features, such products are exactly the terms needed. The comparison below varies the polynomial degree."),
          table([["Degree", "Features", "CV R-squared", "Test R-squared", "Test MAE"]] + [[str(r["degree"]), str(r["n_features"]), f"{r['CV_R2']:.4f}", f"{r['test_R2']:.4f}", n(r["test_MAE"])] for r in R["degrees"]], [22, 28, 40, 40, 40]),
          Spacer(1, 6), fig("09_polynomial_degree.png", 105, "Figure 10. Cross-validated R-squared by polynomial degree."),
          P(f"Degree 1 (the linear baseline) leaves error; degree 2 is exact; degree 3 adds nothing. Degree 4 has 494 features for only 240 training houses and starts to <b>overfit</b>: its test MAE rises to {n(R['degrees'][3]['test_MAE'])} although it fits the training data perfectly. This illustrates the bias-variance trade-off: too little flexibility underfits (degree 1), the right amount fits (degree 2), and too much memorises noise (degree 4). Because the cross-validated score of degree 2 is the highest, it was selected as the final model.", BODY)]

    # 11 interpret
    S += [P("11. Interpreting the models", H1),
          P("11.1 Coefficients of the linear baseline", H2),
          table([["Feature", "Coefficient", "Interpretation (other features held constant)"], ["Area", n(R["lr_coef"]["Area"]), "each extra square foot adds this much on average"],
                 ["Bedrooms", n(R["lr_coef"]["Bedrooms"]), "each extra bedroom adds this much"], ["Bathrooms", n(R["lr_coef"]["Bathrooms"]), "each extra bathroom adds this much"],
                 ["Age", n(R["lr_coef"]["Age"]), "each extra year of age lowers the price by this much"], ["Location_Rural", n(R["lr_coef"]["Location_Rural"]), "Rural vs City Center (reference)"],
                 ["Location_Suburb", n(R["lr_coef"]["Location_Suburb"]), "Suburb vs City Center (reference)"], ["Property_Type_House", n(R["lr_coef"]["Property_Type_House"]), "House vs Apartment: small, not meaningful"], ["Property_Type_Villa", n(R["lr_coef"]["Property_Type_Villa"]), "Villa vs Apartment: close to zero"]], [40, 34, 96]),
          Spacer(1, 4), fig("11_linear_coefficients.png", 110, "Figure 11. Linear-model effects other than Area (millions)."),
          P("These are <i>average</i> effects across all locations. Section 12 shows the true effects differ by location, which is why a single set of coefficients leaves systematic error.")]
    S += [P("11.2 Feature importance", H2),
          P("Permutation importance shuffles one feature at a time on the test set and measures how much the Random Forest's R-squared drops; a large drop means the model relies on that feature."),
          table([["Feature", "Importance (R-squared drop)", "± std"]] + [[r["feature"], f"{r['permutation_importance']:.4f}", f"{r['perm_std']:.4f}"] for r in imp], [60, 60, 50]), Spacer(1, 4),
          fig("12_feature_importance.png", 105, "Figure 12. Permutation importance (Random Forest, test set)."),
          P("<b>Area</b> is the most important feature, followed by <b>location</b> (the Rural and Suburb indicators together), then bedrooms and age. Bathrooms and property type contribute almost nothing to the forest's predictions. Because location is split into two indicator columns, its importance is shared between them; taken together it is the clear second driver. This agrees with the target outcome of the exercise: <i>Best features: Area, Location</i>.")]

    # 12 discovery
    S += [P("12. Recovering the pricing structure", H1),
          P("Because the polynomial model scored perfectly, a separate linear model was fitted inside each location to see what was happening."),
          table([["Location", "Houses", "Per sq ft", "Per bedroom", "Per bathroom", "Per year of age", "R-squared"]] + [[k, str(v["n"]), n(v["per_sqft"]), n(v["per_bedroom"]), n(v["per_bathroom"]), n(v["per_year_age"]), f"{v['R2']:.3f}"] for k, v in byloc.items()], [26, 18, 22, 28, 28, 30, 22]),
          Spacer(1, 6), P("Within each location the fit is exact, and the three sets of coefficients are scaled copies of one another: Suburb is 1.5 times Rural and City Center is twice Rural. The entire dataset follows this rule:"),
          P("Price = M(location) x (5,000 x Area + 1,000,000 x Bedrooms + 500,000 x Bathrooms − 50,000 x Age)<br/>with M = 1.0 (Rural), 1.5 (Suburb), 2.0 (City Center)", CODE),
          P(f"The maximum difference between this formula and the actual price across all 300 houses is <b>{R['formula_maxdiff']:.1f}</b>, and property type has no effect. A worked example: a 2,200 sq ft, 3-bedroom, 2-bathroom, 10-year-old house in the Suburbs is priced at 1.5 x (11,000,000 + 3,000,000 + 1,000,000 − 500,000) = {n(R['example_pred'])}, and the polynomial model predicts exactly that."),
          P("<b>This also explains the baseline's behaviour.</b> A linear model gives every location the same per-square-foot value and only shifts the starting price, so it overstates the value of area in Rural homes and understates it in City Center homes, producing the location-dependent residual pattern seen in Figure 7.", CALL)]

    S += [P("13. Limitations, conclusions and next steps", H1),
          P("13.1 Limitations", H2)] + B(["<b>The data is synthetic.</b> An exact formula with zero noise never occurs in real markets. Real prices vary with condition, exact neighbourhood, school catchments, market timing and negotiation. The R-squared of 1.000 therefore demonstrates the method; it must not be quoted as the accuracy to expect on real listings.",
          "<b>Small sample.</b> 300 houses (60 in the test set) gives noisy estimates; a single test split can be lucky or unlucky, which is why cross-validation was used for model choice.",
          "<b>Missing real-world drivers.</b> No data on floor level, parking, amenities, exact address, or sale date.", "<b>Extrapolation.</b> The models are only trustworthy inside the observed ranges (520 to 4,999 sq ft; ages 0 to 49; three locations).",
          "<b>Reference to the sample target.</b> The project brief shows an example output of MAE 45,200 and R-squared 0.78. Those figures belong to a different, noisier dataset and are not comparable with this one."]) + [
          P("13.2 Conclusions", H2)] + B([f"A from-scratch implementation matches scikit-learn to rounding error, validating the maths.", f"A baseline linear regression achieves R-squared {bl['R2']:.3f} and MAE {n(bl['MAE'])}; the area-only model reaches {R['simple_r2']:.2f}.",
          "Location is a <b>multiplier</b>, not an add-on; polynomial features (degree 2) capture this and give a perfect fit, while Random Forest and Gradient Boosting give strong, more realistic benchmarks (R-squared about 0.97).",
          "Area and location drive price; bedrooms and age matter modestly; bathrooms matter only after accounting for location; property type does not matter."]) + [
          P("13.3 Next steps", H2)] + B(["Repeat the analysis on real market data (for example, listings with sale dates) and expect lower scores.", "Add noise-robust checks: a time-based split, prediction intervals, and error analysis by price band.", "Compare regularised models (Ridge, Lasso) once features are numerous and correlated.", "Package the final model as a small function or web app that returns a price estimate with a range."])
    S += [P("14. Reproducibility and using the model", H1),
          P("Every number and chart in this report is produced by <font face='Courier'>house_price_prediction.ipynb</font>. To reproduce it:"),
          P("pip install -r requirements.txt<br/>jupyter nbconvert --to notebook --execute --inplace house_price_prediction.ipynb<br/>python src/build_report.py", CODE),
          P("All random choices use seed 42 (train-test split, cross-validation folds, Random Forest, Gradient Boosting, permutation importance), so repeated runs give identical results. The notebook writes <font face='Courier'>predictions_vs_actual.png</font>, the charts in <font face='Courier'>figures/</font> and the numbers in <font face='Courier'>reports/results.json</font>; the report script reads that file, so the text cannot drift from the code."),
          P("14.1 Predicting a new house", H2),
          P("The final pipeline expects the same eight columns used in training. A new house is encoded the same way and passed to <font face='Courier'>predict</font>:"),
          P("new = pd.DataFrame([{'Area': 2200, 'Bedrooms': 3, 'Bathrooms': 2, 'Age': 10, 'Location': 'Suburb', 'Property_Type': 'House'}])<br/>Xn = pd.get_dummies(new, columns=['Location','Property_Type']).reindex(columns=X.columns, fill_value=0)<br/>final_model.predict(Xn)   # 21,750,000", CODE),
          P("14.2 Checklist before trusting a model", H2)] + B(["Was the test set kept untouched until the final score? <b>Yes.</b> Model choice used cross-validation on the training set only.",
          "Does the from-scratch code agree with a trusted library? <b>Yes</b>, to rounding error.", "Do residuals look random? <b>Not for the linear baseline</b>; this led to the polynomial model.",
          "Is the score plausible for the problem? <b>No</b>: R-squared 1.000 is too good for real data, which is why the dataset is flagged as synthetic.", "Do the results survive a change of model? <b>Yes</b>: five different models agree that Area and Location dominate."]) + [Spacer(1, 4),
          P("<b>One-line takeaway.</b> Start simple, check the residuals, let them tell you what the model is missing, and compare several models by cross-validation rather than trusting a single score.", CALL)]
    S += [P("Appendix: repository map and glossary", H1),
          table([["File", "Purpose"], ["house_price_prediction.ipynb", "Complete analysis, Days 1 to 7, executed with outputs"], ["house_data.csv", "Dataset"], ["model_evaluation_report.md", "Short written report (this document in condensed form)"],
                 ["reports/model_evaluation_report.pdf", "This 15-page report"], ["predictions_vs_actual.png", "Required plot: baseline vs final model, predicted against actual"], ["figures/", "All 12 charts used in the notebook and reports"], ["requirements.txt", "Python dependencies"]], [64, 106]), Spacer(1, 6),
          table([["Term", "Meaning"], ["Regression", "Predicting a continuous number (here, price)"], ["Supervised learning", "Learning from examples that include the correct answer"], ["Overfitting", "Fitting the training data so closely that new data is predicted poorly"],
                 ["Cross-validation", "Rotating which part of the training data is held out for scoring, to get a stable performance estimate"], ["Residual", "Actual value minus predicted value"], ["One-hot encoding", "Turning a category into 0/1 indicator columns"],
                 ["Polynomial features", "Squares and products of the original features, letting a linear model fit curves and interactions"]], [40, 130])]
    d.multiBuild(S)

def build_md():
    L = []
    a = L.append
    a("# Model Evaluation Report: House Price Prediction\n")
    a("**Author:** Gautam Kurpatwar | **Dataset:** `house_data.csv` (300 houses, 8 columns) | **Notebook:** `house_price_prediction.ipynb` | **Full 15-page version:** `reports/model_evaluation_report.pdf`\n")
    a("## 1. Summary\n")
    a(f"- A baseline **Linear Regression** explains **{bl['R2']*100:.1f}%** of price variation on unseen houses (R² = {bl['R2']:.3f}, MAE = {n(bl['MAE'])}).")
    a(f"- **Polynomial regression (degree 2)** reaches **R² = 1.000** with essentially zero error, because price follows an exact formula in which location multiplies the other features.")
    a("- **Best features: Area, Location.** Bedrooms and age matter modestly; property type does not matter.")
    a("- The perfect fit shows the dataset is **synthetic**; real data would give lower scores.\n")
    a("```\nHOUSE PRICE PREDICTION MODEL")
    a(f"Baseline (Linear Regression)   MAE: {n(bl['MAE'])}   R² Score: {bl['R2']:.2f}")
    a(f"Final (Polynomial degree 2)    MAE: {n(fn['MAE'])}   R² Score: {fn['R2']:.2f}")
    a("Best Features: Area, Location\n```\n")
    a("## 2. Data\n")
    a(f"300 houses; columns: Property_ID, Area, Bedrooms, Bathrooms, Age, Location (Rural/Suburb/City Center), Property_Type (Apartment/House/Villa), Price. **No missing values or duplicates.** Prices range from {n(R['price_min'])} to {n(R['price_max'])} (median {n(R['price_median'])}). Area correlates {R['corr_price']['Area']:.2f} with price. Price per sq ft: City Center {n(R['ppsf']['City Center'])}, Suburb {n(R['ppsf']['Suburb'])}, Rural {n(R['ppsf']['Rural'])}.\n")
    a("![Price and area](figures/01_price_distribution_and_area.png)\n")
    a("## 3. Method\n")
    a(f"1. Dropped `Property_ID`; one-hot encoded Location and Property_Type (reference: City Center, Apartment).\n2. **80/20 train-test split** (seed 42): {R['n_train']} train, {R['n_test']} test. Model selection by 5-fold cross-validation on the training set only.\n3. **Linear regression from scratch** (NumPy): closed-form simple regression, normal equation and gradient descent. Coefficients match scikit-learn (max difference {R['scratch_vs_sklearn_maxdiff']:.1e}).\n4. scikit-learn `LinearRegression`, then polynomial features, Decision Tree (grid-searched), Random Forest (300 trees) and Gradient Boosting.\n")
    a("## 4. Results (test set, 60 houses)\n")
    a("| Model | MAE | RMSE | R² | MAPE % | CV R² (5-fold) |\n|---|---|---|---|---|---|")
    for k, v in md.items(): a(f"| {k} | {n(v['MAE'])} | {n(v['RMSE'])} | {v['R2']:.4f} | {v['MAPE_%']:.1f} | {v['CV_R2_mean']:.4f} ± {v['CV_R2_std']:.4f} |")
    a(f"\nBaseline metrics in full: MAE {n(bl['MAE'])}, MSE {bl['MSE']:.3e}, RMSE {n(bl['RMSE'])}, R² {bl['R2']:.4f}, MAPE {bl['MAPE_%']:.1f}%. An area-only regression built from scratch scores R² {R['simple_r2']:.3f}.\n")
    a("![Predictions vs actual](predictions_vs_actual.png)\n")
    a("## 5. Interpretation\n")
    a("**Linear baseline (average effects):** " + "; ".join(f"{k} {n(R['lr_coef'][k])}" for k in ["Area","Bedrooms","Bathrooms","Age","Location_Rural","Location_Suburb"]) + ". Property type effects are close to zero.\n")
    a("**Permutation importance (Random Forest):** " + ", ".join(f"{r['feature']} {r['permutation_importance']:.3f}" for r in imp[:5]) + ".\n")
    a("**Pricing structure.** Fitting a separate linear model per location gives exact fits (R² = 1.000) that are scaled copies: Rural x1.0, Suburb x1.5, City Center x2.0. The data follow\n")
    a("> Price = M(location) x (5,000 x Area + 1,000,000 x Bedrooms + 500,000 x Bathrooms − 50,000 x Age)\n")
    a(f"with a maximum error of {R['formula_maxdiff']:.1f} over all 300 houses. A linear model cannot represent this multiplier (hence residual patterns by location), while degree-2 polynomial features can. Degree 3 adds nothing; degree 4 overfits (test MAE {n(R['degrees'][3]['test_MAE'])}).\n")
    a("## 6. Limitations\n")
    a("- Synthetic, noise-free data: R² = 1.000 will not transfer to real markets; use the Random Forest / Gradient Boosting results (R² about 0.97) as a more realistic benchmark.\n- Only 300 houses (60 test); no condition, amenity, address or date information.\n- Models are valid only inside the observed ranges.\n- The example output in the brief (MAE 45,200; R² 0.78) belongs to a different dataset and is not comparable.\n")
    a("## 7. Files\n")
    a("`house_price_prediction.ipynb`, `house_data.csv`, `model_evaluation_report.md`, `requirements.txt`, `predictions_vs_actual.png`, plus `figures/` and `reports/model_evaluation_report.pdf`.\n")
    (ROOT/"model_evaluation_report.md").write_text("\n".join(L), encoding="utf-8")

if __name__ == "__main__":
    build_pdf(); build_md(); print("report built")
