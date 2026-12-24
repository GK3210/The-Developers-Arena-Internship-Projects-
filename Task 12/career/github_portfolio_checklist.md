# GitHub portfolio checklist

## Repository setup (from this project's zip)
```bash
cd comprehensive_data_science_project
git init
git add .
git commit -m "Customer churn risk scorer: end-to-end data science project"
git branch -M main
git remote add origin https://github.com/GK3210/customer-churn-risk-scorer.git
git push -u origin main
```
(Create the empty repository on GitHub first. Use a clear name such as `customer-churn-risk-scorer`.)

## Every repository
- [ ] README with: problem, key results, how to run, structure, limitations, author link
- [ ] One image near the top (a chart or a screenshot of the web app)
- [ ] `requirements.txt` that installs cleanly in a fresh environment
- [ ] No secrets, personal data or very large files; keep `.gitignore`
- [ ] Executed notebooks (outputs visible) so recruiters can read results without running code
- [ ] Add a licence if you want others to reuse the code (MIT is common)
- [ ] Short repository description and topics (python, machine-learning, churn, flask)

## Profile
- [ ] Pin your best 4 to 6 repositories: churn risk scorer, churn business analysis, segmentation, preprocessing pipeline, house prices, plus one SQL or Power BI project
- [ ] A profile README: who you are, what you are looking for, links to the pinned work
- [ ] Commit regularly; small clear commit messages

## What recruiters look for
Clear problem framing, clean code structure, evidence of testing, honest evaluation, readable documentation, and a link between analysis and a business decision. Mention limitations: it signals maturity.

## Before you share
Run the tests and the notebook from a fresh clone; check every link in the README; confirm that numbers in the README match the report.
