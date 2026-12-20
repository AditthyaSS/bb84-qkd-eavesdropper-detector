# BB84 Quantum Key Distribution & Eavesdropper Detector

**Quantum Computing Virtual Internship - Project 14 (Intermediate level, research-oriented extension)**
A Qiskit simulation of the BB84 protocol that shows a spy (Eve) always leaves a measurable trace on a quantum channel,
quantifies how well the alarm separates *noise* from *attack*, and tests a noise-calibrated threshold.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/AditthyaSS/bb84-qkd-eavesdropper-detector/blob/main/notebooks/BB84_QKD_Simulator.ipynb)

> Replace `AditthyaSS` in this badge (and in `tools/build_notebook.py`) after you push the repo.

## 1. The problem and the idea (plain English)

* **Problem.** Today's key exchange (RSA, Diffie-Hellman, ECC) relies on maths a future quantum computer (Shor's algorithm) can break. On an
  ordinary cable a spy can also copy the signal and leave **no trace**.
* **BB84 idea.** Alice sends qubits in one of two incompatible bases (Z or X). By the *no-cloning theorem* Eve cannot copy a qubit, and
  measuring in the wrong basis disturbs it. Alice and Bob publicly compare a sample of their key; the error fraction is the **QBER**.
  No spy -> about 0 %. Spy on every qubit -> about 25 %. Above **11 %** they abort.
* **Eve is a test attacker.** She is in the code only to prove the alarm works (like a test fire for a smoke detector).

## 2. What is in this repo

| Path | What it is |
|---|---|
| `bb84/bb84_channel.py` | Alice's encoder `encode_message`, Bob's receiver `measure_message` (Qiskit, `shots=1`, batched) |
| `bb84/eavesdropper_sim.py` | Eve: intercept-resend attack with interception rate `p_eve` |
| `bb84/sifting_auditor.py` | `sift_keys`, `sample_bits` (QBER, check bits removed), `security_verdict`, full `run_bb84_session` |
| `bb84/noise_models.py` | Depolarizing gate error + readout error (Aer noise model) |
| `bb84/otp.py` | One-Time Pad encryption/decryption (refuses if INTRUSION or key too short) |
| `bb84/experiments.py` | Monte Carlo experiments: benchmark, E1-E5 |
| `bb84/plotting.py`, `bb84/demo.py` | all figures; the Eve-slider logic and widget |
| `main.py` | command-line runner |
| `notebooks/BB84_QKD_Simulator.ipynb` | self-contained Colab notebook (screenshot-ready outputs, Eve slider) |
| `tests/test_bb84.py` | 32 pytest tests (unit + statistical) |
| `results/` | `figures/` (PNG), `data/` (CSV of every experiment) |
| `docs/` | `PPT_CONTENT.md`, `VIVA_QA.md`, `SCREENSHOT_CHECKLIST.md` |
| `tools/` | `build_notebook.py`, `make_figures.py` |

## 3. Quick start

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py demo --p-eve 0.0 --N 512 --seed 42      # clean session -> SAFE
python main.py demo --p-eve 1.0 --N 512 --seed 42      # with Eve      -> INTRUSION
python main.py demo --p-eve 1.0 --engine statevector   # same, on Qiskit's StatevectorSampler
python -m pytest -q                                    # 32 tests
python main.py experiments --quick                     # fast version of all experiments (~3 min)
python main.py experiments                             # full study (~13 min on one core; use --jobs 4 for more cores)
python tools/make_figures.py                           # redraw all figures from results/data/*.csv
```

**On Google Colab:** (if the first cell shows `externally-managed-environment`, run `!pip install -q --break-system-packages qiskit qiskit-aer ipywidgets pylatexenc pandas` instead - the notebook already tries this automatically) upload `notebooks/BB84_QKD_Simulator.ipynb` (or open it from GitHub), then *Runtime -> Run all*.
In the default `QUICK_MODE` it runs in about 3-4 minutes. The `results/data/*.csv` files that ship with the repo let the
notebook display the saved full-study results (`USE_SAVED_RESULTS = True`); in a fresh Colab without those files it simply simulates.
Set `QUICK_MODE = False` to run the full study live.

## 4. Results (all numbers come from the runs saved in `results/data/`)

**Validation against the handbook reference table** (N = 512, 30 sessions per scenario, mean +/- standard error):

| Scenario | Measured QBER | Handbook | Action |
|---|---|---|---|
| Ideal channel | 0.0 % | 0.0 % | ACCEPT (matches) |
| Partial Eve, p_eve = 0.5 | 12.0 % +/- 0.7 | ~12.5 % | ABORT (matches) |
| Full intercept-resend | 24.7 % +/- 1.0 | ~25.0 % | ABORT (matches) |
| 2 % noise, no Eve | 3.6 % +/- 0.5 | ~2.5 % | ACCEPT (matches) |
| 2 % noise + full attack | 27.6 % +/- 1.0 | ~26.8 % | ABORT (matches) |

**Simulators.** The default engine is `AerSimulator` (needed for the noise model). The handbook's `StatevectorSampler` is also supported (`run_bb84_session(..., engine="statevector")`, ideal channel only) and a cross-check (`results/data/engine_crosscheck.csv`) shows both give the same QBERs (0 % / ~13 % / ~25 % at p_eve = 0 / 0.5 / 1.0).

Our noise model stacks a 2 % depolarizing gate error and a 2 % readout error, so its noise floor (3.6 %) is slightly above the handbook's quoted ~2.5 %;
the handbook does not state its noise model. The protocol decisions all agree.

| Experiment | Question | Finding |
|---|---|---|
| **E1** (40 sessions/point, 13 points incl. the handbook's 0.25 and 0.75) | Does QBER follow `0.25 x p_eve`? | Yes: 6.2 % at p_eve = 0.25, 12.3 % at 0.5, 18.9 % at 0.75, 25.6 % at 1.0 (theory 6.25 / 12.5 / 18.75 / 25.0). |
| **E2** (24 sessions/cell) | Noise vs attack | No-spy alarm rate: 0 % at <= 2 % noise, 4 % at 4 %, 38 % at 6 %, 75 % at 8 %, 88 % at 10 %. With a quiet channel, a spy at p_eve <= 0.2 is never flagged. |
| **E3** | How many check bits? | Measured detection follows `1-(1-0.25p)^k`. Full attack: 99 % needs 17 bits, 99.99 % needs 33. |
| **E4** | Blind spot of a fixed 11 % threshold | At p_eve = 0.3 Eve knows 14.6 % of the sifted key for certain, yet the alarm fires in only 10 % of sessions (about 64 check bits). |
| **E5** (30 test sessions/point) | Adaptive threshold | On quiet channels (0-2 % noise) the adaptive rule detects weak spies much better (20 % spy: 97 % vs 0 % at 0 % noise; 50 % vs 27 % at 2 %). At >= 4 % noise the 11 % cap makes both rules identical. |

Figures are in `results/figures/` (E1 `05_`, E2 `06_`, E3 `07_`, E4 `08_`, E5 `09_`, benchmark `10_`).

## 5. Reproducibility
Fixed seeds (`np.random.default_rng(seed)` + Aer `seed_simulator`) reproduce every session exactly. Experiment seeds are derived deterministically from the
parameter grid. E2 was run in two batches of 12 trials (`--e2-offset 12 --e2-append`), which is identical to one run of 24.
Tested with Python 3.12, Qiskit 2.6, Qiskit Aer 0.18.

## 6. Limitations (honest list)
* It is a simulation of ideal single qubits - no photon loss, dark counts, imperfect sources or fibre.
* Only the textbook **intercept-resend** attack is modelled.
* The 11 % figure is an *asymptotic* bound; with ~64 check bits the finite-size scatter is large (see E4).
* **No error reconciliation or privacy amplification**: under noise Alice's and Bob's keys differ in a few bits (the notebook shows the garbled One-Time-Pad
  decryption), and a partial spy's knowledge is not erased.
* The classical channel is assumed authenticated.
* E2/E5 use limited trials per point; small differences are not significant, and an observed false-alarm rate of 0 out of 30 means "below roughly 10 %".

## 7. Future scope
Error reconciliation (Cascade) and privacy amplification; decoy-state BB84, B92, E91; more realistic attacks and loss; a larger study of adaptive thresholds
(with proper confidence intervals); a photonic or hardware experiment.

## 8. Acknowledgements and AI-use disclosure
* C. H. Bennett and G. Brassard, *Quantum cryptography: Public key distribution and coin tossing* (1984).
* P. W. Shor and J. Preskill, *Simple proof of security of the BB84 quantum key distribution protocol* (2000).
* Qiskit Textbook BB84 chapter and IBM Quantum documentation (background and the structure of the encode/measure/sift/sample steps), and the internship
  Projects Handbook (Project 14 specification).
* Libraries: Qiskit, Qiskit Aer, NumPy, pandas, Matplotlib, ipywidgets, pytest.
* **AI assistance:** AI tools (Claude, Antigravity) helped write and document this code. The author ran the code, checked results against theory and the
  handbook benchmarks, and can explain the implementation and results.

## License
MIT - see `LICENSE`.
