"""Project-wide constants: paths, random seed and the retention-economics assumptions."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
RAW_CHURN = ROOT / "data" / "raw" / "customer_churn.csv"
MODEL_PATH = ROOT / "deployment" / "model" / "churn_model.joblib"
MODEL_CARD_PATH = ROOT / "deployment" / "model" / "model_card.json"

# Retention economics (assumptions, to be replaced by pilot results)
SAVE_RATE = 0.30          # share of contacted would-be churners who are retained
INCENTIVE_MONTHS = 1.0    # offer cost = this many months of the customer's bill
HORIZON_MONTHS = 12       # months of revenue kept when a customer is saved


def analytic_threshold(save_rate=SAVE_RATE, incentive_months=INCENTIVE_MONTHS, horizon=HORIZON_MONTHS):
    """Contact a customer when p * save_rate * horizon * bill > incentive_months * bill, i.e. when p > incentive / (save_rate * horizon).
    The bill cancels out, so the break-even probability is the same for every customer."""
    return incentive_months / (save_rate * horizon)
