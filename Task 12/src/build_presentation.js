// Builds presentation/business_presentation.pptx from reports/results.json and figures/
const pptxgen = require("pptxgenjs");
const fs = require("fs"), path = require("path");
let applyTheme = null; try { ({ applyTheme } = require(process.env.APPLY_THEME || "/mnt/skills/public/pptx/scripts/apply_theme.js")); } catch (e) { console.log("theme helper not found; skipping"); }
const ROOT = path.resolve(__dirname, ".."); const R = JSON.parse(fs.readFileSync(path.join(ROOT, "reports/results.json"))); const FIG = (n) => path.join(ROOT, "figures", n);
const pct = (x, d = 0) => (x * 100).toFixed(d) + "%"; const num = (x) => Math.round(x).toLocaleString("en-US");
const TM = R.test_metrics, CI = R.test_ci, PO = R.pooled_outcome, Q = R.quality, SENS = R.sensitivity;
const NAVY = "1F3A5F", TEAL = "2A9D8F", RED = "E4572E", GREY = "8D99AE", LIGHT = "F1F4F8", INK = "22303F", WHITE = "FFFFFF", AMBER = "F4A261";
const THEME = { name: "Churn DS", headFontFace: "Georgia", bodyFontFace: "Calibri", colors: { dk1: INK, lt1: WHITE, dk2: NAVY, lt2: LIGHT, accent1: NAVY, accent2: TEAL, accent3: RED, accent4: AMBER, accent5: GREY, accent6: "5B7DB1", hlink: TEAL, folHlink: GREY } };
const pres = new pptxgen(); pres.layout = "LAYOUT_16x9"; pres.theme = { headFontFace: "Georgia", bodyFontFace: "Calibri" }; pres.title = "Customer Churn Risk Scorer"; pres.author = "Gautam Kurpatwar";
pres.defineSlideMaster({ title: "DARK", background: { color: NAVY } });
pres.defineSlideMaster({ title: "CONTENT", background: { color: WHITE }, objects: [{ rect: { x: 0, y: 5.3, w: 10, h: 0.325, fill: { color: LIGHT } } }, { text: { text: "Customer Churn Risk Scorer  |  Gautam Kurpatwar", options: { x: 0.5, y: 5.3, w: 6, h: 0.325, fontSize: 9, color: GREY, margin: 0, valign: "middle" } } }], slideNumber: { x: 9.0, y: 5.3, w: 0.6, h: 0.325, fontSize: 9, color: GREY, align: "right" } });
let count = 0;
function content(title, notes) { const s = pres.addSlide({ masterName: "CONTENT" }); count++; s.addText(title, { x: 0.5, y: 0.28, w: 9, h: 0.75, fontFace: "Georgia", fontSize: 24, bold: true, color: NAVY, valign: "top", margin: 0, isTextBox: true }); if (notes) s.addNotes(notes); return s; }
const card = (s, x, y, w, h, fill = LIGHT) => s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 } });
function stat(s, x, y, w, big, label, color = RED, h = 1.15) { card(s, x, y, w, h); s.addText(big, { x, y: y + 0.08, w, h: 0.62, fontSize: 30, bold: true, color, align: "center", fontFace: "Georgia", margin: 0, isTextBox: true }); s.addText(label, { x: x + 0.1, y: y + 0.7, w: w - 0.2, h: h - 0.75, fontSize: 11, color: INK, align: "center", valign: "top", margin: 0, isTextBox: true }); }
const cb = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelColor: INK, valAxisLabelColor: GREY, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: "E1E6EE", size: 0.5 }, catGridLine: { style: "none" }, showValue: true, dataLabelFontSize: 11, dataLabelFontBold: true, dataLabelColor: INK, valAxisHidden: true };
const bullets = (arr, o = {}) => arr.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < arr.length - 1, ...o } }));

// 1 title
{ const s = pres.addSlide({ masterName: "DARK" }); count++;
  s.addShape(pres.shapes.OVAL, { x: 7.3, y: 0.7, w: 2.1, h: 2.1, fill: { color: TEAL }, line: { color: TEAL, width: 0 } }); s.addText(pct(R.eda_first_year_churn), { x: 7.3, y: 1.2, w: 2.1, h: 0.8, fontFace: "Georgia", fontSize: 38, bold: true, color: WHITE, align: "center", margin: 0, isTextBox: true }); s.addText("first-year churn", { x: 7.3, y: 1.95, w: 2.1, h: 0.4, fontSize: 13, color: WHITE, align: "center", margin: 0, isTextBox: true });
  s.addText("Customer Churn Risk Scorer", { x: 0.6, y: 1.0, w: 6.4, h: 1.5, fontFace: "Georgia", fontSize: 34, bold: true, color: WHITE, margin: 0, valign: "top", isTextBox: true });
  s.addText("From data to a deployed application: who should the retention team contact, and what is it worth?", { x: 0.6, y: 2.75, w: 6.2, h: 0.9, fontSize: 16, color: "CADCFC", margin: 0, valign: "top", isTextBox: true });
  s.addText("Comprehensive Data Science Project  |  Gautam Kurpatwar", { x: 0.6, y: 4.5, w: 8, h: 0.4, fontSize: 12, color: "CADCFC", margin: 0, isTextBox: true });
  s.addNotes("Open with the finding: nearly two in three first-year customers leave, and none leave afterwards. The talk shows how that becomes a deployed tool."); }

// 2 exec summary
{ const s = content("Executive summary", "Four numbers: test ROC-AUC, PR-AUC, return, speed. Then the three messages."); const w = 2.05;
  stat(s, 0.5, 1.15, w, TM.roc_auc.toFixed(2), "ROC-AUC, locked test set", TEAL); stat(s, 0.5 + (w + 0.2), 1.15, w, TM.pr_auc.toFixed(2), "PR-AUC (base rate 0.11)", TEAL); stat(s, 0.5 + 2 * (w + 0.2), 1.15, w, PO.roi.toFixed(1) + "x", "return on targeted outreach (30% save rate assumed)", RED); stat(s, 0.5 + 3 * (w + 0.2), 1.15, w, "22 ms", "to score one customer in the web app", NAVY);
  s.addText(bullets([`Churn is a first-year problem: all ${Q.n_churned} churners have tenure of ${Q.max_churn_tenure} months or less.`, `Contact customers with churn probability above ${pct(R.thr_analytic, 1)}: the break-even point from the economics.`, `Targeted outreach earns about ${num(PO.net_benefit)} a year across 500 customers; contacting everyone loses money.`, "Delivered as a web app with a JSON API, CSV batch scoring, tests and drift monitoring.", "Caveat: only 53 churners, data looks synthetic, save rate is an assumption: pilot first."]), { x: 0.5, y: 2.6, w: 9, h: 2.5, fontSize: 15, color: INK, valign: "top", paraSpaceAfter: 8, margin: 0, isTextBox: true }); }

// 3 problem
{ const s = content("The decision: who do we contact?", "Frame the money logic: contact when p x save rate x 12 x bill > 1 x bill. The bill cancels.");
  card(s, 0.5, 1.2, 4.3, 3.75); s.addText("The problem", { x: 0.7, y: 1.3, w: 3.9, h: 0.4, fontSize: 17, bold: true, color: NAVY, fontFace: "Georgia", margin: 0, isTextBox: true });
  s.addText(bullets(["About 1 customer in 9 leaves, and leavers pay more than average (12% of monthly revenue).", "Contacting everyone wastes the incentive budget; contacting nobody loses customers.", "The team needs a ranked list, a rule, and a measured business case."]), { x: 0.7, y: 1.75, w: 3.9, h: 3.1, fontSize: 13, color: INK, valign: "top", paraSpaceAfter: 7, margin: 0, isTextBox: true });
  card(s, 5.1, 1.2, 4.4, 3.75, "E8F4F2"); s.addText("The break-even rule", { x: 5.3, y: 1.3, w: 4.0, h: 0.4, fontSize: 17, bold: true, color: NAVY, fontFace: "Georgia", margin: 0, isTextBox: true });
  s.addText("p x 0.30 x 12 x bill  >  1 x bill", { x: 5.3, y: 1.85, w: 4.0, h: 0.5, fontSize: 16, bold: true, color: TEAL, fontFace: "Consolas", margin: 0, isTextBox: true });
  s.addText(bullets(["30% of contacted would-be churners are saved (assumption)", "The offer costs one month of the bill", "A saved customer keeps paying 12 months"]), { x: 5.3, y: 2.45, w: 4.0, h: 1.4, fontSize: 12.5, color: INK, valign: "top", paraSpaceAfter: 5, margin: 0, isTextBox: true });
  s.addText("Contact when churn probability > " + pct(R.thr_analytic, 1), { x: 5.3, y: 4.0, w: 4.0, h: 0.8, fontSize: 16, bold: true, color: RED, margin: 0, isTextBox: true }); }

// 4 data
{ const s = content("Three files provided, one fit for the problem", "Explain the decision to use only the churn file, and the TotalCharges finding.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: 12 } }); const cell = (t, i, o = {}) => ({ text: t, options: { fill: { color: i % 2 ? LIGHT : WHITE }, ...o } });
  s.addTable([[hdr("File"), hdr("Rows"), hdr("Finding"), hdr("Used")], [cell("customer_churn", 0, { bold: true }), cell("500", 0), cell("Complete and valid; a real, uncertain outcome (churn)", 0), cell("Yes", 0, { bold: true, color: TEAL })], [cell("house_prices", 1, { bold: true }), cell("300", 1), cell("Price is an exact formula: nothing uncertain to predict", 1), cell("No", 1)], [cell("sales_data", 2, { bold: true }), cell("100", 2), cell("100 one-time buyers; IDs cannot be linked to churn customers", 2), cell("No", 2)]],
    { x: 0.5, y: 1.2, w: 9, colW: [1.7, 0.8, 5.5, 1.0], fontSize: 12, color: INK, border: { type: "solid", color: "D7DEE8", pt: 0.5 }, rowH: 0.42, valign: "middle", margin: [0, 0.08, 0, 0.08] });
  card(s, 0.5, 3.3, 9, 1.65); s.addText("Data quality: one real problem", { x: 0.7, y: 3.38, w: 8.6, h: 0.4, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(bullets([`No missing values, duplicates or out-of-range values (schema validation also protects the API).`, `TotalCharges matches tenure x monthly charge for only ${pct(Q.totalcharges_within_10pct, 0)} of customers, so it is excluded and flagged to the data owner.`]), { x: 0.7, y: 3.85, w: 8.6, h: 1.0, fontSize: 13, color: INK, valign: "top", paraSpaceAfter: 5, margin: 0, isTextBox: true }); }

// 5 first year
{ const s = content("Every churner left in the first year", "Zero of 334 training customers beyond month 12 churned.");
  const tb = R.eda_tenure_bands; s.addChart(pres.charts.BAR, [{ name: "Churn rate", labels: tb.map((t) => t.Tenure + " months"), values: tb.map((t) => t.mean) }], { x: 0.5, y: 1.2, w: 5.6, h: 3.9, barDir: "col", chartColors: [RED], showLegend: false, dataLabelFormatCode: "0%", valAxisMaxVal: 0.8, valAxisMinVal: 0, ...cb, catAxisLabelFontSize: 12 });
  stat(s, 6.4, 1.3, 3.1, pct(R.eda_first_year_churn), `first-year churn (training customers: ${tb[0].sum} of ${tb[0].count})`); stat(s, 6.4, 2.65, 3.1, "0", "churners after month 12", TEAL);
  s.addText("A model that knows how new a customer is already knows most of what matters.", { x: 6.4, y: 4.0, w: 3.1, h: 0.9, fontSize: 13, color: INK, valign: "top", margin: 0, isTextBox: true }); }

// 6 drivers
{ const s = content("Contract type matters; payment and paperless do not", "Contract p < 0.001; others not significant. So do not aim retention spend at payment method or senior status.");
  const ct = R.eda_cat_rates.Contract; s.addChart(pres.charts.BAR, [{ name: "Churn rate", labels: ct.map((c) => c.Contract), values: ct.map((c) => c.mean) }], { x: 0.5, y: 1.2, w: 5.2, h: 3.9, barDir: "col", chartColors: [NAVY], showLegend: false, dataLabelFormatCode: "0.0%", valAxisMaxVal: 0.3, valAxisMinVal: 0, ...cb });
  const T = R.eda_tests; const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: 11 } }); const row = (n, p, i) => [{ text: n, options: { fill: { color: i % 2 ? LIGHT : WHITE } } }, { text: p < 0.001 ? "< 0.001" : p.toFixed(2), options: { fill: { color: i % 2 ? LIGHT : WHITE } } }, { text: p < 0.05 ? "Significant" : "No", options: { bold: true, color: p < 0.05 ? TEAL : RED, fill: { color: i % 2 ? LIGHT : WHITE } } }];
  s.addTable([[hdr("Factor"), hdr("p-value"), hdr("Related?")], row("Contract", T.Contract, 0), row("Monthly charge", T["MonthlyCharges (Mann-Whitney)"], 1), row("Payment method", T.PaymentMethod, 2), row("Paperless billing", T.PaperlessBilling, 3), row("Senior citizen", T.SeniorCitizen, 4)], { x: 5.95, y: 1.4, w: 3.55, colW: [1.55, 0.9, 1.1], fontSize: 11, color: INK, border: { type: "solid", color: "D7DEE8", pt: 0.5 }, rowH: 0.4, valign: "middle", margin: [0, 0.06, 0, 0.06] }); }

// 7 model comparison
{ const s = content("Three models tie, so the simplest wins", "PR-AUC within noise: logistic regression chosen on simplicity and transparency.");
  const c = R.compare; s.addChart(pres.charts.BAR, [{ name: "PR-AUC", labels: c.map((m) => m.Model), values: c.map((m) => m.PR_AUC) }], { x: 0.5, y: 1.2, w: 5.6, h: 3.9, barDir: "col", chartColors: [NAVY, TEAL, AMBER], showLegend: false, dataLabelFormatCode: "0.000", valAxisMaxVal: 1.0, valAxisMinVal: 0.85, ...cb });
  card(s, 6.4, 1.3, 3.1, 3.6); s.addText("What we checked", { x: 6.55, y: 1.4, w: 2.8, h: 0.4, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(bullets(["5-fold CV repeated 3 times", "Differences are smaller than the fold-to-fold spread", "Tuned the regularisation (CV PR-AUC " + R.tuned_cv_pr_auc.toFixed(3) + ")", "Calibration tested: already well calibrated, so no calibrator", "Simple, fast, explainable"]), { x: 6.55, y: 1.85, w: 2.8, h: 3.0, fontSize: 12, color: INK, valign: "top", paraSpaceAfter: 5, margin: 0, isTextBox: true }); }

// 8 threshold
{ const s = content("Economics, not 0.5, sets the threshold", "Net benefit is flat across a wide range because scores are well separated; the analytic rule is principled and updates with the assumptions.");
  s.addImage({ path: FIG("08_threshold_economics.png"), x: 0.4, y: 1.15, w: 6.0, h: 6.0 * 4.3 / 9.5 * 0.97 }); card(s, 6.6, 1.2, 2.9, 3.7);
  s.addText(bullets([`Analytic break-even: ${pct(R.thr_analytic, 1)}`, `Empirical best on training data: ${pct(R.thr_empirical, 0)}`, "Net benefit is nearly flat from about 10% to 80%", "Rule changes automatically if save rate or offer cost change (one config file)"]), { x: 6.75, y: 1.35, w: 2.65, h: 3.4, fontSize: 12.5, color: INK, valign: "top", paraSpaceAfter: 6, margin: 0, isTextBox: true }); }

// 9 test results
{ const s = content("Locked test set: strong, but uncertain", "Only 11 churners in the test set; show the intervals.");
  const w = 2.05; stat(s, 0.5, 1.15, w, TM.roc_auc.toFixed(3), `ROC-AUC (95%: ${CI.roc_auc[0].toFixed(2)} to ${CI.roc_auc[1].toFixed(2)})`, TEAL); stat(s, 0.5 + (w + 0.2), 1.15, w, TM.pr_auc.toFixed(3), `PR-AUC (95%: ${CI.pr_auc[0].toFixed(2)} to ${CI.pr_auc[1].toFixed(2)})`, TEAL); stat(s, 0.5 + 2 * (w + 0.2), 1.15, w, pct(TM.recall), `recall: ${TM.TP} of ${TM.TP + TM.FN} churners caught`, NAVY); stat(s, 0.5 + 3 * (w + 0.2), 1.15, w, pct(TM.precision), `precision: ${TM.TP} of ${TM.TP + TM.FP} flagged are churners`, NAVY);
  s.addImage({ path: FIG("09_test_evaluation.png"), x: 0.5, y: 2.5, w: 7.0, h: 7.0 * 4.3 / 16 * 1.02 });
  s.addText(bullets(["Test set used once", "Wide intervals: 11 churners", "Encouraging, not conclusive"]), { x: 7.7, y: 2.7, w: 1.9, h: 2.2, fontSize: 12, color: INK, valign: "top", paraSpaceAfter: 6, margin: 0, isTextBox: true }); }

// 10 impact
{ const s = content("Targeted outreach pays; blanket outreach loses", "Pooled honest predictions for all 500 customers. Break-even save rate about " + pct(R.break_even_save_rate, 0) + ".");
  const lab = SENS.map((r) => pct(r.true_save_rate, 0)); s.addChart(pres.charts.LINE, [{ name: "Contact p >= 0.278", labels: lab, values: SENS.map((r) => Math.round(r.model_net_benefit)) }, { name: "Contact everyone", labels: lab, values: SENS.map((r) => Math.round(r.contact_all_net_benefit)) }],
    { x: 0.5, y: 1.2, w: 5.9, h: 3.9, chartColors: [TEAL, GREY], lineSize: 3, lineDataSymbolSize: 8, showLegend: true, legendPos: "b", valGridLine: { color: "E1E6EE", size: 0.5 }, catGridLine: { style: "none" }, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, showCatAxisTitle: true, catAxisTitle: "True save rate", catAxisTitleFontSize: 11, valAxisLabelFormatCode: "#,##0" });
  stat(s, 6.7, 1.3, 2.8, num(PO.net_benefit), `net benefit a year at 30% save rate (${PO.contacted} contacted, ${PO.churners_reached} of ${Q.n_churned} churners reached)`, TEAL, 1.5); stat(s, 6.7, 3.0, 2.8, pct(R.break_even_save_rate, 0), "break-even save rate: the number the pilot must beat", RED, 1.3); }

// 11 deployment
{ const s = content("Deployed as a working web application", "Walk through the architecture, then the endpoints and the live demo results.");
  s.addImage({ path: FIG("11_architecture.png"), x: 0.4, y: 1.1, w: 9.2, h: 9.2 * 4.4 / 15 * 0.96 });
  card(s, 0.5, 3.95, 9, 1.2); s.addText(bullets(["Web form with risk gauge, top drivers and recommended actions; CSV upload for a ranked weekly call list", "JSON API: /api/predict, /api/predict_batch, /api/score_csv, /health; invalid input rejected with HTTP 422 and clear messages", "Run with Flask and gunicorn; Dockerfile provided; median 22 ms per prediction"]), { x: 0.7, y: 4.0, w: 8.7, h: 1.1, fontSize: 11.5, color: INK, valign: "top", paraSpaceAfter: 3, margin: 0, isTextBox: true }); }

// 12 monitoring & quality
{ const s = content("Tested and monitored", "19 tests; PSI drift report; honest note on small-sample PSI noise.");
  card(s, 0.5, 1.2, 4.3, 3.75); s.addText("Quality gates", { x: 0.7, y: 1.3, w: 3.9, h: 0.4, fontSize: 17, bold: true, color: NAVY, fontFace: "Georgia", margin: 0, isTextBox: true });
  s.addText(bullets(["19 automated tests pass: data, features, economics, drift, scoring and every API endpoint", "Schema validation at load time and at the API", "One scoring code path shared by notebook, tests and API", "Model card with intended use and limits"]), { x: 0.7, y: 1.8, w: 3.9, h: 3.0, fontSize: 13, color: INK, valign: "top", paraSpaceAfter: 6, margin: 0, isTextBox: true });
  s.addImage({ path: FIG("12_drift_psi.png"), x: 5.0, y: 1.25, w: 4.5, h: 4.5 * 3.8 / 9 * 1.0 }); s.addText("Population Stability Index: simulated shift triggers ALERTs. Retrain quarterly or on an alert.", { x: 5.0, y: 3.55, w: 4.5, h: 1.2, fontSize: 12, color: INK, valign: "top", margin: 0, isTextBox: true }); }

// 13 recommendations
{ const s = content("Recommendations and roadmap", "Pilot first. Measure the save rate.");
  const recs = [["1", "Weekly scoring", "Give agents the flagged list with drivers and actions"], ["2", "12-week pilot", "20% control group; measure the real save rate"], ["3", "Focus on year one", "Onboarding, contract offers, bill review for month-to-month customers"], ["4", "Fix blind spots", "Review one-year-contract customers separately; fix TotalCharges"]];
  recs.forEach((r, i) => { const x = 0.5 + (i % 2) * 4.6, y = 1.2 + Math.floor(i / 2) * 1.5; card(s, x, y, 4.4, 1.3); s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: y + 0.15, w: 0.45, h: 0.45, fill: { color: TEAL }, line: { color: WHITE, width: 0 } }); s.addText(r[0], { x: x + 0.15, y: y + 0.15, w: 0.45, h: 0.45, fontSize: 15, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true }); s.addText(r[1], { x: x + 0.75, y: y + 0.15, w: 3.5, h: 0.45, fontSize: 15, bold: true, color: NAVY, valign: "middle", margin: 0, isTextBox: true }); s.addText(r[2], { x: x + 0.2, y: y + 0.7, w: 4.0, h: 0.55, fontSize: 12, color: INK, valign: "top", margin: 0, isTextBox: true }); });
  const ph = [["Mobilise", "Weeks 1-4"], ["Pilot", "Weeks 5-12"], ["Scale", "Weeks 13-24"], ["Review", "Quarterly"]]; ph.forEach((p, i) => { const x = 0.5 + i * 2.3; s.addShape(pres.shapes.RECTANGLE, { x, y: 4.3, w: 2.15, h: 0.8, fill: { color: [NAVY, TEAL, "5B7DB1", AMBER][i] }, line: { color: WHITE, width: 0 } }); s.addText([{ text: p[0], options: { bold: true, breakLine: true, fontSize: 14 } }, { text: p[1], options: { fontSize: 11 } }], { x, y: 4.3, w: 2.15, h: 0.8, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true }); }); }

// 14 limits
{ const s = content("Honest limits and next steps", "Say the limits plainly: it makes the strengths more credible.");
  card(s, 0.5, 1.2, 4.4, 3.75); s.addText("What to keep in mind", { x: 0.7, y: 1.3, w: 4.0, h: 0.4, fontSize: 17, bold: true, color: RED, fontFace: "Georgia", margin: 0, isTextBox: true });
  s.addText(bullets([`Only ${Q.n_churned} churners (11 in the test set)`, "Data looks synthetic: no churn after month 12", `Without tenure features, ROC-AUC falls to ${R.ablation.without_tenure_roc_auc.toFixed(2)}`, "Recall on one-year contracts is only 0.2", "Save rate and offer cost are assumptions", "Demo service has no authentication or HTTPS"]), { x: 0.7, y: 1.8, w: 4.0, h: 3.1, fontSize: 12.5, color: INK, valign: "top", paraSpaceAfter: 5, margin: 0, isTextBox: true });
  card(s, 5.1, 1.2, 4.4, 3.75, "E8F4F2"); s.addText("Next steps", { x: 5.3, y: 1.3, w: 4.0, h: 0.4, fontSize: 17, bold: true, color: TEAL, fontFace: "Georgia", margin: 0, isTextBox: true });
  s.addText(bullets(["Validate on real data with sign-up and exit dates", "Run the pilot; consider uplift modelling", "More data on contracted customers", "Add authentication, a scheduler and a container deployment", "Automate drift reports and retraining"]), { x: 5.3, y: 1.8, w: 4.0, h: 3.1, fontSize: 12.5, color: INK, valign: "top", paraSpaceAfter: 5, margin: 0, isTextBox: true }); }

(async () => { const out = path.join(ROOT, "presentation/business_presentation.pptx"); await pres.writeFile({ fileName: out }); if (applyTheme) await applyTheme(out, THEME); console.log("slides:", count, "->", out); })();
