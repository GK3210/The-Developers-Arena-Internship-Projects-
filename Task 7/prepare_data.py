"""
prepare_data.py
Builds business_data.csv from the original sales_data.csv.

The original sales file has NO marketing-spend column, but the project brief
requires analysing "marketing spend vs revenue". A Marketing_Spend column is
therefore SIMULATED here with a fixed random seed so the project is fully
reproducible:

    Marketing_Spend = 5,000 + 0.06 * Total_Sales + Normal(0, 6,000)   (floor 1,500)

IMPORTANT: this column is synthetic. Replace it with your real marketing
spend (one value per order/campaign) and re-run the notebook to get real
conclusions. All other columns are the original, unmodified sales data.
"""
import numpy as np
import pandas as pd

SEED = 42
sales = pd.read_csv("sales_data.csv")
rng = np.random.default_rng(SEED)

spend = 5000 + 0.06 * sales["Total_Sales"] + rng.normal(0, 6000, len(sales))
sales["Marketing_Spend"] = (np.maximum(spend, 1500) / 10).round() * 10   # round to nearest 10
sales["Marketing_Spend"] = sales["Marketing_Spend"].astype(int)

sales.to_csv("business_data.csv", index=False)
print(sales.head())
print("Saved business_data.csv", sales.shape)
