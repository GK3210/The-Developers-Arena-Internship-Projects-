"""Runs the nested cross-validation one outer fold at a time and caches every fold in cache/ (resumable).
Usage:  python src/run_nested_cv.py [time_budget_seconds]   - rerun until it prints 'ALL FOLDS DONE'."""
import sys, time, pickle, pathlib
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT/"src"))
from segmentation import *

N_REPEATS, N_SPLITS = 3, 5

def load_inputs():
    df = pd.read_csv(ROOT/"data"/"raw_customer_data.csv"); Z, _ = cluster_matrix(df)
    seg = pd.Series(KMeans(4, n_init=20, random_state=SEED).fit(Z).labels_, index=df.index)
    return df, model_matrix(df), df.Churn, seg

def ensure_cache(X, y, seg, budget=None):
    """Computes any outer folds missing from cache/ (about 55 s per fold on one CPU). Returns True when all 15 folds exist."""
    import pickle as _p; t0 = time.time(); (ROOT/"cache").mkdir(exist_ok=True)
    for r in range(N_REPEATS):
        for f, (tr, te) in enumerate(fold_indices(X, y, seg, r, N_SPLITS)):
            path = ROOT/"cache"/f"fold_r{r}_f{f}.pkl"
            if path.exists(): continue
            if budget is not None and time.time() - t0 > budget: return False
            out, chosen = run_fold(X, y, seg, r, f, tr, te); _p.dump({"te": te, "out": out, "chosen": chosen}, open(path, "wb"))
    return True


if __name__ == "__main__":
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 230; t0 = time.time(); (ROOT/"cache").mkdir(exist_ok=True)
    df, X, y, seg = load_inputs(); done = 0
    for r in range(N_REPEATS):
        splits = fold_indices(X, y, seg, r, N_SPLITS)
        for f, (tr, te) in enumerate(splits):
            path = ROOT/"cache"/f"fold_r{r}_f{f}.pkl"
            if path.exists(): continue
            if time.time() - t0 > budget: print("time budget reached; rerun to continue"); sys.exit(0)
            out, chosen = run_fold(X, y, seg, r, f, tr, te); pickle.dump({"te": te, "out": out, "chosen": chosen}, open(path, "wb")); done += 1
            print(f"repeat {r} fold {f} done ({time.time()-t0:.0f}s)", flush=True)
    print("ALL FOLDS DONE")
