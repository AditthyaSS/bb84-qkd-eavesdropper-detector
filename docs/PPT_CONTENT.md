# PPT content - 12 required sections (all numbers are measured; see results/data)

Suggested: 16:9, one idea per slide, large fonts, figures from `results/figures/`.

## 1. Project Title
**BB84 Quantum Key Distribution & Eavesdropper Detector** - a Qiskit simulation, with a study of noise vs attack.
*Speaker notes:* Quantum Computing Virtual Internship, Project 14.

## 2. Project Level
Intermediate (handbook Project 14) with a research-oriented extension (E1-E5).

## 3. Problem Statement
- RSA / Diffie-Hellman / ECC can be broken by Shor's algorithm on a future quantum computer ("harvest now, decrypt later").
- On a classical cable a spy copies the signal and leaves **no trace**.
- Goal: create a shared secret key where **any spy is detected automatically**.

## 4. Project Overview
- Simulates Alice -> (Eve) -> Bob with one-qubit circuits, sifting, QBER check, SAFE/INTRUSION verdict, One-Time Pad.
- Eve is a *test attacker* that proves the alarm works.
- Research: how well does the alarm separate noise from attack? How many check bits? What can a partial spy learn? Can an adaptive threshold help?
- Extra feature: interactive **Eve slider**.

## 5. Quantum Computing Concepts Used
Qubit & measurement collapse; X gate (bit flip); H gate (basis change); Z basis |0>,|1> and X basis |+>,|->;
incompatible bases; **no-cloning theorem**; basis sifting; intercept-resend attack; **QBER**; Shor-Preskill ~11 % bound;
depolarizing and readout noise; One-Time Pad.

## 6. Tools and Technologies
Python 3.12, Qiskit 2.x, Qiskit Aer (simulator + noise model), Qiskit StatevectorSampler (cross-check), NumPy, pandas, Matplotlib, ipywidgets, pytest, Google Colab, GitHub.

## 7. Methodology / Implementation
1. Alice: random bits + random bases -> `encode_message` (X then H).
2. Channel: Eve intercepts a fraction `p_eve`, measures in a random basis, re-sends.
3. Bob: random bases -> `measure_message` (H if X basis, measure), **shots=1**, one batched run.
4. Sift: keep positions where bases match (~50 %).
5. Sample 25 % of sifted bits -> QBER; **remove check bits** from the key.
6. Verdict: QBER > 11 % -> INTRUSION, else SAFE; then One-Time Pad.
7. Monte Carlo experiments (benchmark, E1-E5), fixed seeds, 32 tests.

## 8. Code
Show short snippets (one per slide, with comments): `encode_message`, `measure_message`, `intercept_resend`, `sift_keys` + `sample_bits`, `run_bb84_session`.
Full code: GitHub link + Colab link.

## 9. Results and Outputs  (use these figures)
- `01_bb84_state_circuits.png`, `02_bob_measurement_circuits.png` - circuits
- `03_sifting_table.png` - sifting table
- `04_session_verdict_clean.png` (SAFE) and `04_session_verdict_attack.png` (INTRUSION)
- `10_benchmark_table.png` - matches handbook: 0.0 / 12.0 / 24.7 / 3.6 / 27.6 % vs ~0 / 12.5 / 25 / 2.5 / 26.8 %
- `05_E1_qber_vs_eve.png` - QBER follows 0.25 x p_eve (6.2 % at 0.25, 12.3 % at 0.5, 18.9 % at 0.75, 25.6 % at 1.0)
- Notebook section 6.1 table - AerSimulator vs StatevectorSampler give the same QBERs
- `06_E2_noise_vs_attack_heatmap.png`, `07_E3_detection_vs_checkbits.png`, `08_E4_blind_spot.png`, `09_E5_adaptive_threshold.png`
- One-Time Pad screenshot from the notebook; Eve-slider screenshot.

## 10. Observations and Learnings
- Theory matches experiment: QBER = 0.25 x p_eve; detection = 1-(1-0.25p)^k (17 bits -> 99 %, 33 bits -> 99.99 % for a full attack).
- Noise alone causes false alarms: 0 % at <= 2 % noise, 38 % at 6 %, 75 % at 8 %, 88 % at 10 %.
- **Blind spot:** at p_eve = 30 %, Eve knows ~15 % of the key but the alarm fires in only ~10 % of sessions.
- **Adaptive threshold:** on quiet channels it detects a 20 % spy in 97 % of sessions vs 0 % for fixed 11 % (0 % noise); at >= 4 % noise both are identical.
- Under noise the two keys differ slightly -> error reconciliation is needed.

## 11. Challenges and Limitations
Simulation only (no photon loss/dark counts); only intercept-resend attack; 11 % is an asymptotic bound (finite-size scatter with ~64 check bits);
no error reconciliation / privacy amplification; authenticated classical channel assumed; limited trials in E2/E5.
Challenge solved: separating noise from attack; single-session scatter (+/-5 %) -> averaged over many sessions.

## 12. Conclusion and Future Scope
BB84 turns "a spy leaves no trace" into "a spy always leaves a trace", validated against the handbook.
Future: error reconciliation (Cascade), privacy amplification, decoy-state BB84 / B92 / E91, realistic attacks & channel loss, larger adaptive-threshold study, hardware/photonic test.
Patent-style idea to discuss: a noise-calibrated adaptive abort threshold.
