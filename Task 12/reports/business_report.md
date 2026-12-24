# Business Report: Customer Churn Risk Scorer

**Author:** Gautam Kurpatwar | Full 15-page report: `reports/project_report.pdf` | Slides: `presentation/business_presentation.pptx`

## Executive summary

About one customer in nine churns, and leavers pay more than average (about 12% of monthly revenue lost). This project delivers a churn-risk scorer, a break-even rule for who to contact, and a web application that retention agents can use.

- **Churn is a first-year problem:** all 53 churners have tenure of 11 months or less (64% first-year churn, none afterwards). Month-to-month contracts are the strongest risk factor.
- **Model (logistic regression, well calibrated):** test ROC-AUC 0.994 (95% interval 0.98 to 1.00), PR-AUC 0.952; recall 82%, precision 90%. Only 11 test churners, so uncertainty is real.
- **Decision rule:** contact a customer when churn probability exceeds **0.278** (= 1 / (30% save rate x 12 months)).
- **Value:** on all 500 customers (honest out-of-sample scores), contacting the 58 flagged customers reaches 45 of 53 churners and earns about **13,489** a year (ROI 1.8x); contacting everyone loses about 32,057. Break-even save rate: about 11% (assumed: 30%).
- **Blind spot:** recall on one-year contracts is only 0.2.
- **Caveat:** data appears synthetic with only 53 churners; confirm on real data.

## Recommendations

1. Score all customers weekly; give agents the flagged list, risk drivers and suggested actions.
2. Pilot for 12 weeks with a 20% control group to measure the true save rate.
3. Focus actions on first-year, month-to-month customers (onboarding calls, contract offers, bill review).
4. Review one-year-contract customers separately; collect more data on them.
5. Fix the TotalCharges feed; add usage and support data.
6. Monitor drift monthly (PSI); retrain quarterly.

## Roadmap

| Phase | Timing | Activities |
|---|---|---|
| Mobilise | Weeks 1-4 | Deploy service, weekly scoring, KPIs, incentive budget |
| Pilot | Weeks 5-12 | Contact flagged customers; 20% control group; measure save rate |
| Scale | Weeks 13-24 | Roll out; tune threshold and incentive; retrain |
| Review | Quarterly | Drift, calibration, subgroup review |

## Assumptions to validate

Save rate 30%; offer cost 1 month of bill; 12 months of revenue kept. All in `src/config.py`.
