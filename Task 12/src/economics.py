"""Retention economics: what a contact campaign is worth, and which customers to contact."""
import numpy as np
import pandas as pd
from .config import SAVE_RATE, INCENTIVE_MONTHS, HORIZON_MONTHS, analytic_threshold


def campaign_outcome(y, p, monthly, threshold, save_rate=SAVE_RATE, incentive_months=INCENTIVE_MONTHS, horizon=HORIZON_MONTHS):
    """Contact everyone with p >= threshold. Cost = incentive for every contact; benefit = save_rate x horizon x bill for contacted customers who really churn."""
    y, p, m = np.asarray(y), np.asarray(p), np.asarray(monthly, float); flag = p >= threshold
    cost = float((incentive_months * m[flag]).sum()); gain = float((save_rate * horizon * m[flag & (y == 1)]).sum())
    return {"threshold": float(threshold), "contacted": int(flag.sum()), "churners_reached": int((flag & (y == 1)).sum()), "cost": cost, "revenue_saved": gain, "net_benefit": gain - cost, "roi": (gain - cost) / cost if cost else float("nan")}


def threshold_sweep(y, p, monthly, grid=None, **kw):
    grid = np.round(np.arange(0.02, 0.96, 0.01), 2) if grid is None else grid
    return pd.DataFrame([campaign_outcome(y, p, monthly, t, **kw) for t in grid])


def best_threshold(sweep):
    return float(sweep.loc[sweep.net_benefit.idxmax(), "threshold"])


def expected_net_benefit(p, monthly, save_rate=SAVE_RATE, incentive_months=INCENTIVE_MONTHS, horizon=HORIZON_MONTHS):
    """Expected value of contacting one customer with churn probability p and monthly bill `monthly`."""
    return float(p * save_rate * horizon * monthly - incentive_months * monthly)
