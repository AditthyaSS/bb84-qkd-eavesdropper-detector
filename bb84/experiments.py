"""Monte Carlo experiments E1-E5 (+ benchmark validation).

Every experiment returns pandas tables (and saves CSVs) - no hidden numbers.
Seeds are derived deterministically, so a re-run reproduces the same data.
"""
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .sifting_auditor import run_bb84_session, SECURITY_THRESHOLD

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "data")


def _save(df, name, save):
    if save:
        os.makedirs(DATA_DIR, exist_ok=True)
        df.to_csv(os.path.join(DATA_DIR, name), index=False)


def _job(kwargs):
    return run_bb84_session(**kwargs)


def run_sessions(configs, n_jobs=1):
    """Run a list of session configs (dicts). n_jobs>1 uses several CPU cores."""
    if n_jobs and n_jobs > 1:
        with ProcessPoolExecutor(max_workers=n_jobs) as ex:
            return list(ex.map(_job, configs, chunksize=4))
    return [_job(c) for c in configs]


def _rows(sessions, **extra):
    rows = []
    for s in sessions:
        rows.append(dict(p_eve=s.p_eve, noise=s.noise_gate, N=s.N, sifted_len=s.sifted_len,
                         check_bits=s.check_bits, qber=s.qber, verdict=s.verdict,
                         alarm=int(s.verdict == "INTRUSION"), keys_match=int(s.keys_match),
                         eve_known_fraction=s.eve_known_fraction, **extra))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- benchmark
HANDBOOK_BENCHMARK = [
    # label, p_eve, noise, handbook QBER (%), handbook action
    ("Ideal channel (no Eve)", 0.0, None, 0.0, "ACCEPT"),
    ("Partial eavesdropping (p_eve=0.5)", 0.5, None, 12.5, "ABORT"),
    ("Full intercept-resend (p_eve=1.0)", 1.0, None, 25.0, "ABORT"),
    ("Noisy channel, 2% gate+readout, no Eve", 0.0, 0.02, 2.5, "ACCEPT"),
    ("Noisy channel + full attack", 1.0, 0.02, 26.8, "ABORT"),
]


def run_benchmark(trials=20, N=512, seed=1000, n_jobs=1, save=True):
    """Re-create the handbook's reference table with our simulator."""
    rows = []
    for i, (label, p, noise, hb_qber, hb_action) in enumerate(HANDBOOK_BENCHMARK):
        cfgs = [dict(N=N, p_eve=p, noise=noise, seed=seed + 1000 * i + t) for t in range(trials)]
        ss = run_sessions(cfgs, n_jobs)
        q = np.array([s.qber for s in ss]) * 100
        alarm_rate = np.mean([s.verdict == "INTRUSION" for s in ss])
        action = "ABORT" if alarm_rate >= 0.5 else "ACCEPT"
        sem = q.std(ddof=1) / math.sqrt(len(q)) if len(q) > 1 else 0.0
        rows.append(dict(scenario=label, sifted_len=float(np.mean([s.sifted_len for s in ss])),
                         measured_qber_pct=q.mean(), sem_pct=sem, handbook_qber_pct=hb_qber,
                         measured_action=action, handbook_action=hb_action,
                         action_match=action == hb_action, trials=trials))
    df = pd.DataFrame(rows)
    _save(df, "benchmark.csv", save)
    return df


# ---------------------------------------------------------------- engine cross-check
def run_engine_crosscheck(trials=12, N=512, seed=7000, save=True):
    """Same BB84 pipeline on two simulators: AerSimulator vs Qiskit's StatevectorSampler (ideal channel only)."""
    rows = []
    for p in (0.0, 0.5, 1.0):
        for engine in ("aer", "statevector"):
            ss = [run_bb84_session(N=N, p_eve=p, noise=None, seed=seed + t, engine=engine) for t in range(trials)]
            q = np.array([s.qber for s in ss]) * 100
            rows.append(dict(p_eve=p, engine=engine, trials=trials, mean_qber_pct=q.mean(),
                             sem_pct=q.std(ddof=1) / math.sqrt(trials) if trials > 1 else 0.0,
                             alarm_rate=float(np.mean([s.verdict == "INTRUSION" for s in ss]))))
    df = pd.DataFrame(rows)
    _save(df, "engine_crosscheck.csv", save)
    return df


# ---------------------------------------------------------------- E1
# 0.0, 0.1, ..., 1.0 first (so their seeds never change), then the handbook points 0.25 and 0.75.
P_GRID_E1 = [round(x, 2) for x in np.linspace(0, 1, 11)] + [0.25, 0.75]


def run_E1(trials=40, N=512, p_grid=None, seed=2000, n_jobs=1, save=True):
    """QBER vs interception rate p_eve.  Returns (raw_df, summary_df, sessions)."""
    p_grid = p_grid or P_GRID_E1
    cfgs = [dict(N=N, p_eve=p, noise=None, seed=seed + 1000 * pi + t)
            for pi, p in enumerate(p_grid) for t in range(trials)]
    sessions = run_sessions(cfgs, n_jobs)
    raw = _rows(sessions)
    g = raw.groupby("p_eve")
    summ = g.agg(mean_qber=("qber", "mean"), std_qber=("qber", "std"), trials=("qber", "size"),
                 alarm_rate=("alarm", "mean"), mean_sifted=("sifted_len", "mean"),
                 mean_check_bits=("check_bits", "mean"),
                 eve_known=("eve_known_fraction", "mean")).reset_index()
    summ["sem_qber"] = summ["std_qber"] / np.sqrt(summ["trials"])
    summ["theory_qber"] = 0.25 * summ["p_eve"]
    _save(raw, "E1_raw.csv", save)
    _save(summ, "E1_summary.csv", save)
    return raw, summ, sessions


# ---------------------------------------------------------------- E2
NOISE_GRID_E2 = [0.0, 0.01, 0.02, 0.04, 0.06, 0.08, 0.10]
P_GRID_E2 = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0]


def summarize_E2(raw):
    return (raw.groupby(["noise", "p_eve"])
               .agg(alarm_rate=("alarm", "mean"), mean_qber=("qber", "mean"), trials=("qber", "size"))
               .reset_index())


def run_E2(trials=12, N=512, noise_grid=None, p_grid=None, seed=3000, n_jobs=1, save=True,
           trial_offset=0, append=False):
    """Noise level vs Eve rate -> alarm rate and mean QBER per cell.

    Long runs can be split into batches: run trials 0-11 (trial_offset=0), then trials 12-23
    (trial_offset=12, append=True).  The result is identical to one run with trials=24.
    """
    noise_grid = noise_grid if noise_grid is not None else NOISE_GRID_E2
    p_grid = p_grid if p_grid is not None else P_GRID_E2
    cfgs = []
    for ni, nz in enumerate(noise_grid):
        for pi, p in enumerate(p_grid):
            for t in range(trials):
                cfgs.append(dict(N=N, p_eve=p, noise=(nz if nz > 0 else None),
                                 seed=seed + 100000 * ni + 1000 * pi + trial_offset + t))
    sessions = run_sessions(cfgs, n_jobs)
    raw = _rows(sessions)
    path = os.path.join(DATA_DIR, "E2_raw.csv")
    if append and os.path.exists(path):
        raw = pd.concat([pd.read_csv(path), raw], ignore_index=True)
    summ = summarize_E2(raw)
    _save(raw, "E2_raw.csv", save)
    _save(summ, "E2_summary.csv", save)
    return raw, summ


def classify_E2(summ):
    """Mark each cell: false alarm (no Eve but alarm), missed attack (Eve but alarm rate<50%), ok."""
    s = summ.copy()
    def lab(r):
        if r.p_eve == 0:
            return "false alarm" if r.alarm_rate >= 0.5 else "ok (quiet)"
        return "missed attack" if r.alarm_rate < 0.5 else "ok (detected)"
    s["status"] = s.apply(lab, axis=1)
    return s


# ---------------------------------------------------------------- E3
def theory_detection(k, p_eve=1.0):
    """P(at least one mismatch among k compared bits) = 1 - (1 - 0.25*p_eve)^k."""
    return 1.0 - (1.0 - 0.25 * p_eve) ** k


def k_for_detection(target, p_eve=1.0):
    """Smallest k such that theoretical detection probability >= target."""
    q = 1.0 - 0.25 * p_eve
    return int(math.ceil(math.log(1.0 - target) / math.log(q)))


def run_E3(sessions=None, k_values=None, p_values=(0.5, 1.0), resamples=20, trials=40,
           N=512, seed=4000, n_jobs=1, save=True):
    """Detection probability vs number of public check bits k.
    Re-uses sifted keys (no new quantum simulation): for each k we draw random check
    subsets and count how often at least one mismatch shows up."""
    k_values = k_values or [1, 2, 3, 5, 8, 10, 15, 20, 30, 40, 50, 64, 80, 100]
    if sessions is None:
        cfgs = [dict(N=N, p_eve=p, noise=None, seed=seed + 1000 * pi + t)
                for pi, p in enumerate(p_values) for t in range(trials)]
        sessions = run_sessions(cfgs, n_jobs)
    rng = np.random.default_rng(seed)
    rows = []
    for p in p_values:
        group = [s for s in sessions if abs(s.p_eve - p) < 1e-9]
        for k in k_values:
            hits, total = 0, 0
            for s in group:
                n = len(s.alice_sifted)
                if k >= n:
                    continue
                for _ in range(resamples):
                    idx = rng.choice(n, size=k, replace=False)
                    hits += int(np.any(s.alice_sifted[idx] != s.bob_sifted[idx]))
                    total += 1
            if total:
                rows.append(dict(p_eve=p, k=k, detection_prob=hits / total, samples=total,
                                 theory=theory_detection(k, p)))
    df = pd.DataFrame(rows)
    _save(df, "E3_detection_vs_k.csv", save)
    return df


# ---------------------------------------------------------------- E4
def binomial_alarm_probability(p_eve, k, threshold=SECURITY_THRESHOLD):
    """P(QBER > threshold) when k check bits each fail with prob 0.25*p_eve."""
    q = 0.25 * p_eve
    need = int(math.floor(threshold * k)) + 1          # alarm if mismatches >= need
    return float(sum(math.comb(k, j) * q**j * (1 - q) ** (k - j) for j in range(need, k + 1)))


def analyze_E4(E1_summary, save=True):
    """Blind-spot analysis built on the E1 data: alarm probability vs Eve's knowledge."""
    d = E1_summary.copy()
    k = int(round(d["mean_check_bits"].mean()))
    d["theory_alarm"] = [binomial_alarm_probability(p, k) for p in d["p_eve"]]
    d["theory_eve_known"] = 0.5 * d["p_eve"]
    p_star = SECURITY_THRESHOLD / 0.25
    out = dict(k_used=k, p_star=p_star, eve_known_at_p_star=0.5 * p_star,
               theory_alarm_at_p_star=binomial_alarm_probability(p_star, k))
    _save(d, "E4_blind_spot.csv", save)
    return d, out


# ---------------------------------------------------------------- E5
def adaptive_threshold(calibration_qbers, k, z=3.0, cap=SECURITY_THRESHOLD):
    """Noise-aware threshold = baseline mean + z * sigma, never looser than the fixed 11 %.
    sigma is the larger of the observed spread and the pure binomial spread for k bits."""
    m = float(np.mean(calibration_qbers))
    binom_sigma = math.sqrt(max(m * (1 - m), 0.0) / max(k, 1))
    sigma = max(float(np.std(calibration_qbers, ddof=1)) if len(calibration_qbers) > 1 else 0.0, binom_sigma)
    return min(m + z * sigma, cap)


def run_E5(noise_grid=(0.0, 0.02, 0.04, 0.06, 0.08), calib=15, test_clean=30, test_attack=30,
           attack_levels=(0.2, 0.4), z_values=(2.0, 3.0), N=512, seed=5000, n_jobs=1, save=True):
    """Fixed 11 % threshold vs adaptive (noise-calibrated) threshold.
    For every noise level: calibrate on `calib` Eve-free sessions, then test on fresh
    Eve-free sessions (false alarms) and on partial attacks (detections)."""
    rows = []
    for ni, nz in enumerate(noise_grid):
        noise = nz if nz > 0 else None
        base = seed + 100000 * ni
        cal = run_sessions([dict(N=N, p_eve=0.0, noise=noise, seed=base + t) for t in range(calib)], n_jobs)
        cal_q = [s.qber for s in cal]
        k = int(round(np.mean([s.check_bits for s in cal])))
        clean = run_sessions([dict(N=N, p_eve=0.0, noise=noise, seed=base + 1000 + t) for t in range(test_clean)], n_jobs)
        attacks = {a: run_sessions([dict(N=N, p_eve=a, noise=noise, seed=base + 2000 + 1000 * j + t)
                                    for t in range(test_attack)], n_jobs)
                   for j, a in enumerate(attack_levels)}
        rules = [("fixed 11%", SECURITY_THRESHOLD)] + [
            (f"adaptive z={z:g}", adaptive_threshold(cal_q, k, z)) for z in z_values]
        for name, thr in rules:
            row = dict(noise=nz, rule=name, threshold=thr,
                       false_alarm_rate=float(np.mean([s.qber > thr for s in clean])))
            for a in attack_levels:
                row[f"detect_p{a:g}"] = float(np.mean([s.qber > thr for s in attacks[a]]))
            rows.append(row)
    df = pd.DataFrame(rows)
    _save(df, "E5_adaptive_threshold.csv", save)
    return df
