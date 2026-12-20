"""Re-draw every experiment figure from the saved CSVs in results/data (no re-simulation needed).

    python tools/make_figures.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matplotlib
matplotlib.use("Agg")
import pandas as pd
from bb84 import plotting as pl, experiments as ex

D = ex.DATA_DIR
pl.plot_benchmark_table(pd.read_csv(os.path.join(D, "benchmark.csv")))
e1 = pd.read_csv(os.path.join(D, "E1_summary.csv")); pl.plot_E1(e1)
pl.plot_E2(pd.read_csv(os.path.join(D, "E2_summary.csv")))
pl.plot_E3(pd.read_csv(os.path.join(D, "E3_detection_vs_k.csv")))
d4, _ = ex.analyze_E4(e1, save=False); pl.plot_E4(d4)
pl.plot_E5(pd.read_csv(os.path.join(D, "E5_adaptive_threshold.csv")))
pl.plot_bb84_states(); pl.plot_measurement_circuits()
print("figures written to", pl.FIG_DIR)
