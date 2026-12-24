# Resume content: 3-month data science journey

Copy what you need into your resume. Every number below comes from the project reports; keep the wording honest (most project data is small or simulated) because interviewers do ask.

## Header
**Gautam Kurpatwar** | Mumbai, Maharashtra | +91 8788258197 | gautamkur3210@gmail.com | linkedin.com/in/gautam-kurpatwar-98268138a | github.com/GK3210

## Summary (choose the version for the role)

**Data Analyst version**
Engineering graduate with hands-on Python, SQL, Excel and Power BI experience, plus five end-to-end analytics and machine-learning projects completed in a 3-month programme: churn analysis, regression, preprocessing pipelines, customer segmentation and a deployed prediction web app. Known for validating data before modelling, testing assumptions with cross-validation, and reporting limitations plainly alongside results.

**MIS Executive version**
Data-focused engineering graduate experienced in MIS reporting, Excel reporting and dashboards (Pivot Tables, XLOOKUP, INDEX-MATCH, SUMIFS, Power Query), SQL and Power BI, with added Python analytics skills. Builds clean, validated KPI reports and turns data into clear business recommendations, supported by five documented projects on GitHub.

## Skills
- **Reporting and BI:** MS Excel (Pivot Tables, XLOOKUP, INDEX-MATCH, SUMIFS, Power Query), Power BI, KPI and dashboard design
- **Data:** SQL, data cleaning and validation, data dictionaries, quality checks
- **Python:** pandas, NumPy, SciPy, statsmodels, scikit-learn, matplotlib, seaborn
- **Machine learning:** regression, classification, random forests, gradient boosting, clustering (K-Means, hierarchical, DBSCAN), cross-validation, hyperparameter tuning, calibration
- **Delivery:** Flask API and web interface, pytest, Git and GitHub, Jupyter, report and slide writing

## Projects (3-month programme)

**Customer Churn Risk Scorer: end-to-end data science project** | Python, scikit-learn, Flask, pytest
- Built and deployed a churn-risk web app (JSON API, single-customer form, CSV batch scoring) that returns a probability, a contact decision, top risk drivers and recommended actions in about 22 ms.
- Chose the contact threshold from retention economics (break-even probability 27.8%) after confirming the model's probabilities were calibrated; held-out ROC-AUC 0.99 on 500 customers.
- Added input validation, 19 automated tests, drift monitoring (PSI) and a model card; documented limitations including a small sample and weak recall on one-year contracts.

**Customer Churn and Retention: complete business analysis** | Python, SciPy, statsmodels
- Analysed 500 subscription customers; showed that all churn occurs in the first 12 months and that month-to-month contracts drive it (35 of 35 first-year month-to-month customers churned).
- Found that a billing field (TotalCharges) did not reconcile with tenure and monthly charge and excluded it; quantified churn at 10.6% of customers but 12.1% of monthly revenue.
- Delivered a 15-page technical report, 1-page executive summary, 14-slide deck and ROI scenarios.

**Customer Segmentation and Prediction** | K-Means, hierarchical, DBSCAN, Random Forest
- Compared three clustering algorithms, built four customer segments, and evaluated a tuned model per segment with nested cross-validation against a single global model.
- Found the global model matched or beat segment models (F1 0.84 vs 0.78) because each segment had only 10 to 18 churners; recommended using segments to tailor outreach channels instead.

**Churn Preprocessing and Feature-Engineering Pipeline** | scikit-learn Pipeline
- Built a leakage-safe pipeline comparing 5 encodings, 3 scalers and 12 engineered features; raised cross-validated ROC-AUC from 0.981 to 0.991.
- Showed that deleting engineered-feature outliers removes most churners (AUC fell to 0.87), so capped them instead.

**House Price Prediction** | NumPy, scikit-learn
- Implemented linear regression from scratch (normal equation and gradient descent) and verified it against scikit-learn; compared polynomial, tree and ensemble models with cross-validation.
- Diagnosed residual patterns and discovered that location acts as a price multiplier; degree-2 features raised R-squared from 0.94 to 1.00 (and flagged the data as synthetic).

## Experience (from your existing resume)
**Data Analyst Intern, Unified Mentor Pvt. Ltd.** | 20 Jan 2026 to 20 Apr 2026 (3 months). Add 2 to 3 bullets of your own tasks and results here.

## Certifications
- TATA Data Visualisation, Forage virtual job simulation (Jan 2025)
- Deloitte Data Analytics, Forage virtual job simulation (Feb 2025)

## Education
- Bachelor of Engineering, Dilkap Research Institute of Engineering and Management, CGPA 7.38
- HSC, Scholar's Jr. College (67%); SSC, Dada Saheb Dandekar Vidyalaya (71%)

## Tips for using this
- **ATS keywords for a Data Analyst role:** SQL, Python, pandas, Power BI, Excel, dashboards, KPI, data cleaning, statistical analysis, A/B testing (only if you can discuss it), scikit-learn.
- **ATS keywords for an MIS Executive role:** MIS reporting, Excel, Pivot Tables, XLOOKUP, Power Query, dashboards, KPI reporting, data validation, SQL, Power BI.
- Keep one page; put 2 or 3 of the five projects on the resume (match the role) and link the rest through GitHub.
- Do not remove the words "held-out" or "cross-validated" from metrics: they show you understand evaluation.
