// Builds presentation/business_presentation.pptx from data/results.json and figures/
const pptxgen = require("pptxgenjs");
const fs = require("fs"), path = require("path");
let applyTheme = null;   // optional helper that writes theme colours into the file; the deck looks the same without it
try { ({ applyTheme } = require(process.env.APPLY_THEME || "/mnt/skills/public/pptx/scripts/apply_theme.js")); } catch (e) { console.log("applyTheme helper not found; skipping theme step"); }
const ROOT = path.resolve(__dirname, "..");
const R = JSON.parse(fs.readFileSync(path.join(ROOT, "data/results.json")));
const FIG = (n) => path.join(ROOT, "figures", n);
const pct = (x, d = 0) => (x * 100).toFixed(d) + "%";
const num = (x) => Math.round(x).toLocaleString("en-US");
const sc = Object.fromEntries(R.scenarios.map((s) => [s.Scenario.split(" ")[0], s]));

const NAVY = "1F3A5F", TEAL = "2A9D8F", RED = "E4572E", GREY = "8D99AE", LIGHT = "F1F4F8", INK = "22303F", WHITE = "FFFFFF", AMBER = "F4A261";
const THEME = { name: "Churn Capstone", headFontFace: "Georgia", bodyFontFace: "Calibri",
  colors: { dk1: INK, lt1: WHITE, dk2: NAVY, lt2: LIGHT, accent1: NAVY, accent2: TEAL, accent3: RED, accent4: AMBER, accent5: GREY, accent6: "5B7DB1", hlink: TEAL, folHlink: GREY } };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";   // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Customer Churn & Retention - Business Presentation"; pres.author = "Gautam Kurpatwar";

pres.defineSlideMaster({ title: "DARK", background: { color: NAVY }, objects: [
  { rect: { x: 0, y: 5.25, w: 10, h: 0.375, fill: { color: "172C49" } } } ] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: WHITE },
  objects: [ { rect: { x: 0, y: 5.3, w: 10, h: 0.325, fill: { color: LIGHT } } },
             { text: { text: "Customer Churn & Retention  |  Gautam Kurpatwar", options: { x: 0.5, y: 5.3, w: 6, h: 0.325, fontSize: 9, color: GREY, fontFace: "Calibri", margin: 0, valign: "middle" } } } ],
  slideNumber: { x: 9.0, y: 5.3, w: 0.6, h: 0.325, fontSize: 9, color: GREY, align: "right" } });

let slideNo = 0;
function content(title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT" }); slideNo++;
  s.addText(title, { x: 0.5, y: 0.28, w: 9, h: 0.75, fontFace: "Georgia", fontSize: 24, bold: true, color: NAVY, valign: "top", margin: 0, isTextBox: true, objectName: "Title" });
  if (notes) s.addNotes(notes); return s;
}
const card = (s, x, y, w, h, fill = LIGHT) => s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 } });
function stat(s, x, y, w, big, label, color = RED, h = 1.15) {
  card(s, x, y, w, h);
  s.addText(big, { x, y: y + 0.08, w, h: 0.62, fontSize: 32, bold: true, color, align: "center", fontFace: "Georgia", margin: 0, isTextBox: true });
  s.addText(label, { x: x + 0.1, y: y + 0.7, w: w - 0.2, h: h - 0.75, fontSize: 11, color: INK, align: "center", valign: "top", margin: 0, isTextBox: true });
}
const chartBase = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  catAxisLabelColor: INK, valAxisLabelColor: GREY, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: "E1E6EE", size: 0.5 }, catGridLine: { style: "none" },
  showValue: true, dataLabelFontSize: 11, dataLabelFontBold: true, dataLabelColor: INK, valAxisHidden: true };

// 1 ---------------- Title
{ const s = pres.addSlide({ masterName: "DARK" }); slideNo++;
  s.addShape(pres.shapes.OVAL, { x: 7.2, y: 0.7, w: 2.2, h: 2.2, fill: { color: TEAL }, line: { color: TEAL, width: 0 } });
  s.addText(pct(R.first_year_churn), { x: 7.2, y: 1.25, w: 2.2, h: 0.8, fontFace: "Georgia", fontSize: 40, bold: true, color: WHITE, align: "center", margin: 0, isTextBox: true });
  s.addText("first-year churn", { x: 7.2, y: 2.0, w: 2.2, h: 0.4, fontSize: 13, color: WHITE, align: "center", margin: 0, isTextBox: true });
  s.addText("Customer Churn & Retention", { x: 0.6, y: 1.0, w: 6.3, h: 1.5, fontFace: "Georgia", fontSize: 34, bold: true, color: WHITE, margin: 0, valign: "top", isTextBox: true });
  s.addText("Fix the first year: an end-to-end business analysis with recommendations and implementation plan", { x: 0.6, y: 2.75, w: 6.2, h: 0.9, fontSize: 16, color: "CADCFC", margin: 0, valign: "top", isTextBox: true });
  s.addText("Complete Business Analysis Project (Capstone)  |  Gautam Kurpatwar", { x: 0.6, y: 4.4, w: 8, h: 0.4, fontSize: 12, color: "CADCFC", margin: 0, isTextBox: true });
  s.addNotes("Open with the headline: nearly two in three customers who are in their first year leave. The rest of the talk shows how we know that, why it happens and what to do."); }

// 2 ---------------- Executive summary
{ const s = content("Executive summary: churn is a first-year problem", "Four numbers carry the story. 10.6% churn costs 12.1% of revenue because churners pay more. Everything happens in the first year, and the clearest trigger is a month-to-month contract.");
  const w = 2.05, g = 0.2, x0 = 0.5;
  stat(s, x0, 1.2, w, pct(R.churn_rate, 1), `overall churn (${R.n_churned} of ${R.n_customers} customers)`);
  stat(s, x0 + (w + g), 1.2, w, pct(R.mrr_lost_pct, 1), `of monthly revenue lost (${num(R.churned_mrr)} of ${num(R.total_mrr)})`);
  stat(s, x0 + 2 * (w + g), 1.2, w, pct(R.first_year_churn), "of first-year customers churn; 0% after month 12");
  stat(s, x0 + 3 * (w + g), 1.2, w, `${R.mtm_fy_churned}/${R.mtm_fy_n}`, "first-year month-to-month customers churned", RED);
  s.addText([
    { text: "Who: ", options: { bold: true, color: TEAL } }, { text: "new customers on month-to-month plans, especially with higher bills.", options: { breakLine: true } },
    { text: "Why it matters: ", options: { bold: true, color: TEAL } }, { text: "churners pay about 18 more per month than average, so revenue loss outpaces customer loss.", options: { breakLine: true } },
    { text: "What to do: ", options: { bold: true, color: TEAL } }, { text: "onboard better, move new customers to contracts, review bills early, score risk weekly.", options: { breakLine: true } },
    { text: "Payoff (illustrative): ", options: { bold: true, color: TEAL } }, { text: `a 30% churn cut protects about ${num(sc.Target["Annual revenue saved"])} a year for about ${num(sc.Target["Programme cost"])} of cost.` } ],
    { x: 0.5, y: 2.75, w: 9, h: 2.4, fontSize: 16, color: INK, valign: "top", paraSpaceAfter: 12, margin: 0, isTextBox: true }); }

// 3 ---------------- Problem & objectives
{ const s = content("The business problem and how we framed it", "We framed one question: who leaves, when, why, and what do we do. Success metrics were set before analysis.");
  const cols = [["1", "Business problem", "Customers are leaving, and leadership does not know who, when, or what it costs. Retention budget has no clear target."],
                ["2", "Objectives", "Quantify churn and revenue lost. Find real drivers. Build an early-warning score. Recommend actions with a plan and ROI."],
                ["3", "Success metrics", `Churn baseline ${pct(R.churn_rate, 1)}. Model AUC at least 0.80. Target: cut first-year churn by 25-30% within two quarters.`]];
  cols.forEach((c, i) => { const x = 0.5 + i * 3.1;
    card(s, x, 1.3, 2.85, 3.2);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: 1.5, w: 0.6, h: 0.6, fill: { color: i === 1 ? TEAL : (i === 0 ? RED : NAVY) }, line: { color: WHITE, width: 0 } });
    s.addText(c[0], { x: x + 0.2, y: 1.5, w: 0.6, h: 0.6, fontSize: 20, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(c[1], { x: x + 0.2, y: 2.25, w: 2.45, h: 0.4, fontSize: 17, bold: true, color: NAVY, fontFace: "Georgia", margin: 0, isTextBox: true });
    s.addText(c[2], { x: x + 0.2, y: 2.75, w: 2.45, h: 1.6, fontSize: 14, color: INK, valign: "top", margin: 0, isTextBox: true }); }); }

// 4 ---------------- Data & quality
{ const s = content("Data: 500 customers, clean except one field", "The file is complete and valid, but TotalCharges does not reconcile with tenure times monthly bill, so it was excluded from modelling.");
  card(s, 0.5, 1.2, 3.6, 3.75);
  s.addText("Quality audit", { x: 0.7, y: 1.3, w: 3.2, h: 0.35, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText([
    { text: "500 rows, 9 raw fields", options: { bullet: true, breakLine: true } }, { text: "0 missing values", options: { bullet: true, breakLine: true } },
    { text: "0 duplicate customers", options: { bullet: true, breakLine: true } }, { text: "0 outliers (IQR rule)", options: { bullet: true, breakLine: true } },
    { text: `TotalCharges reconciles for only ${pct(R.dq_within10, 1)} of rows: excluded from models`, options: { bullet: true, bold: true, color: RED, breakLine: true } },
    { text: "Added: tenure band, new-customer flag, charge band, revenue-at-risk", options: { bullet: true } } ],
    { x: 0.7, y: 1.7, w: 3.25, h: 3.1, fontSize: 12.5, color: INK, valign: "top", paraSpaceAfter: 5, margin: 0, isTextBox: true });
  s.addImage({ path: FIG("fig01_data_quality_totalcharges.png"), x: 4.3, y: 1.55, w: 5.2, h: 5.2 * 422 / 1192 });
  s.addText("Recorded total charges (y) vs tenure x monthly charge (x): points should follow the dashed line.", { x: 4.3, y: 3.5, w: 5.2, h: 0.5, fontSize: 11, italic: true, color: GREY, margin: 0, isTextBox: true }); }

// 5 ---------------- First year
{ const s = content("Every churner left in the first year", "Zero of 416 customers beyond month 12 churned. The longest-tenured churner left at month 11. Churn is spread over months 1 to 11, so the whole first year needs attention.");
  s.addChart(pres.charts.BAR, [{ name: "Churn rate", labels: ["0-12 months", "13-24", "25-48", "49-72"], values: [0.631, 0, 0, 0] }],
    { x: 0.5, y: 1.2, w: 5.6, h: 3.9, barDir: "col", chartColors: [RED], showLegend: false, dataLabelFormatCode: "0%", valAxisMaxVal: 0.8, valAxisMinVal: 0, ...chartBase, catAxisLabelFontSize: 12 });
  stat(s, 6.4, 1.3, 3.1, pct(R.first_year_churn), `first-year churn (${R.first_year_n} customers, 95% CI ${pct(R.first_year_ci[0])} to ${pct(R.first_year_ci[1])})`);
  stat(s, 6.4, 2.65, 3.1, "0 of 416", "customers past month 12 who churned", TEAL);
  s.addText("Average churner left at month 6; retained customers average 40 months.", { x: 6.4, y: 4.0, w: 3.1, h: 0.9, fontSize: 13, color: INK, valign: "top", margin: 0, isTextBox: true }); }

// 6 ---------------- Contract
{ const s = content("Month-to-month contracts are the trigger", `Among first-year customers all ${R.mtm_fy_n} month-to-month customers churned, versus ${pct(R.contracted_fy_rate)} on contracts. The association remains after controlling for tenure (p < 0.001).`);
  s.addChart(pres.charts.BAR, [
    { name: "All customers", labels: ["Month-to-month", "One year", "Two year"], values: [0.206, 0.043, 0.069] },
    { name: "First-year customers only", labels: ["Month-to-month", "One year", "Two year"], values: [1.0, 0.308, 0.435] }],
    { x: 0.5, y: 1.2, w: 6.2, h: 3.9, barDir: "col", barGrouping: "clustered", chartColors: [GREY, RED], showLegend: true, legendPos: "b", dataLabelFormatCode: "0%", valAxisMaxVal: 1.15, valAxisMinVal: 0, ...chartBase });
  stat(s, 7.0, 1.3, 2.5, "100%", `of ${R.mtm_fy_n} first-year month-to-month customers churned`);
  stat(s, 7.0, 2.65, 2.5, `${(R.mtm_fy_rate / R.contracted_fy_rate).toFixed(1)}x`, "risk vs first-year customers on contracts", NAVY);
  s.addText("Chi-square p < 0.001, Cramer's V = 0.24", { x: 7.0, y: 4.0, w: 2.5, h: 0.6, fontSize: 12, color: GREY, margin: 0, valign: "top", isTextBox: true }); }

// 7 ---------------- Price
{ const s = content("Higher bills, higher risk", "Churners pay about 18 more a month; the difference is significant (Mann-Whitney p = 0.018). Churn rises from 6% in the lowest-price quartile to 12-14% in the top half.");
  s.addChart(pres.charts.BAR, [{ name: "Churn rate", labels: ["Lowest quartile", "Mid-low", "Mid-high", "Highest quartile"], values: [0.063, 0.095, 0.144, 0.122] }],
    { x: 0.5, y: 1.2, w: 5.6, h: 3.9, barDir: "col", chartColors: [NAVY], showLegend: false, dataLabelFormatCode: "0.0%", valAxisMaxVal: 0.2, valAxisMinVal: 0, ...chartBase });
  stat(s, 6.4, 1.3, 1.5, "129.8", "avg monthly bill: churned", RED, 1.3);
  stat(s, 8.0, 1.3, 1.5, "111.7", "avg monthly bill: retained", TEAL, 1.3);
  s.addText("Churn rate by monthly-charge quartile. The pattern is positive but not perfectly steady, so price is a contributing factor, not the main one.", { x: 6.4, y: 2.85, w: 3.1, h: 1.6, fontSize: 13, color: INK, valign: "top", margin: 0, isTextBox: true }); }

// 8 ---------------- Non-drivers
{ const s = content("What does not matter: three popular targets", "Payment method, paperless billing and senior status show no significant link to churn, so retention spend should not be aimed at them.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: 12, align: "left" } });
  const rows = [[hdr("Variable"), hdr("Test"), hdr("p-value"), hdr("Effect size"), hdr("Verdict")]];
  R.tests.forEach((t, i) => { const sig = t["Significant (a=0.05)"] === "YES"; const fill = { color: i % 2 ? LIGHT : WHITE };
    rows.push([{ text: t.Variable, options: { fill, bold: true } }, { text: t.Test, options: { fill } }, { text: t.p_value, options: { fill } }, { text: String(t.Effect_size), options: { fill } },
               { text: sig ? "Significant" : "Not significant", options: { fill, bold: true, color: sig ? TEAL : RED } }]); });
  s.addTable(rows, { x: 0.5, y: 1.25, w: 9, colW: [2.3, 1.9, 1.6, 1.5, 1.7], fontSize: 12, color: INK, border: { type: "solid", color: "D7DEE8", pt: 0.5 }, rowH: 0.42, valign: "middle", margin: [0, 0.08, 0, 0.08] });
  s.addText("Tenure and contract type drive churn. Monthly charges matter modestly. Payment method, paperless billing and senior status do not.", { x: 0.5, y: 4.4, w: 9, h: 0.7, fontSize: 14, bold: true, color: NAVY, margin: 0, valign: "top", isTextBox: true }); }

// 9 ---------------- Risk pocket
{ const s = content("Where the risk concentrates among new customers", "Every month-to-month customer churned. For contracted first-year customers the bill decides: 0 of 20 churned at 100 or less, 18 of 29 above 100.");
  s.addImage({ path: FIG("fig07_heatmap_first_year.png"), x: 0.5, y: 1.25, w: 5.3, h: 5.3 * 378 / 845 });
  card(s, 6.1, 1.25, 3.4, 3.3);
  s.addText("A two-line rule for the retention team", { x: 6.3, y: 1.35, w: 3.0, h: 0.6, fontSize: 15, bold: true, color: NAVY, fontFace: "Georgia", margin: 0, isTextBox: true });
  s.addText([
    { text: "A new customer is at risk if:", options: { breakLine: true, bold: true } },
    { text: "they are on a month-to-month plan, or", options: { bullet: true, breakLine: true } },
    { text: "their bill is above 100.", options: { bullet: true, breakLine: true } },
    { text: "In this sample: 0 of 20 contracted customers with bills of 100 or less churned.", options: { color: TEAL, bold: true } } ],
    { x: 6.3, y: 2.0, w: 3.0, h: 2.8, fontSize: 13.5, color: INK, valign: "top", paraSpaceAfter: 7, margin: 0, isTextBox: true }); }

// 10 ---------------- Model
{ const s = content("An early-warning score catches the churners", "Logistic regression and a depth-3 tree both reach AUC around 0.99 on hold-out data. Treat that with caution: tenure alone almost separates the classes, and the test set holds only 13 churners.");
  s.addImage({ path: FIG("fig10_model_performance.png"), x: 0.4, y: 1.2, w: 9.2, h: 9.2 * 488 / 1755 });
  stat(s, 0.5, 4.0, 2.0, R.lr_test_auc.toFixed(2), "hold-out ROC-AUC", TEAL, 1.15);
  stat(s, 2.65, 4.0, 2.0, pct(R.lr_recall), "of churners caught (recall)", TEAL, 1.15);
  stat(s, 4.8, 4.0, 2.0, pct(R.lr_precision), "precision: some false alarms", AMBER, 1.15);
  s.addText("Caution: tenure nearly separates churners, and the test set has 13 churners. Validate on live data before relying on it.", { x: 7.0, y: 4.0, w: 2.5, h: 1.15, fontSize: 11.5, color: INK, italic: true, valign: "middle", margin: 0, isTextBox: true }); }

// 11 ---------------- Segments
{ const s = content("Three segments, three actions", "Segment A is only 7% of customers but 61% of the revenue lost. Segment B is mixed and responds to bill review. Segment C needs no churn spend.");
  const seg = R.segments;
  s.addChart(pres.charts.BAR, [{ name: "Churn rate", labels: ["A: New + month-to-month", "B: New + 1/2-yr contract", "C: Established 13+ months"], values: seg.map((x) => x.churn_rate) }],
    { x: 0.5, y: 1.2, w: 5.0, h: 3.9, barDir: "col", chartColors: [RED], showLegend: false, dataLabelFormatCode: "0%", valAxisMaxVal: 1.2, valAxisMinVal: 0, ...chartBase, catAxisLabelFontSize: 10 });
  const rowsY = [1.3, 2.6, 3.9]; const info = [
    [RED, "A: 35 customers, 100% churn", "Convert to 1-year contract; day-7 call; priority outreach."],
    [AMBER, "B: 49 customers, 37% churn", "Month-2 bill-fit review; focus on bills above 100."],
    [TEAL, "C: 416 customers, 0% churn", "No churn spend; protect with normal service."] ];
  info.forEach((r, i) => { card(s, 5.7, rowsY[i], 3.8, 1.15);
    s.addShape(pres.shapes.RECTANGLE, { x: 5.7, y: rowsY[i], w: 0.12, h: 1.15, fill: { color: r[0] }, line: { color: r[0], width: 0 } });
    s.addText(r[1], { x: 5.95, y: rowsY[i] + 0.1, w: 3.45, h: 0.35, fontSize: 13, bold: true, color: NAVY, margin: 0, isTextBox: true });
    s.addText(r[2], { x: 5.95, y: rowsY[i] + 0.48, w: 3.45, h: 0.6, fontSize: 11.5, color: INK, valign: "top", margin: 0, isTextBox: true }); }); }

// 12 ---------------- Recommendations
{ const s = content("Six recommendations", "Priorities 1 to 4 drive the impact. Recommendation 5 says what not to spend on. Recommendation 6 is data hygiene.");
  const recs = [["1", "Onboarding programme", "Day-7 call; check-ins at months 1, 3, 6, 9", "Customer Success"], ["2", "Contract conversion", "Move new month-to-month to 1-year with an incentive", "Sales / Pricing"],
    ["3", "Early bill-fit review", "Month-2 review for new customers on high plans", "Pricing / Support"], ["4", "Weekly risk score", "High-risk list to retention agents", "Data / MIS"],
    ["5", "Skip the non-drivers", "No campaigns by payment method, paperless or senior", "Marketing"], ["6", "Fix billing data", "Repair TotalCharges feed; add validation", "Billing / IT"]];
  recs.forEach((r, i) => { const col = i % 3, row = Math.floor(i / 3); const x = 0.5 + col * 3.1, y = 1.2 + row * 1.95;
    card(s, x, y, 2.9, 1.75);
    s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: y + 0.15, w: 0.45, h: 0.45, fill: { color: i === 4 ? GREY : TEAL }, line: { color: WHITE, width: 0 } });
    s.addText(r[0], { x: x + 0.15, y: y + 0.15, w: 0.45, h: 0.45, fontSize: 15, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(r[1], { x: x + 0.72, y: y + 0.15, w: 2.1, h: 0.45, fontSize: 14, bold: true, color: NAVY, valign: "middle", margin: 0, isTextBox: true });
    s.addText(r[2], { x: x + 0.15, y: y + 0.72, w: 2.6, h: 0.6, fontSize: 11.5, color: INK, valign: "top", margin: 0, isTextBox: true });
    s.addText("Owner: " + r[3], { x: x + 0.15, y: y + 1.35, w: 2.6, h: 0.3, fontSize: 10.5, color: GREY, italic: true, margin: 0, isTextBox: true }); }); }

// 13 ---------------- Roadmap
{ const s = content("Implementation roadmap: pilot first, then scale", "A 20% control group in the pilot replaces assumptions with measured results before full roll-out.");
  const ph = [["Mobilise", "Weeks 1-4", ["Name an owner", "Approve incentive budget", "Fix TotalCharges feed", "Start weekly risk score"], NAVY],
              ["Pilot", "Weeks 5-12", ["Launch onboarding + contract offer", "Hold out 20% as control", "Weekly risk list to agents"], TEAL],
              ["Scale", "Weeks 13-24", ["Roll out what worked", "Tune incentive and bill rules", "Retrain the model"], "5B7DB1"],
              ["Optimise", "Month 7+", ["Quarterly model review", "Test new levers", "Extend beyond year 1 if needed"], AMBER]];
  s.addShape(pres.shapes.LINE, { x: 0.8, y: 1.55, w: 8.4, h: 0, line: { color: GREY, width: 2 } });
  ph.forEach((p, i) => { const x = 0.5 + i * 2.35;
    s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 1.3, w: 0.5, h: 0.5, fill: { color: p[3] }, line: { color: WHITE, width: 2 } });
    s.addText(String(i + 1), { x: x + 0.25, y: 1.3, w: 0.5, h: 0.5, fontSize: 14, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(p[0], { x, y: 1.95, w: 2.2, h: 0.4, fontSize: 16, bold: true, color: NAVY, fontFace: "Georgia", margin: 0, isTextBox: true });
    s.addText(p[1], { x, y: 2.35, w: 2.2, h: 0.3, fontSize: 12, color: GREY, margin: 0, isTextBox: true });
    s.addText(p[2].map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < p[2].length - 1 } })), { x, y: 2.75, w: 2.2, h: 1.6, fontSize: 12, color: INK, valign: "top", paraSpaceAfter: 4, margin: 0, isTextBox: true }); });
  card(s, 0.5, 4.4, 9, 0.7);
  s.addText("KPIs: first-year churn, month-to-month share of new customers, contract conversion rate, revenue lost to churn, model recall (reviewed monthly / quarterly)", { x: 0.7, y: 4.4, w: 8.6, h: 0.7, fontSize: 12.5, color: NAVY, bold: true, valign: "middle", margin: 0, isTextBox: true }); }

// 14 ---------------- Impact
{ const s = content("Expected impact: about 1.1x return at a 30% cut", "These are planning estimates under stated assumptions: a one-month bill credit for each first-year customer, 25 per customer for outreach, and 12 months of revenue per retained customer. A pilot with a control group will replace them with measured results.");
  s.addChart(pres.charts.BAR, [{ name: "Annual revenue saved", labels: ["Conservative (-15%)", "Target (-30%)", "Stretch (-45%)"], values: R.scenarios.map((x) => Math.round(x["Annual revenue saved"])) },
                               { name: "Programme cost", labels: ["Conservative (-15%)", "Target (-30%)", "Stretch (-45%)"], values: R.scenarios.map((x) => Math.round(x["Programme cost"])) }],
    { x: 0.5, y: 1.2, w: 5.7, h: 3.9, barDir: "col", barGrouping: "clustered", chartColors: [TEAL, GREY], showLegend: true, legendPos: "b", dataLabelFormatCode: "#,##0", valAxisMinVal: 0, ...chartBase });
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: 11 } });
  const rows = [[hdr("Scenario"), hdr("Net benefit"), hdr("ROI")]].concat(R.scenarios.map((x, i) => { const fill = { color: i % 2 ? LIGHT : WHITE };
    return [{ text: x.Scenario.split(" (")[0], options: { fill } }, { text: num(x["Net benefit"]), options: { fill } }, { text: x.ROI.toFixed(2) + "x", options: { fill, bold: true, color: x.ROI > 0.5 ? TEAL : RED } }]; }));
  s.addTable(rows, { x: 6.4, y: 1.3, w: 3.1, colW: [1.3, 1.1, 0.7], fontSize: 11, color: INK, border: { type: "solid", color: "D7DEE8", pt: 0.5 }, rowH: 0.38, valign: "middle", margin: [0, 0.08, 0, 0.08] });
  s.addText("Caveats: one 500-customer snapshot, 53 churners, illustrative costs. Validate with finance and with a pilot control group.", { x: 6.4, y: 3.2, w: 3.1, h: 1.5, fontSize: 12, italic: true, color: INK, valign: "top", margin: 0, isTextBox: true }); }

(async () => {
  const out = path.join(ROOT, "presentation/business_presentation.pptx");
  await pres.writeFile({ fileName: out });
  if (applyTheme) await applyTheme(out, THEME);
  console.log("slides:", slideNo, "->", out);
})();
