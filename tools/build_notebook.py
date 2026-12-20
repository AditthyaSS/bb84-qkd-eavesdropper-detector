"""Generate notebooks/BB84_QKD_Simulator.ipynb from the modules in bb84/ so the two never drift apart.

    python tools/build_notebook.py
The notebook is self-contained: '%%writefile' cells recreate the bb84/ package inside Colab.
"""
import os
import nbformat as nbf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES = ["__init__", "noise_models", "bb84_channel", "eavesdropper_sim", "sifting_auditor",
           "otp", "experiments", "plotting", "demo"]
COLAB_URL = ("https://colab.research.google.com/github/<YOUR_GITHUB_USERNAME>/"
             "bb84-qkd-eavesdropper-detector/blob/main/notebooks/BB84_QKD_Simulator.ipynb")

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip("\n")))

# ------------------------------------------------------------------ title
md(f"""
# BB84 Quantum Key Distribution & Eavesdropper Detector
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB_URL})

**Quantum Computing Virtual Internship - Project 14 (Intermediate level, research-oriented extension)**
Tools: Python, Qiskit 2.x, Qiskit Aer, NumPy, Matplotlib, pandas, ipywidgets

> **In one sentence:** this notebook simulates two people (Alice and Bob) creating a secret key with quantum bits, and
> shows that a spy (Eve) *always leaves a measurable trace* - something impossible on an ordinary wire.

**How to use this notebook:** *Runtime -> Run all* (about 3-4 minutes in the default `QUICK_MODE`).
Each section ends with a short **"What this shows"** note and produces one screenshot-ready output.

| # | Section | # | Section |
|---|---|---|---|
| 1 | Problem & idea | 9 | E3 - How many check bits? |
| 2 | Setup & project code | 10 | E4 - The blind spot |
| 3 | The BB84 circuits | 11 | E5 - Adaptive threshold (research) |
| 4 | Session: no spy | 12 | One-Time Pad demo |
| 5 | Session: with spy Eve | 13 | Eve slider (interactive) |
| 6 | Benchmark vs handbook | 14 | Summary, limitations, future scope |
| 7 | E1 - QBER vs Eve rate | 15 | Acknowledgements & AI-use disclosure |
| 8 | E2 - Noise vs attack | | |
""")

md("""
## 1. Problem & idea (plain English)

**The problem.** Today's internet security (RSA, Diffie-Hellman, elliptic curves) depends on maths puzzles that are hard
for ordinary computers. A large quantum computer running **Shor's algorithm** could solve them, so recorded traffic could be
unlocked later ("harvest now, decrypt later"). Also, on a normal cable a spy can **copy** the signal and leave **no trace** -
Alice and Bob would never know their key was stolen.

**The idea - BB84 (Bennett & Brassard, 1984).** Alice sends Bob qubits, each prepared in one of two *incompatible* bases:
**Z** (`|0>`, `|1>`) or **X** (`|+>`, `|->`). Quantum physics gives two guarantees:

1. **No-cloning:** an unknown qubit cannot be copied perfectly, so Eve can't keep a copy and pass the original on.
2. **Measurement disturbs:** if Eve measures in the *wrong* basis she scrambles the qubit, so Bob later sees errors.

Alice and Bob compare a small sample of their key. The fraction of mismatches is the **QBER** (Quantum Bit Error Rate):

| Situation | QBER | Action |
|---|---|---|
| No spy, no noise | 0 % | accept key |
| Spy intercepts a fraction `p_eve` of the qubits | `0.25 x p_eve` | abort if > 11 % |
| Spy intercepts everything | about 25 % | abort, intrusion alarm |

**Eve is a test attacker.** She exists in the simulation only to prove that the alarm works - like lighting a test fire to check
a smoke detector.

**Research questions we answer with experiments:**
- **E1:** Does the measured QBER really follow `0.25 x p_eve`?
- **E2:** How well can the alarm tell *natural hardware noise* from *a spy*? When does it cry wolf, and when does Eve slip through?
- **E3:** How many publicly compared check bits do we need?
- **E4:** With an 11 % threshold, how much can a *partial* spy learn before the alarm becomes reliable?
- **E5:** Can a noise-calibrated (adaptive) threshold beat the fixed 11 % rule?
""")

# ------------------------------------------------------------------ setup
md("## 2. Setup & project code")
code("""
# Install the libraries (takes about a minute on Colab; harmless if already installed)
# Some Colab images block plain pip (PEP 668 "externally-managed-environment"), so we fall back to the override flag.
!pip install -q qiskit qiskit-aer ipywidgets pylatexenc pandas 2>/dev/null || pip install -q --break-system-packages qiskit qiskit-aer ipywidgets pylatexenc pandas
""")
code("""
# ---------------- Configuration (change these two switches if you like) ----------------
QUICK_MODE = True          # True: fewer Monte Carlo trials (~3-4 min).  False: the full study (~15 min).
USE_SAVED_RESULTS = True   # True: if results/data/*.csv exist (they ship with the repo), load the saved full-study
                           #       results instead of re-simulating.  In a fresh Colab there are no CSVs, so it just runs.
SEED = 42                  # fixed seed -> reproducible demos
""")
md("""
### 2.1 The project code
The next cells write the project's Python modules (the `bb84/` package) into the notebook's working folder.
Each cell is one module; together they are the "Code" section of the project:

| Module | Role |
|---|---|
| `noise_models.py` | hardware-noise model (depolarizing gate error + readout error) |
| `bb84_channel.py` | **Alice's encoder** and **Bob's receiver** (Qiskit circuits) |
| `eavesdropper_sim.py` | **Eve**: intercept-resend attack |
| `sifting_auditor.py` | **sifting**, **QBER check**, **SAFE / INTRUSION verdict**, full session |
| `otp.py` | One-Time Pad encryption with the final key |
| `experiments.py` | Monte Carlo experiments E1-E5 |
| `plotting.py`, `demo.py` | figures and the Eve-slider logic |
""")
code("""
import os
os.makedirs("bb84", exist_ok=True)
os.makedirs("results/figures", exist_ok=True)
os.makedirs("results/data", exist_ok=True)
""")
for m in MODULES:
    src = open(os.path.join(ROOT, "bb84", f"{m}.py")).read()
    code(f"%%writefile bb84/{m}.py\n{src}")

code("""
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import qiskit, qiskit_aer
from IPython.display import display, HTML
from bb84.sifting_auditor import run_bb84_session, SECURITY_THRESHOLD
from bb84.otp import otp_encrypt, otp_decrypt, text_to_bits
from bb84 import experiments as ex, plotting as pl
from bb84.demo import slider_run, verdict_html, build_slider_widget

print("Qiskit", qiskit.__version__, "| Qiskit Aer", qiskit_aer.__version__)
print("QUICK_MODE =", QUICK_MODE, "| USE_SAVED_RESULTS =", USE_SAVED_RESULTS)

def saved(name):
    \"\"\"Return a saved results table if allowed and present, else None.\"\"\"
    path = os.path.join("results", "data", name)
    return pd.read_csv(path) if (USE_SAVED_RESULTS and os.path.exists(path)) else None
""")

# ------------------------------------------------------------------ 3 circuits
md("""
## 3. The BB84 circuits

Each key bit travels in **one qubit**. Alice encodes with two gates: an **X gate** flips `|0>` to `|1>` (bit = 1), and an
**H gate** (Hadamard) rotates the qubit into the X basis. Bob measures in his own random basis - for the X basis he applies **H**
first, which rotates the qubit back so a normal Z measurement can read it.
""")
code("""
pl.plot_bb84_states(); plt.show()
pl.plot_measurement_circuits(); plt.show()
""")
md("""
**What this shows:** the four BB84 states (`|0>`, `|1>`, `|+>`, `|->`) need at most two gates. If Alice's and Bob's bases match, Bob
recovers the bit with certainty; if they differ, his result is a 50/50 coin flip.
""")

# ------------------------------------------------------------------ 4 clean session
md("""
## 4. A BB84 session with no spy
Alice sends **N = 512** qubits. Every qubit is a separate one-qubit circuit run with **`shots=1`** (one qubit = one key bit;
a real sender can never send 1,024 copies of the same qubit - no-cloning). Alice and Bob then **sift**: they publicly announce their
bases (never the bits) and keep only the positions where the bases matched. Finally they publicly compare 25 % of the kept bits to
measure the QBER, and **delete those check bits** (they are no longer secret).
""")
code("""
clean = run_bb84_session(N=512, p_eve=0.0, noise=None, seed=SEED)
print(f"Qubits sent: {clean.N}  ->  sifted key: {clean.sifted_len} bits  (about half survive)")
print(f"Check bits compared publicly: {clean.check_bits} (removed from the key)")
print(f"QBER = {clean.qber:.1%}   verdict = {clean.verdict}")
print(f"Final secret key: {clean.final_key_len} bits | Alice's key == Bob's key: {clean.keys_match}")
pl.plot_sifting_table(clean, n=20); plt.show()
""")
code("""
pl.plot_session_verdict(clean, name="04_session_verdict_clean.png"); plt.show()
""")
md("""
**What this shows:** with no spy and no noise, every sifted bit agrees (QBER = 0 %), the verdict is **SAFE**, and Alice and Bob
now share a secret key. About half of the qubits survive sifting, as theory predicts.
""")

# ------------------------------------------------------------------ 5 attack
md("""
## 5. The same session with Eve listening (full intercept-resend attack)
Eve intercepts **every** qubit, measures it in a random basis, and re-sends a fresh qubit in what she saw. She guesses the right basis
half the time (no damage) and the wrong basis half the time (the qubit is scrambled, so Bob errs half the time on those). On the bits that
Alice and Bob keep: **0.5 x 0.5 = 25 %** errors.

*A note on single sessions:* a session checks only about 60 bits, so one run scatters by roughly +/- 5 percentage points around 25 %.
The experiments below average many sessions to remove this scatter.
""")
code("""
attack = run_bb84_session(N=512, p_eve=1.0, noise=None, seed=SEED)
print(f"Eve intercepted 100% of the qubits.")
print(f"QBER = {attack.qber:.1%}   verdict = {attack.verdict}")
print(f"Eve now knows about {attack.eve_known_fraction:.0%} of the sifted key bits for certain (she guessed the basis right).")
print(f"Alice's key == Bob's key: {attack.keys_match}  -> the key is discarded")
pl.plot_session_verdict(attack, name="04_session_verdict_attack.png"); plt.show()
""")
md("""
**What this shows:** Eve's measurements leave a trace - the QBER jumps from about 0 % to about 25 % - so the **INTRUSION** alarm fires
and the key is thrown away. This is the central result of BB84.
""")

# ------------------------------------------------------------------ 6 benchmark
md("""
## 6. Benchmark: does our simulator match the handbook's reference table?
We re-create the five reference scenarios (N = 512) with many sessions each and compare the average QBER and the protocol action.
""")
code("""
bench = saved("benchmark.csv")
if bench is None:
    bench = ex.run_benchmark(trials=8 if QUICK_MODE else 30, save=not QUICK_MODE)
else:
    print("(loaded saved full-study results: %d sessions per scenario)" % bench["trials"].iloc[0])
pl.plot_benchmark_table(bench, save=not QUICK_MODE); plt.show()
""")
md("""
**What this shows:** in the saved full-study results the measured QBERs match the handbook within sampling error and all five protocol actions (ACCEPT / ABORT) agree (with `QUICK_MODE`'s few trials, the borderline `p_eve` = 0.5 row can occasionally flip by chance).
One honest difference: our noise model (2 % depolarizing gate error **and** 2 % readout error) gives a slightly higher noise floor than the
handbook's "about 2.5 %" - the handbook does not state its exact noise model, and ours stacks two error sources.
""")

md("""
### 6.1 Cross-check with Qiskit's `StatevectorSampler`
The handbook suggests `StatevectorSampler` for Bob's measurements. Our default engine is `AerSimulator`, because only Aer can apply the hardware-noise model.
The code supports both (`run_bb84_session(..., engine="aer" | "statevector")`; the statevector engine is ideal/noise-free only). Here we run the **same** protocol on both
and compare.
""")
code("""
xc = saved("engine_crosscheck.csv")
if xc is None:
    xc = ex.run_engine_crosscheck(trials=4 if QUICK_MODE else 12, save=not QUICK_MODE)
else:
    print("(loaded saved results: %d sessions per row)" % xc["trials"].iloc[0])
display(xc.round(2))
""")
md("""
**What this shows:** both simulators give the same behaviour: 0 % QBER with no Eve, about 12.5 % at `p_eve` = 0.5 and about 25 % at `p_eve` = 1.0, within sampling error.
So the choice of simulator does not change the physics - Aer is used for the noisy experiments only because `StatevectorSampler` cannot model noise.
""")

# ------------------------------------------------------------------ E1
md("""
## 7. E1 - QBER vs Eve's interception rate
**Question:** does the QBER really rise linearly as `0.25 x p_eve`?
Eve intercepts each qubit with probability `p_eve` (0 % to 100 %). For every `p_eve` we run many sessions and plot the mean with a 95 % confidence interval.
""")
code("""
E1_sessions = None
E1_summary = saved("E1_summary.csv")
if E1_summary is None:
    _, E1_summary, E1_sessions = ex.run_E1(trials=8 if QUICK_MODE else 40, save=not QUICK_MODE)
else:
    print("(loaded saved full-study results)")
pl.plot_E1(E1_summary, save=not QUICK_MODE); plt.show()
display(E1_summary[["p_eve","trials","mean_qber","sem_qber","theory_qber","alarm_rate"]].round(3))
""")
md("""
**What this shows:** the measured points sit on the theory line `QBER = 0.25 x p_eve` (the sweep includes the handbook's 0, 0.25, 0.5, 0.75 and 1.0). The curve crosses the 11 % abort line at
about `p_eve` = 44 %.
""")

# ------------------------------------------------------------------ E2
md("""
## 8. E2 - Noise vs attack: when does the alarm cry wolf, and when does Eve slip through?
Real hardware is noisy, so QBER is not zero even without a spy. We sweep **hardware noise** (0 to 10 %, applied to both gates and readout)
against **Eve's interception rate** and record how often the alarm fires.
""")
code("""
E2_summary = saved("E2_summary.csv")
if E2_summary is None:
    _, E2_summary = ex.run_E2(trials=3 if QUICK_MODE else 24, save=not QUICK_MODE)
else:
    print("(loaded saved full-study results: %d sessions per grid cell)" % E2_summary["trials"].iloc[0])
pl.plot_E2(E2_summary, save=not QUICK_MODE); plt.show()
""")
code("""
E2c = ex.classify_E2(E2_summary)
print("Cells where the alarm cries wolf (no Eve, alarm in >= 50% of sessions):")
display(E2c[E2c.status == "false alarm"][["noise","alarm_rate","mean_qber"]].round(3))
print("Cells where Eve is present but the alarm fires in < 50% of sessions (missed attack):")
display(E2c[E2c.status == "missed attack"][["noise","p_eve","alarm_rate","mean_qber"]].round(3))
""")
md("""
**What this shows:** the fixed 11 % threshold works for a quiet channel, but it has two weaknesses.
(1) **False alarms:** once hardware noise reaches roughly 6 %, the noise alone pushes the QBER towards 11 %, so an honest, spy-free
session is often aborted. (2) **Missed attacks:** a weak spy (low `p_eve`) hides below the threshold, and noise makes it even harder to
separate her from the baseline.
""")

# ------------------------------------------------------------------ E3
md("""
## 9. E3 - How many check bits do we need?
Alice and Bob reveal `k` random sifted bits. Eve is caught if **at least one** of them mismatches. Theory: for a full attack each
bit mismatches with probability 1/4, so `P(caught) = 1 - (3/4)^k`. We re-use the sifted keys from E1 and draw many random check
subsets for each `k` (no new quantum simulation is needed).
""")
code("""
E3 = saved("E3_detection_vs_k.csv")
if E3 is None:
    E3 = ex.run_E3(sessions=E1_sessions, trials=10 if QUICK_MODE else 40, save=not QUICK_MODE)
else:
    print("(loaded saved full-study results)")
pl.plot_E3(E3, save=not QUICK_MODE); plt.show()
print("Theory, full attack: k >= %d check bits for 99%% detection, k >= %d for 99.99%%." %
      (ex.k_for_detection(0.99), ex.k_for_detection(0.9999)))
""")
md("""
**What this shows:** measured detection probabilities follow `1 - (1 - 0.25 p)^k`. A full attack is caught with probability above 99 % after
only **17** check bits (and 99.99 % after **33**); a weaker attack needs more. Using about 25 % of a 256-bit sifted key (about 64 check bits)
is therefore plenty for a full attack, and it is this check size that determines how sharp the alarm is for partial attacks (next section).
""")

# ------------------------------------------------------------------ E4
md("""
## 10. E4 - The blind spot of a fixed threshold
With an 11 % threshold, an eavesdropper whose average QBER stays below 11 % does not *reliably* trigger the alarm. Since
QBER = `0.25 x p_eve`, that is any `p_eve` below `0.11 / 0.25 = 44 %`. How much of the key can such a **partial** spy learn?
(Eve "knows a bit for certain" when she intercepted that qubit **and** guessed the right basis: on average `0.5 x p_eve` of the sifted key.)
""")
code("""
E4, E4info = ex.analyze_E4(E1_summary, save=not QUICK_MODE)
pl.plot_E4(E4, save=not QUICK_MODE); plt.show()
print(E4info)
display(E4[["p_eve","alarm_rate","theory_alarm","eve_known","theory_eve_known"]].round(3))
""")
md("""
**What this shows:** the alarm is not a sharp wall at 44 %. With about 64 check bits, a spy intercepting 30 % of the qubits already knows about
15 % of the sifted key but sets off the alarm in only about 10 % of sessions. A fixed threshold therefore cannot, on its own, guarantee that
nothing leaked. Real QKD fixes this with **privacy amplification** (shrinking the key so that Eve's partial knowledge becomes worthless) - listed under Future Scope.
""")

# ------------------------------------------------------------------ E5
md("""
## 11. E5 - Research extension: an adaptive (noise-calibrated) threshold
**Idea:** instead of always using 11 %, first run a few sessions with no spy to measure the channel's *own* noise floor, then set
`threshold = baseline + z x spread` (never above 11 %). A quiet channel then gets a much tighter alarm.
We compare the fixed 11 % rule with the adaptive rule (z = 2 and z = 3) on **false-alarm rate** (no spy) and **detection rate** (spy at 20 % and 40 %).
""")
code("""
E5 = saved("E5_adaptive_threshold.csv")
if E5 is None:
    E5 = ex.run_E5(noise_grid=(0.0, 0.02, 0.04) if QUICK_MODE else (0.0, 0.02, 0.04, 0.06, 0.08),
                   calib=5 if QUICK_MODE else 15, test_clean=10 if QUICK_MODE else 30,
                   test_attack=10 if QUICK_MODE else 30, save=not QUICK_MODE)
else:
    print("(loaded saved full-study results)")
pl.plot_E5(E5, save=not QUICK_MODE); plt.show()
display(E5.round(3))
""")
md("""
**What this shows (honest reading):**
- On a **quiet channel (0-2 % noise)** the adaptive threshold detects weak spies far better than the fixed 11 % rule, with no extra false alarms in our test sessions.
- Once **noise reaches about 4 % or more**, the baseline plus margin exceeds 11 %, the 11 % cap takes over, and the two rules become identical.
  Nothing a threshold can do will help there - the channel itself is too noisy.
- **Caveats:** only 15 calibration sessions and 30 test sessions per point were used, so a false-alarm rate of "0" means "below roughly 10 %",
  not "exactly zero". This is a promising first result, not a proof.
""")

# ------------------------------------------------------------------ OTP
md("""
## 12. One-Time Pad: using the key
When the verdict is **SAFE**, Alice and Bob use the key bits with **XOR** (a One-Time Pad). A key bit is used once and never reused.
""")
code("""
msg = "QUANTUM"
key_session = run_bb84_session(N=512, p_eve=0.0, noise=None, seed=SEED)   # clean channel
cipher, used = otp_encrypt(msg, key_session.alice_key, key_session.verdict)
print("Message         :", msg)
print("Message bits    :", "".join(map(str, text_to_bits(msg)))[:56], "...")
print("Key bits used   :", "".join(map(str, used))[:56], "...")
print("Cipher bits     :", "".join(map(str, cipher))[:56], "...")
print("Bob decrypts    :", otp_decrypt(cipher, key_session.bob_key, key_session.verdict))
""")
code("""
# If Eve was caught, the demo REFUSES to encrypt - the key is discarded.
try:
    otp_encrypt(msg, attack.alice_key, attack.verdict)
except PermissionError as e:
    print("Attack session ->", e)
""")
code("""
# Honest limitation: with hardware NOISE the two keys differ in a few bits even though the verdict is SAFE.
noisy = run_bb84_session(N=512, p_eve=0.0, noise=0.02, seed=SEED)
c, _ = otp_encrypt(msg, noisy.alice_key, noisy.verdict)
print(f"Noisy channel: QBER {noisy.qber:.1%} ({noisy.verdict}), keys identical: {noisy.keys_match}")
print("Bob decrypts   :", repr(otp_decrypt(c, noisy.bob_key, noisy.verdict)), " <- a few characters are garbled")
print("Real QKD adds an ERROR-RECONCILIATION step to fix such leftover differences (see Future Scope).")
""")
md("""
**What this shows:** on a clean channel the One-Time Pad round-trips perfectly; if an intrusion is detected the key is refused; and on a noisy
channel the keys are *close but not identical*, which is why real systems need error reconciliation before encryption.
""")

# ------------------------------------------------------------------ slider
md("""
## 13. Interactive demo - the Eve slider
Drag **Eve rate** (how much of the traffic the spy intercepts) and **Noise**, press **Run**, and watch the verdict. (Widgets need a live
Colab/Jupyter session; the static cell below shows the same demo for preset values and works anywhere.)
""")
code("""
try:
    from google.colab import output
    output.enable_custom_widget_manager()
except Exception:
    pass
display(build_slider_widget())
""")
md("**Static version** (always works - three presets plus a noisy-channel case):")
code("""
for eve_pct, noise_pct in [(0, 0), (30, 0), (100, 0), (0, 4)]:
    res, s = slider_run(eve_pct, noise_pct, N=512, seed=SEED)
    print(f"--- Eve rate {eve_pct}%, noise {noise_pct}% ---")
    display(HTML(verdict_html(s)))
""")
md("""
**What this shows:** a quiet channel stays **SAFE**; a light spy may or may not be caught in a single run (see E4); a heavy spy is caught almost every time;
and a noisy channel without any spy can still be **SAFE** as long as the noise stays below the threshold.
""")

# ------------------------------------------------------------------ summary
md("## 14. Summary - key numbers from this run")
code("""
r = E1_summary.set_index("p_eve")
print("E1  mean QBER at p_eve = 0.5 : %.1f%% (theory 12.5%%)   at p_eve = 1.0 : %.1f%% (theory 25.0%%)" %
      (r.loc[0.5,"mean_qber"]*100, r.loc[1.0,"mean_qber"]*100))
n = E2_summary.set_index(["noise","p_eve"])
print("E2  noise-only alarm rate (no Eve):  " + ", ".join(
      "%d%% noise -> %d%%" % (round(nz*100), round(n.loc[(nz,0.0),"alarm_rate"]*100)) for nz in sorted(E2_summary.noise.unique())))
print("E3  checks for 99%% / 99.99%% detection of a full attack: %d / %d bits" % (ex.k_for_detection(0.99), ex.k_for_detection(0.9999)))
print("E4  at p_eve = 30%%: Eve knows %.0f%% of the key, alarm in %.0f%% of sessions" %
      (r.loc[0.3,"eve_known"]*100, r.loc[0.3,"alarm_rate"]*100))
f = E5.copy()
print("E5  adaptive vs fixed detection of a 20%% spy at 0%% / 2%% noise:  adaptive(z=2) %s  vs  fixed %s" % (
      [f"{x*100:.0f}%" for x in f[(f.rule=="adaptive z=2") & (f.noise<=0.02)]["detect_p0.2"]],
      [f"{x*100:.0f}%" for x in f[(f.rule=="fixed 11%") & (f.noise<=0.02)]["detect_p0.2"]]))
""")
md("""
### Observations & learnings
- **Theory matches experiment:** QBER follows `0.25 x p_eve` and detection follows `1 - (1 - 0.25 p)^k`.
- **A spy leaves a trace on a quantum channel** - the property that makes BB84 secure - while copying a classical signal leaves none.
- **Noise and spies look alike:** both raise the QBER, so the threshold is a trade-off between false alarms and missed attacks.
- **The alarm is statistical:** a partial spy can learn part of the key before the alarm becomes reliable, so detection alone is not enough.

### Challenges & limitations
- A simulation with a clean model: real systems use photons, fibre loss, detector dark counts and imperfect sources.
- Only the textbook **intercept-resend** attack is modelled (not photon-number-splitting, beam-splitting or collective attacks).
- The **11 %** figure is an *asymptotic* limit (very long keys); with ~64 check bits the finite-size scatter is large.
- No **error reconciliation** or **privacy amplification** - so the noisy-channel keys are not identical and Eve's partial knowledge is not erased.
- The classical channel is assumed **authenticated**; otherwise a man-in-the-middle attack is possible.
- E2 and E5 use a limited number of trials per point (see the tables), so small differences are not significant.
- Our noise model gives a ~3-4 % floor at "2 % noise", a bit higher than the handbook's quoted ~2.5 %.

### Conclusion & future scope
We built and validated a complete BB84 simulator with an automatic eavesdropper alarm, quantified the trade-offs between noise and attack,
and showed in a first experiment that a noise-calibrated threshold can detect weaker attacks on quiet channels.
**Next steps:** error reconciliation (e.g. Cascade) and privacy amplification; a decoy-state or other protocol (B92, E91);
more realistic attacks and channel loss; a larger statistical study of the adaptive threshold; running on real hardware or a photonic testbed.
""")

md("""
## 15. Acknowledgements & AI-use disclosure
- **Protocol:** C. H. Bennett and G. Brassard, "Quantum cryptography: Public key distribution and coin tossing" (1984).
- **Security bound:** P. W. Shor and J. Preskill, "Simple proof of security of the BB84 quantum key distribution protocol" (2000).
- **Reference material:** the Qiskit Textbook BB84 chapter (quantum-key-distribution notebook) and the IBM Quantum documentation, used for background and for the
  structure of `encode_message` / `measure_message` / sifting / `sample_bits`; the internship Projects Handbook (Project 14) specification.
- **Libraries:** Qiskit, Qiskit Aer, NumPy, pandas, Matplotlib, ipywidgets.
- **AI assistance:** AI tools (Claude, Antigravity) helped to write and document this code. The author ran the code, checked the outputs against theory and
  the handbook benchmarks, and is able to explain the implementation and results.
""")

nb = nbf.v4.new_notebook()
nb.cells = cells
nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
               "language_info": {"name": "python"},
               "colab": {"provenance": [], "name": "BB84_QKD_Simulator.ipynb"}}
out = os.path.join(ROOT, "notebooks", "BB84_QKD_Simulator.ipynb")
nbf.write(nb, out)
print("wrote", out, "with", len(cells), "cells")
