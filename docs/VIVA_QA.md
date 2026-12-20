# Viva Q&A (plain-English answers)

1. **What problem does BB84 solve?** Sharing a secret key so that a spy is *detected*, even by a future quantum computer.
2. **Why is a normal wire not enough?** A spy can copy the signal and leave no trace; also RSA-type maths falls to Shor's algorithm.
3. **Why quantum?** A qubit can't be copied (no-cloning) and measuring it can disturb it - so spying leaves a trace.
4. **What are Z and X bases?** Two ways to encode a bit: |0>,|1> (Z) and |+>,|-> (X). They are incompatible: measuring in the wrong one gives a 50/50 result.
5. **What do the X and H gates do here?** X flips |0> to |1> (bit 1). H rotates between the Z and X bases.
6. **Why two bases instead of one?** With one basis Eve could measure everything with no error. Two bases force her to guess, and wrong guesses cause errors.
7. **What is sifting?** Alice and Bob announce their bases (not bits) and keep only the positions where they matched - about half.
8. **Why is announcing bases safe?** Knowing the basis doesn't reveal the bit, and it is announced after Bob has measured.
9. **What is QBER?** The fraction of mismatched bits in the publicly compared sample.
10. **Why 25 % for a full attack?** Eve guesses the wrong basis 50 % of the time; then Bob errs 50 % of the time: 0.5 x 0.5 = 0.25.
11. **Why 0.25 x p_eve for partial attacks?** Only the intercepted fraction p_eve can cause errors.
12. **What is the 11 % threshold?** The Shor-Preskill bound: above it no provably secret key can be distilled, so Alice and Bob abort.
13. **Why shots = 1?** One qubit carries one key bit; many copies of one qubit would violate the no-cloning idea and let Eve split the beam unnoticed.
14. **Why remove the check bits?** They were announced publicly, so Eve knows them.
15. **How does Eve attack here?** Intercept-resend: measure in a random basis and re-send what she saw.
16. **Why is Eve in the code if the project is defensive?** To test the alarm - like a test fire for a smoke detector.
17. **How do you tell noise from an attack?** You can't from one number: both raise QBER. We study the trade-off (E2): noise >= ~6 % causes false alarms.
18. **What did E1 show?** Measured QBER sits on the line 0.25 x p_eve (12.3 % at 0.5, 25.6 % at 1.0).
19. **What did E3 show?** Detection probability follows 1-(0.75)^k: 17 check bits give 99 % for a full attack, 33 give 99.99 %.
20. **What is the blind spot (E4)?** A partial spy (e.g. 30 %) learns ~15 % of the key but triggers the alarm in only ~10 % of sessions. Fix: privacy amplification.
21. **What did E5 test?** A threshold calibrated on the channel's own noise. It detects weak spies far better when noise <= 2 %; at >= 4 % noise the 11 % cap makes it identical.
22. **Can you claim the adaptive threshold is proven?** No - 15 calibration and 30 test sessions per point; a "0 false alarms in 30" only means below ~10 %.
23. **Why do the keys differ under noise?** Noise flips a few bits; real QKD adds error reconciliation (e.g. Cascade) and privacy amplification.
24. **What is a One-Time Pad?** XOR the message with a random key as long as the message, used once. The demo refuses to run if the verdict is INTRUSION.
25. **Why does your noisy floor (3.6 %) differ from the handbook's ~2.5 %?** We stack 2 % gate depolarizing and 2 % readout error; the handbook doesn't state its model. Decisions still match.
26. **What assumption does BB84 make about the classical channel?** It must be authenticated, otherwise a man-in-the-middle attack is possible.
27. **Limitations of your simulation?** Ideal qubits, no loss/dark counts, only intercept-resend, finite-size effects, no reconciliation/privacy amplification.
28. **What would you do next?** Error reconciliation + privacy amplification, decoy states, B92/E91, realistic loss, hardware test.
29. **What could be novel/patentable?** A noise-calibrated adaptive abort threshold (needs a larger study first).
30. **How do you know the code works?** 32 tests (unit + statistical), the handbook benchmark table, and theory-vs-experiment plots.
31. **Why Aer and not StatevectorSampler?** Only Aer can apply a noise model. We support both and showed on the ideal channel that they agree (0 % / ~13 % / ~25 % QBER at p_eve = 0 / 0.5 / 1.0).
