"""Pre-computes the slow cached jobs (so the notebook runs in about a minute). Usage: python src/prewarm.py <job>"""
import sys, pathlib, time
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT/"src"))
from segmentation import *
from run_nested_cv import load_inputs
df, X, y, seg = load_inputs(); Z, _ = cluster_matrix(df); t = time.time()
job = sys.argv[1]
if job == "select": cached("cluster_selection", lambda: job_cluster_selection(Z, y))
if job == "tune": cached("tuning", lambda: job_tuning(X, y, seg))
if job == "valcurve": cached("validation_curve", lambda: job_validation_curve(X, y, seg))
if job == "perm":
    tune = cached("tuning", lambda: job_tuning(X, y, seg)); best = {k: {kk: vv for kk, vv in v["best_params"].items()} for k, v in tune.items()}
    cached("permutation", lambda: job_permutation(X, y, seg, best))
print(job, "done", round(time.time() - t), "s")
