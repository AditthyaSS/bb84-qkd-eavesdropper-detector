"""All figures. One consistent, presentation-friendly style; every function saves a 200-dpi PNG."""
import os
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from .bb84_channel import basis_state_circuits
from .sifting_auditor import SECURITY_THRESHOLD

FIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "figures")

# colour-blind-safe palette (Okabe-Ito)
BLUE, ORANGE, GREEN, RED, PURPLE, GREY = "#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#7f7f7f"

plt.rcParams.update({
    "font.size": 13, "axes.titlesize": 16, "axes.titleweight": "bold", "axes.labelsize": 14,
    "legend.fontsize": 12, "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 100,
    "axes.spines.top": False, "axes.spines.right": False,
})


def _save(fig, name, save=True):
    if save:
        os.makedirs(FIG_DIR, exist_ok=True)
        fig.savefig(os.path.join(FIG_DIR, name), dpi=200, bbox_inches="tight", facecolor="white")
    return fig


# ------------------------------------------------------------ circuits
def _circuit_image(qc):
    """Render a Qiskit circuit to an image array so every circuit has the same scale."""
    import io
    import matplotlib.image as mpimg
    fig = qc.draw("mpl", scale=1.1)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return mpimg.imread(buf)


def _grid_of_circuits(items, ncols, title, figsize):
    nrows = int(np.ceil(len(items) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize, squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, (label, qc) in zip(axes.ravel(), items):
        ax.imshow(_circuit_image(qc)); ax.set_title(label, fontsize=14)
    fig.suptitle(title, fontsize=16, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_bb84_states(save=True):
    """The four BB84 states as Qiskit circuits (screenshot for Methodology)."""
    fig = _grid_of_circuits(list(basis_state_circuits().items()), 2,
                            "BB84 state preparation  (X gate = bit 1,  H gate = X basis)", (9, 4.6))
    return _save(fig, "01_bb84_state_circuits.png", save)


def plot_measurement_circuits(save=True):
    """Bob's measurement circuits for the Z basis and X basis."""
    from qiskit import QuantumCircuit
    z = QuantumCircuit(1, 1); z.measure(0, 0)
    x = QuantumCircuit(1, 1); x.h(0); x.measure(0, 0)
    fig = _grid_of_circuits([("Bob measures in Z basis", z), ("Bob measures in X basis (H first)", x)], 2,
                            "Bob's measurement circuits", (9, 2.6))
    return _save(fig, "02_bob_measurement_circuits.png", save)


# ------------------------------------------------------------ one session
def plot_sifting_table(res, n=20, save=True, name="03_sifting_table.png"):
    """Colour-coded table of the first n qubits: Alice vs Bob and what survives sifting."""
    ab, aB, bB, bb = res.alice_bits[:n], res.alice_bases[:n], res.bob_bases[:n], res.bob_bits[:n]
    keep = aB == bB
    err = keep & (ab != bb)
    bname = lambda b: "Z" if b == 0 else "X"
    rows = ["Alice bit", "Alice basis", "Bob basis", "Bob bit", "Bases match?", "Kept in key?", "Bit error?"]
    cells = [[str(x) for x in ab], [bname(x) for x in aB], [bname(x) for x in bB], [str(x) for x in bb],
             ["yes" if m else "no" for m in keep], ["KEEP" if m else "drop" for m in keep],
             ["ERR" if e else ("ok" if m else "-") for e, m in zip(err, keep)]]
    colors = []
    for r in range(len(rows)):
        rc = []
        for c in range(n):
            if r in (4, 5):
                rc.append("#cfe8d5" if keep[c] else "#f2d0d0")
            elif r == 6:
                rc.append("#f4a582" if err[c] else ("#cfe8d5" if keep[c] else "white"))
            else:
                rc.append("#ececec" if not keep[c] else "white")
        colors.append(rc)
    fig, ax = plt.subplots(figsize=(max(10, n * 0.62), 3.6))
    ax.axis("off")
    tab = ax.table(cellText=cells, rowLabels=rows, cellColours=colors, loc="center", cellLoc="center")
    tab.auto_set_font_size(False); tab.set_fontsize(11); tab.scale(1.05, 1.7)
    ax.set_title(f"Sifting: first {n} of {res.N} qubits  (kept bits are the shared key)", pad=12)
    return _save(fig, name, save)


def plot_session_verdict(res, save=True, name="04_session_verdict.png"):
    """Bar of measured QBER vs the 11 % threshold, with a big SAFE / INTRUSION banner."""
    safe = res.verdict == "SAFE"
    col = GREEN if safe else RED
    fig, ax = plt.subplots(figsize=(9, 3.9))
    ax.barh([0], [max(res.qber * 100, 0.4)], color=col, height=0.45)
    ax.axvline(res.threshold * 100, color="black", ls="--", lw=2)
    ax.set_xlim(0, max(35, res.qber * 100 + 5)); ax.set_ylim(-0.6, 0.9)
    ax.text(res.threshold * 100 + 0.5, 0.62, f"abort threshold ({res.threshold*100:.0f}%)", fontsize=11)
    ax.set_yticks([]); ax.set_xlabel("QBER (%)")
    fig.text(0.5, 0.93, f"{res.verdict}  -  QBER = {res.qber*100:.1f}%", color=col, fontsize=22,
             fontweight="bold", ha="center", va="center")
    fig.text(0.5, 0.835, f"Eve interception {res.p_eve*100:.0f}%  |  hardware noise {res.noise_gate*100:.0f}%  |  "
             f"sifted {res.sifted_len}, checked {res.check_bits}, final key {res.final_key_len} bits  |  "
             f"keys identical: {res.keys_match}", ha="center", fontsize=10.5, color=GREY)
    fig.subplots_adjust(top=0.75, bottom=0.2)
    return _save(fig, name, save)


# ------------------------------------------------------------ experiments
def plot_E1(summ, save=True):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    p = summ["p_eve"] * 100
    ax.errorbar(p, summ["mean_qber"] * 100, yerr=summ["sem_qber"] * 100 * 1.96, fmt="o", color=BLUE,
                capsize=4, ms=7, label="Measured mean (95% CI)")
    ax.plot(p, summ["theory_qber"] * 100, "-", color=ORANGE, lw=2.5, label="Theory: 0.25 x p_eve")
    ax.axhline(SECURITY_THRESHOLD * 100, color=RED, ls="--", lw=2, label="Abort threshold (11%)")
    ax.set_xlabel("Eve interception rate p_eve (%)"); ax.set_ylabel("QBER (%)")
    ax.set_title(f"E1: QBER rises linearly with eavesdropping  ({int(summ['trials'].iloc[0])} sessions per point)")
    ax.legend(loc="upper left"); ax.set_ylim(bottom=0)
    return _save(fig, "05_E1_qber_vs_eve.png", save)


def plot_E2(summ, save=True):
    noises = sorted(summ["noise"].unique()); ps = sorted(summ["p_eve"].unique())
    A = np.array([[summ[(summ.noise == n) & (summ.p_eve == p)]["alarm_rate"].iloc[0] for p in ps] for n in noises])
    Q = np.array([[summ[(summ.noise == n) & (summ.p_eve == p)]["mean_qber"].iloc[0] for p in ps] for n in noises])
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.6))
    for ax, M, title, cmap, fmt in ((axes[0], A * 100, "Alarm rate (% of sessions flagged INTRUSION)", "RdYlGn_r", "{:.0f}"),
                                    (axes[1], Q * 100, "Mean QBER (%)", "viridis", "{:.1f}")):
        im = ax.imshow(M, origin="lower", aspect="auto", cmap=cmap, vmin=0)
        ax.set_xticks(range(len(ps))); ax.set_xticklabels([f"{p*100:.0f}" for p in ps])
        ax.set_yticks(range(len(noises))); ax.set_yticklabels([f"{n*100:.0f}" for n in noises])
        ax.set_xlabel("Eve interception rate (%)"); ax.set_ylabel("Hardware noise (% gate = % readout)")
        ax.set_title(title, fontsize=14); ax.grid(False)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                r_, g_, b_, _ = im.cmap(im.norm(M[i, j]))
                lum = 0.299 * r_ + 0.587 * g_ + 0.114 * b_      # perceived brightness of the cell
                ax.text(j, i, fmt.format(M[i, j]), ha="center", va="center", fontsize=10.5,
                        fontweight="bold", color="white" if lum < 0.5 else "black")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    fig.suptitle("E2: Noise vs attack - where does the alarm cry wolf, and where does Eve slip through?",
                 fontsize=16, fontweight="bold")
    fig.tight_layout()
    return _save(fig, "06_E2_noise_vs_attack_heatmap.png", save)


def plot_E3(df, save=True):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for p, col in zip(sorted(df["p_eve"].unique()), (BLUE, PURPLE, GREEN)):
        d = df[df.p_eve == p]
        ax.plot(d["k"], d["detection_prob"] * 100, "o", color=col, ms=7, label=f"Measured, p_eve={p:g}")
        kk = np.geomspace(d["k"].min(), d["k"].max(), 200)
        ax.plot(kk, (1 - (1 - 0.25 * p) ** kk) * 100, "-", color=col, alpha=0.7, label=f"Theory 1-(1-0.25p)^k, p={p:g}")
    ax.axhline(99, color=GREY, ls=":", lw=1.5); ax.text(1.05, 91.5, "99% line", color=GREY, fontsize=11)
    ax.set_xscale("log"); ax.set_xlabel("Number of publicly compared check bits k (log scale)")
    ax.set_ylabel("Probability Eve is caught (%)"); ax.set_ylim(0, 103)
    ax.set_title("E3: How many check bits are enough?")
    ax.legend(loc="lower right", fontsize=11)
    return _save(fig, "07_E3_detection_vs_checkbits.png", save)


def plot_E4(d, save=True):
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    p = d["p_eve"] * 100
    ax.plot(p, d["alarm_rate"] * 100, "o", color=RED, ms=7, label="Alarm raised (measured)")
    ax.plot(p, d["theory_alarm"] * 100, "-", color=RED, alpha=0.6, label="Alarm raised (binomial theory)")
    ax.plot(p, d["eve_known"] * 100, "s", color=BLUE, ms=7, label="Key bits Eve knows for certain (measured)")
    ax.plot(p, d["theory_eve_known"] * 100, "-", color=BLUE, alpha=0.6, label="Eve knows (theory: 0.5 x p_eve)")
    ax.axvline(44, color=GREY, ls="--"); ax.text(45, 6, "44%: QBER reaches 11%\non average", color=GREY, fontsize=11)
    ax.set_xlabel("Eve interception rate p_eve (%)"); ax.set_ylabel("Percent")
    ax.set_title("E4: The blind spot - a partial eavesdropper can learn a lot before the alarm is reliable")
    ax.title.set_fontsize(14); ax.legend(loc="upper left", fontsize=11); ax.set_ylim(-2, 104)
    return _save(fig, "08_E4_blind_spot.png", save)


def plot_E5(df, save=True):
    cols = [c for c in df.columns if c.startswith("detect_p")]
    fig, axes = plt.subplots(1, 1 + len(cols), figsize=(5.2 * (1 + len(cols)), 5), sharex=True)
    rules = list(dict.fromkeys(df["rule"])); palette = [GREY, BLUE, GREEN, ORANGE, PURPLE]
    series = [("false_alarm_rate", "False-alarm rate (no Eve)  - lower is better")] + [
        (c, f"Detection rate, Eve at {float(c.replace('detect_p',''))*100:.0f}%  - higher is better") for c in cols]
    for ax, (col, title) in zip(np.atleast_1d(axes), series):
        styles = [("o", "-", 11), ("s", "--", 8), ("^", ":", 6)]   # distinct so overlapping lines stay visible
        for (r, pc), (mk, ls, ms) in zip(zip(rules, palette), styles):
            d = df[df.rule == r]
            ax.plot(d["noise"] * 100, d[col] * 100, marker=mk, ls=ls, color=pc, lw=2.2, ms=ms, label=r,
                    markerfacecolor="none" if mk != "o" else pc)
        ax.set_title(title, fontsize=12); ax.set_xlabel("Hardware noise (%)"); ax.set_ylim(-3, 103)
    np.atleast_1d(axes)[0].set_ylabel("Percent of sessions"); np.atleast_1d(axes)[0].legend(fontsize=10)
    fig.suptitle("E5: Fixed 11% threshold vs adaptive (noise-calibrated) threshold", fontsize=16, fontweight="bold")
    fig.tight_layout()
    return _save(fig, "09_E5_adaptive_threshold.png", save)


def plot_benchmark_table(df, save=True):
    fig, ax = plt.subplots(figsize=(13, 3.4)); ax.axis("off")
    hdr = ["Scenario", "Sifted", "Measured QBER", "Handbook QBER", "Measured action", "Handbook action", "Match"]
    cells = [[r.scenario, f"{r.sifted_len:.0f}", f"{r.measured_qber_pct:.1f}% +/- {r.sem_pct:.1f}",
              f"~{r.handbook_qber_pct:.1f}%", r.measured_action, r.handbook_action, "yes" if r.action_match else "NO"]
             for r in df.itertuples()]
    tab = ax.table(cellText=cells, colLabels=hdr, loc="center", cellLoc="center")
    tab.auto_set_font_size(False); tab.set_fontsize(11); tab.scale(1, 2.0)
    for j in range(len(hdr)):
        tab[0, j].set_facecolor("#dbe9f4"); tab[0, j].set_text_props(fontweight="bold")
    for i, r in enumerate(df.itertuples(), start=1):
        tab[i, 6].set_facecolor("#cfe8d5" if r.action_match else "#f4a582")
    tab.auto_set_column_width(range(len(hdr)))
    ax.set_title("Benchmark: this simulator vs the handbook reference table (N=512)", pad=10)
    return _save(fig, "10_benchmark_table.png", save)
