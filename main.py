"""Command-line entry point.

    python main.py demo [--p-eve 1.0] [--noise 0.02] [--N 256] [--seed 42]
    python main.py experiments [--only E1 E2 ...] [--quick] [--jobs 4]
    python main.py all [--quick] [--jobs 4]
"""
import argparse
import logging
import os
import sys

import matplotlib
matplotlib.use("Agg")

from bb84.sifting_auditor import run_bb84_session
from bb84.otp import otp_encrypt, otp_decrypt
from bb84 import experiments as ex
from bb84 import plotting as pl

ROOT = os.path.dirname(os.path.abspath(__file__))
log = logging.getLogger("bb84")


def setup_logging(to_file=None):
    handlers = [logging.StreamHandler(sys.stdout)]
    if to_file:
        os.makedirs(os.path.dirname(to_file), exist_ok=True)
        handlers.append(logging.FileHandler(to_file, mode="w"))
    logging.basicConfig(level=logging.INFO, format="%(message)s", handlers=handlers, force=True)


def cmd_demo(args):
    res = run_bb84_session(args.N, args.p_eve, args.noise or None, seed=args.seed, engine=args.engine)
    log.info("=" * 60)
    log.info(f"BB84 session: N={res.N}, Eve rate={res.p_eve:.0%}, noise={res.noise_gate:.0%}, seed={args.seed}")
    log.info(f"  sifted key length : {res.sifted_len}")
    log.info(f"  check bits        : {res.check_bits}  (removed from the key)")
    log.info(f"  QBER              : {res.qber:.1%}   (threshold {res.threshold:.0%})")
    log.info(f"  VERDICT           : {res.verdict}")
    log.info(f"  final key length  : {res.final_key_len} bits; Alice==Bob: {res.keys_match}")
    if res.verdict == "SAFE":
        msg = "QUANTUM"
        ct, _ = otp_encrypt(msg, res.alice_key, res.verdict)
        dec = otp_decrypt(ct, res.bob_key, res.verdict)
        log.info(f"  OTP demo          : '{msg}' -> cipher bits {''.join(map(str, ct[:24]))}... -> '{dec}' (Bob decrypts)")
        if dec != msg:
            log.info("  NOTE: channel noise left a few differences between Alice's and Bob's keys, so decryption is "
                     "garbled. Real QKD adds an error-reconciliation step (see Limitations).")
    else:
        log.info("  OTP demo          : refused - intrusion detected, key discarded.")
    pl.plot_sifting_table(res, save=True, name="demo_sifting_table.png")
    pl.plot_session_verdict(res, save=True, name="demo_verdict.png")
    log.info("  figures saved to results/figures/demo_*.png")


def cmd_experiments(args):
    q = args.quick
    only = set(args.only) if args.only else {"BENCH", "XCHECK", "E1", "E2", "E3", "E4", "E5"}
    nj = args.jobs
    E1 = None
    if "BENCH" in only:
        log.info("[Benchmark] reproducing the handbook reference table ...")
        df = ex.run_benchmark(trials=8 if q else 30, n_jobs=nj)
        log.info("\n" + df[["scenario", "sifted_len", "measured_qber_pct", "sem_pct", "handbook_qber_pct",
                             "measured_action", "handbook_action"]].round(2).to_string(index=False))
        pl.plot_benchmark_table(df)
    if "XCHECK" in only:
        log.info("[XCHECK] AerSimulator vs StatevectorSampler (ideal channel) ...")
        log.info("\n" + ex.run_engine_crosscheck(trials=4 if q else 12).round(3).to_string(index=False))
    if {"E1", "E3", "E4"} & only:
        log.info("[E1] QBER vs Eve interception rate ...")
        raw, summ, sessions = ex.run_E1(trials=10 if q else 40, n_jobs=nj)
        E1 = (raw, summ, sessions)
        log.info("\n" + summ.round(4).to_string(index=False))
        pl.plot_E1(summ)
    if "E2" in only:
        log.info("[E2] noise vs attack grid ...")
        raw2, summ2 = ex.run_E2(trials=3 if q else args.e2_trials, n_jobs=nj,
                                trial_offset=args.e2_offset, append=args.e2_append)
        log.info("\n" + ex.classify_E2(summ2).round(3).to_string(index=False))
        pl.plot_E2(summ2)
    if "E3" in only:
        log.info("[E3] detection probability vs number of check bits ...")
        df3 = ex.run_E3(sessions=(E1[2] if E1 else None), n_jobs=nj)
        log.info("\n" + df3.round(4).to_string(index=False))
        log.info(f"Theory: k for 99% = {ex.k_for_detection(0.99)}, k for 99.99% = {ex.k_for_detection(0.9999)}")
        pl.plot_E3(df3)
    if "E4" in only:
        log.info("[E4] blind-spot analysis ...")
        d4, info = ex.analyze_E4(E1[1])
        log.info("\n" + d4.round(4).to_string(index=False))
        log.info(f"E4 summary: {info}")
        pl.plot_E4(d4)
    if "E5" in only:
        log.info("[E5] fixed vs adaptive threshold ...")
        df5 = ex.run_E5(calib=6 if q else 15, test_clean=10 if q else 30, test_attack=10 if q else 30, n_jobs=nj)
        log.info("\n" + df5.round(3).to_string(index=False))
        pl.plot_E5(df5)


def main():
    ap = argparse.ArgumentParser(description="BB84 QKD & Eavesdropper Detector")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo"); d.add_argument("--p-eve", type=float, default=0.0)
    d.add_argument("--noise", type=float, default=0.0); d.add_argument("--N", type=int, default=256)
    d.add_argument("--seed", type=int, default=42)
    d.add_argument("--engine", choices=["aer", "statevector"], default="aer", help="simulator (statevector = ideal only)")
    for name in ("experiments", "all"):
        e = sub.add_parser(name); e.add_argument("--quick", action="store_true", help="fewer trials")
        e.add_argument("--jobs", type=int, default=1, help="CPU cores to use")
        e.add_argument("--only", nargs="*", choices=["BENCH", "XCHECK", "E1", "E2", "E3", "E4", "E5"])
        e.add_argument("--e2-trials", type=int, default=24, help="E2 sessions per grid cell")
        e.add_argument("--e2-offset", type=int, default=0, help="E2 batching: first trial index")
        e.add_argument("--e2-append", action="store_true", help="E2 batching: append to existing raw CSV")
    args = ap.parse_args()
    setup_logging(os.path.join(ROOT, "results", "logs", "run.log") if args.cmd == "all" else None)
    if args.cmd == "demo":
        cmd_demo(args)
    elif args.cmd == "experiments":
        cmd_experiments(args)
    else:
        for p_eve in (0.0, 1.0):
            a = argparse.Namespace(N=256, p_eve=p_eve, noise=0.0, seed=42, engine="aer"); cmd_demo(a)
        cmd_experiments(args)


if __name__ == "__main__":
    main()
