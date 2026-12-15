#!/usr/bin/env bash
# Re-runs the full analysis and regenerates reports. Usage: bash run_all.sh
set -e
cd "$(dirname "$0")"
python3 src/build_notebooks.py                     # (optional) regenerate notebooks from source cells
for nb in notebooks/1_data_cleaning notebooks/2_eda notebooks/3_analysis; do
  (cd notebooks && jupyter nbconvert --to notebook --execute --inplace "$(basename $nb).ipynb")
done
jupyter nbconvert --to notebook --execute --inplace capstone_analysis.ipynb
python3 src/build_reports.py                       # reports/executive_summary.pdf, reports/technical_report.pdf
# Presentation (needs Node.js + pptxgenjs): node src/build_presentation.js
