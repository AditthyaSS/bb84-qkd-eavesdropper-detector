"""Unit + statistical tests for the BB84 simulator.

Statistical tolerances are based on the binomial standard error: one session checks about
60 bits, so its QBER has sd ~ sqrt(q(1-q)/60); the mean of M sessions has sd/sqrt(M).
We allow ~4 standard errors so the tests essentially never fail by bad luck.
"""
import numpy as np
import pytest
from qiskit.quantum_info import Statevector

from bb84.bb84_channel import encode_message, measure_message, get_backend
from bb84.sifting_auditor import (sift_keys, sample_bits, security_verdict, run_bb84_session)
from bb84.otp import otp_encrypt, otp_decrypt, text_to_bits, bits_to_text
from bb84.noise_models import normalize_noise
from bb84.demo import slider_run
from bb84.experiments import theory_detection, k_for_detection, binomial_alarm_probability, adaptive_threshold


def mean_qber(p_eve, noise=None, sessions=25, N=512, seed0=0):
    return np.mean([run_bb84_session(N, p_eve, noise, seed=seed0 + s).qber for s in range(sessions)])


# ---------------------------------------------------------------- encoder
@pytest.mark.parametrize("bit,basis,expected", [
    (0, 0, [1, 0]),
    (1, 0, [0, 1]),
    (0, 1, [1 / np.sqrt(2), 1 / np.sqrt(2)]),
    (1, 1, [1 / np.sqrt(2), -1 / np.sqrt(2)]),
])
def test_encoder_prepares_correct_states(bit, basis, expected):
    qc = encode_message([bit], [basis])[0]
    sv = Statevector.from_instruction(qc)
    assert np.allclose(sv.data, expected)


# ---------------------------------------------------------------- measurement
def test_same_basis_is_deterministic():
    rng = np.random.default_rng(0)
    bits = rng.integers(0, 2, 200); bases = rng.integers(0, 2, 200)
    got = measure_message(encode_message(bits, bases), bases, get_backend(None), seed=1)
    assert np.array_equal(got, bits)


def test_cross_basis_is_random_5050():
    n = 2000
    bits = np.zeros(n, dtype=int); a = np.zeros(n, dtype=int); b = np.ones(n, dtype=int)  # Alice Z, Bob X
    got = measure_message(encode_message(bits, a), b, get_backend(None), seed=2)
    frac = got.mean()
    assert abs(frac - 0.5) < 4 * np.sqrt(0.25 / n)


# ---------------------------------------------------------------- sifting & sampling
def test_sifting_keeps_only_matching_bases_about_half():
    rng = np.random.default_rng(3)
    n = 4000
    ab = rng.integers(0, 2, n); aB = rng.integers(0, 2, n); bB = rng.integers(0, 2, n); bb = rng.integers(0, 2, n)
    a, b = sift_keys(aB, bB, ab, bb)
    assert len(a) == len(b) == int(np.sum(aB == bB))
    assert abs(len(a) / n - 0.5) < 4 * np.sqrt(0.25 / n)


def test_check_bits_are_removed_from_final_key():
    rng = np.random.default_rng(4)
    a = rng.integers(0, 2, 200); b = a.copy()
    qber, a2, b2, k = sample_bits(a, b, 0.25, rng)
    assert k == 50 and len(a2) == len(b2) == 150 and qber == 0.0


def test_sample_bits_rejects_tiny_keys():
    with pytest.raises(ValueError):
        sample_bits(np.array([1]), np.array([1]), 0.25, np.random.default_rng(0))


def test_session_final_length_is_sifted_minus_check_bits():
    r = run_bb84_session(256, 0.0, seed=5)
    assert r.final_key_len == r.sifted_len - r.check_bits == len(r.alice_key)


def test_verdict_threshold():
    assert security_verdict(0.109) == "SAFE"
    assert security_verdict(0.111) == "INTRUSION"


# ---------------------------------------------------------------- full protocol
def test_ideal_session_is_perfect():
    r = run_bb84_session(512, 0.0, seed=6)
    assert r.qber == 0.0 and r.keys_match and r.verdict == "SAFE"
    assert 200 < r.sifted_len < 312          # ~256 expected


def test_full_attack_gives_about_25_percent():
    m = mean_qber(1.0, sessions=25, seed0=100)
    assert abs(m - 0.25) < 0.04              # SE of mean ~ 0.011 -> 0.04 is ~3.6 SE


def test_half_attack_gives_about_12_5_percent():
    m = mean_qber(0.5, sessions=25, seed0=200)
    assert abs(m - 0.125) < 0.04


def test_full_attack_is_flagged_intrusion_nearly_always():
    verdicts = [run_bb84_session(512, 1.0, seed=300 + s).verdict for s in range(20)]
    assert verdicts.count("INTRUSION") >= 19


def test_noise_alone_gives_small_but_nonzero_qber_below_threshold():
    m = mean_qber(0.0, noise=0.02, sessions=25, seed0=400)
    assert 0.0 < m < 0.11


def test_noise_plus_full_attack_is_aborted():
    r = [run_bb84_session(512, 1.0, 0.02, seed=500 + s).verdict for s in range(10)]
    assert r.count("INTRUSION") >= 9


def test_eve_knows_about_half_the_key_at_full_attack():
    f = np.mean([run_bb84_session(512, 1.0, seed=600 + s).eve_known_fraction for s in range(10)])
    assert abs(f - 0.5) < 0.06


def test_same_seed_reproduces_exactly():
    a = run_bb84_session(256, 0.7, 0.02, seed=7); b = run_bb84_session(256, 0.7, 0.02, seed=7)
    assert a.qber == b.qber and np.array_equal(a.alice_key, b.alice_key) and np.array_equal(a.bob_key, b.bob_key)


# ---------------------------------------------------------------- one-time pad
def test_text_bit_roundtrip():
    assert bits_to_text(text_to_bits("QUANTUM")) == "QUANTUM"


def test_otp_roundtrip_with_safe_key():
    r = run_bb84_session(512, 0.0, seed=8)
    ct, used = otp_encrypt("QUANTUM", r.alice_key, r.verdict)
    assert otp_decrypt(ct, r.bob_key, r.verdict) == "QUANTUM"
    assert bits_to_text(ct) != "QUANTUM"


def test_otp_refuses_intrusion_key():
    r = run_bb84_session(512, 1.0, seed=9)
    assert r.verdict == "INTRUSION"
    with pytest.raises(PermissionError):
        otp_encrypt("HI", r.alice_key, r.verdict)


def test_otp_refuses_short_key():
    with pytest.raises(ValueError):
        otp_encrypt("THIS MESSAGE IS FAR TOO LONG", np.zeros(10, dtype=int), "SAFE")


# ---------------------------------------------------------------- helpers / slider / theory
def test_normalize_noise():
    assert normalize_noise(None) == (0.0, 0.0)
    assert normalize_noise(0.02) == (0.02, 0.02)
    assert normalize_noise((0.01, 0.03)) == (0.01, 0.03)


def test_slider_logic_runs_and_reports():
    res, s = slider_run(100, 0, 128, seed=1)
    assert s["verdict"] in ("SAFE", "INTRUSION") and s["theory_qber"] == 0.25
    res0, s0 = slider_run(0, 0, 128, seed=1)
    assert s0["verdict"] == "SAFE" and s0["qber"] == 0.0


def test_detection_theory_numbers():
    assert abs(theory_detection(50, 1.0) - (1 - 0.75 ** 50)) < 1e-12
    assert k_for_detection(0.99) == 17 and k_for_detection(0.9999) == 33


def test_binomial_alarm_is_monotone_in_eve_rate():
    vals = [binomial_alarm_probability(p, 64) for p in (0.0, 0.25, 0.5, 0.75, 1.0)]
    assert vals == sorted(vals) and vals[0] == 0.0 and vals[-1] > 0.99


def test_adaptive_threshold_never_looser_than_fixed():
    assert adaptive_threshold([0.3, 0.35, 0.4], 60) <= 0.11
    assert adaptive_threshold([0.0, 0.0, 0.0], 60) == 0.0


# ---------------------------------------------------------------- StatevectorSampler engine + sweep grid
def test_statevector_engine_ideal_session_is_perfect():
    r = run_bb84_session(256, 0.0, seed=11, engine="statevector")
    assert r.qber == 0.0 and r.keys_match and r.verdict == "SAFE"


def test_statevector_engine_full_attack_gives_about_25_percent():
    m = np.mean([run_bb84_session(512, 1.0, seed=700 + s, engine="statevector").qber for s in range(20)])
    assert abs(m - 0.25) < 0.05


def test_statevector_engine_rejects_noise():
    with pytest.raises(ValueError):
        run_bb84_session(64, 0.0, noise=0.02, engine="statevector")


def test_e1_grid_contains_handbook_points():
    from bb84.experiments import P_GRID_E1
    for p in (0.0, 0.25, 0.5, 0.75, 1.0):
        assert p in P_GRID_E1
