# Interview preparation

Answers are short, truthful models. Replace examples with your own experience where asked, and never claim results you cannot explain.

## A. Project questions (the most likely)

**1. Walk me through your best project.**
Use the 60-second pitch: business problem (who should retention contact), data validation (TotalCharges was unreliable), key finding (all churn is in the first year), model choice (three models tied, so I used logistic regression), calibration check, threshold from economics (contact if p > 1 / (save rate x 12) = 27.8%), deployment (Flask API and web form), and honest limits (53 churners, probably synthetic data, save rate is an assumption, so pilot first).

**2. Your AUC is 0.99. Isn't that too good?**
Yes, it deserves suspicion, and I checked. Tenure nearly separates churners: every churner has tenure of 11 months or less. Without tenure-based features, ROC-AUC dropped to about 0.74. The data also looks synthetic (independent columns, no churn after month 12). So I treat the score as proof the method works, report confidence intervals (wide: only 11 test churners), and would re-validate on real data.

**3. Why did you pick logistic regression over a random forest?**
Cross-validated PR-AUC was tied (0.951 vs 0.951); differences were smaller than the fold-to-fold spread. When models tie I prefer the simpler one: faster, easier to explain to a retention team, and already well calibrated.

**4. What is calibration and why did it matter?**
A calibrated model's "30% risk" really means about 3 in 10 such customers churn. I used probabilities in an expected-value formula, so miscalibrated probabilities would give wrong money decisions. I tested raw, Platt-scaled and isotonic versions on out-of-fold predictions; raw was already fine.

**5. Why not use the default 0.5 threshold?**
0.5 ignores costs. Contacting a customer is worth it when p x save rate x 12 x bill > 1 x bill; the bill cancels, so p > 0.278. In my data the net benefit curve was flat over a wide range, so the choice mattered less than the principle.

**6. How did you avoid data leakage?**
One split made once; test set locked until the end; feature engineering is stateless; scalers and encoders live inside a pipeline fitted per fold; hyperparameters tuned inside cross-validation (nested cross-validation in the segmentation project); threshold chosen from training out-of-fold predictions, not the test set.

**7. Your segment models did not beat the global model. What does that tell you?**
Each segment had only 10 to 18 churners, so each model learned from very little, and churn worked the same way in every segment (tenure first). Segment-specific models pay off only when segments behave differently and each has enough events. I recommended one global model for scoring and segments for choosing the outreach channel.

**8. What is the biggest weakness of your work?**
Small, probably synthetic data; assumption-based economics; and weak recall (0.2) on one-year contracts, which I found through subgroup analysis and flagged instead of hiding behind overall recall.

**9. How would you deploy and monitor it in a company?**
Containerise the Flask service behind a gateway with authentication; weekly scheduled scoring; log scores; monthly PSI drift report; compare predicted and realised churn for customers scored three months earlier; retrain quarterly or on an alert; keep a control group to measure the real save rate.

**10. How would you explain the model to a non-technical manager?**
"It ranks customers by how likely they are to leave. For each person it shows the main reasons, for example 'new customer on a month-to-month plan'. We contact those above a break-even risk, and a pilot with a control group will tell us if the offers really work."

## B. Machine-learning concepts
**11. Bias-variance trade-off:** simple models underfit (high bias); flexible models overfit (high variance). In the house-price project, degree-4 polynomials with 494 features and 240 rows overfit while degree 2 fit exactly.
**12. Overfitting: how to detect and prevent?** Large gap between training and cross-validated scores; prevent with simpler models, regularisation, more data, shallower trees, early stopping, cross-validation.
**13. Precision vs recall for churn?** Recall catches churners; precision avoids wasted offers. Choose by the cost ratio; here a missed churner costs more than an unneeded call, so favour recall.
**14. Why PR-AUC for rare events?** ROC-AUC can look good when negatives dominate; PR-AUC focuses on the positive class and its precision.
**15. Class imbalance options?** Class weights, resampling, threshold choice, appropriate metrics. I avoided class weights when I needed honest probabilities.
**16. K-Means limits?** Needs k, assumes round similar-sized clusters, sensitive to scaling and to categorical dummies (my silhouette was only 0.34 and ARI stability checks mattered).
**17. How do random forests work?** Many trees on bootstrap samples with random feature subsets; averaging reduces variance.
**18. What is cross-validation?** Rotate which fold is held out to estimate performance without wasting data; nested CV keeps tuning from leaking into the estimate.
**19. Standardisation vs normalisation?** (x - mean) / std vs (x - min) / (max - min); scaling matters for KNN, SVM and regularised models, not for trees.
**20. One-hot vs ordinal encoding?** One-hot for unordered categories; ordinal only when order and equal spacing are plausible. In my data one-hot beat ordinal for contract type.

## C. Statistics
**21. p-value in one sentence:** the probability of seeing a result at least this extreme if there were no real effect.
**22. When use chi-square vs t-test / Mann-Whitney?** Chi-square for two categorical variables; t-test for means of roughly normal data; Mann-Whitney when data is skewed.
**23. Confidence interval for a small sample?** Bootstrap or Wilson intervals; my test AUC interval was wide because there were only 11 churners.

## D. SQL, Excel and MIS (important for MIS and analyst roles)
**24. VLOOKUP vs INDEX-MATCH vs XLOOKUP?** VLOOKUP looks only right and breaks when columns move; INDEX-MATCH looks any direction; XLOOKUP is simpler, defaults to exact match and can return a custom "not found".
**25. Pivot tables: when and why?** Fast summaries by category without formulas; refresh when data changes; use slicers for dashboards.
**26. SQL join types:** INNER (matching rows), LEFT (all left plus matches), RIGHT, FULL; example: `SELECT c.id, SUM(o.amount) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id GROUP BY c.id;`
**27. Window function example:** `SELECT *, ROW_NUMBER() OVER (PARTITION BY region ORDER BY sales DESC) AS rank_in_region FROM sales;`
**28. How do you check a report's numbers before sharing?** Reconcile totals to source, spot-check rows, validate ranges and duplicates (as in my data-validation step), compare with the previous period.
**29. What makes a good KPI dashboard?** A few decision-linked KPIs, consistent definitions, trend and target comparison, filters, and a data-refresh note.
**30. What is MIS reporting?** Regular, accurate reports that give management the numbers they need to monitor operations and decide.

## E. Behavioural (use STAR: Situation, Task, Action, Result)
- **A time you found an error in your own work.** Template: [Situation: the analysis or report you were finishing] -> [Task: it had to be correct before sharing] -> [Action: you re-checked written claims against the numbers and found one that did not match] -> [Result: you corrected it, told the reader, and now check every claim against the output]. Use a real example of your own; interviewers value honesty about the correction more than a perfect record.
- **A time a result surprised you.** The ordinal encoding lost to one-hot because churn is not monotone in contract length; I changed the pipeline.
- **How do you handle a tight deadline?** Prioritise the decision the report must support; deliver a correct simple version first; list what was left out.
- **Why this role?** Tie to MIS reporting and analysis: clear, reliable numbers that managers use.

## F. Questions to ask the interviewer
What decisions will this role's reports support? Which tools and data sources does the team use? How is data quality handled? What does success look like after 3 and 6 months? How do analysts present to stakeholders?

## G. Practice plan (7 days)
Day 1-2: pitch and projects aloud (record yourself). Day 3: SQL joins, aggregates, window functions on a practice database. Day 4: Excel (lookups, pivots, Power Query). Day 5: statistics and ML concepts above. Day 6: mock interview with a friend. Day 7: review weak areas and prepare your questions.
