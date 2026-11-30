# Interactive Sales Dashboard

Week 6 project – **Data Visualization with Seaborn & Plotly**.
A multi-chart dashboard showing sales trends, customer segmentation and product performance.

## Project structure

| File / folder | Description |
|---|---|
| `dashboard.ipynb` | Notebook, Day 1 – Day 7 (Seaborn basics → statistical plots → heatmaps → subplot grids → Plotly → integration → polish) |
| `dashboard.py` | Reusable script that builds every chart, the interactive HTML dashboard, the PDF report and the demo GIF |
| `sales_data.csv` | Input data (100 orders, 1 Jan – 9 Apr 2024) |
| `visualizations/` | Seaborn PNG charts (`01`–`06`), PDF report, and (after running with Plotly) `dashboard.html` + `interactive_*.html` |
| `dashboard_demo.gif` | Animated preview of the dashboard |
| `requirements.txt` | Dependencies |

## How to run

```bash
pip install -r requirements.txt
python dashboard.py                 # builds everything into ./visualizations
jupyter notebook dashboard.ipynb    # or step through the notebook
```

Options: `--no-plotly`, `--no-gif`, `--no-pdf`, `--data path/to/sales_data.csv`.
Open `visualizations/dashboard.html` in a browser for the interactive dashboard.

## Charts (10+ types)

**Seaborn / Matplotlib:** bar, line, scatter, box + strip, violin, correlation heatmap, custom heatmap, histogram + KDE, pair plot, donut.
**Plotly (interactive):** KPI indicators, line with range slider + range buttons, bar with region dropdown, animated bar (press Play), treemap drill-down, sunburst (customer tiers), bubble chart, box plot with hover points, multi-panel dashboard.

## Design

- One palette (navy `#1F3A5F`, teal `#2A9D8F`, amber `#E9C46A`, orange `#F4A261`, coral `#E76F51`); each product/region keeps its colour in every chart.
- Branded header with KPI cards, consistent fonts and a footer in the static dashboard, the HTML page and the PDF report.

## Key findings

- Revenue **$12,365,048** from 100 orders; average order **$123,650**; Laptop is the top product (31.5%), North the top region.
- Order value depends on both quantity (r = 0.69) and price (r = 0.65); the two are uncorrelated.
- Order values differ significantly by region (Kruskal-Wallis p = 0.03; West is lowest) but not by product (p = 0.11).
- Gold + Platinum customers (20% of buyers) bring about 47% of revenue.

## Notes

- Each customer has one order, so segmentation uses order-value tiers (Bronze/Silver/Gold/Platinum) instead of RFM.
- April is a partial month (9 days). Currency is not stated and is shown as `$`.
- `dashboard_demo.gif` is an animated preview rendered with Matplotlib; replace it with a screen recording of `dashboard.html` if you want to show the hover/dropdown interaction.
