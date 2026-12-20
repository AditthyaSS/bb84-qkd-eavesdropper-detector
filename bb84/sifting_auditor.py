"""Classical post-processing: sifting, QBER check, verdict, and the full BB84 session."""
from dataclasses import dataclass, field
import numpy as np

from .bb84_channel import (get_backend, generate_random_bits, encode_message, measure_message)
from .eavesdropper_sim import intercept_resend
from .noise_models import normalize_noise

SECURITY_THRESHOLD = 0.11   # Shor-Preskill bound: above ~11 % QBER no secure key can be distilled


def sift_keys(alice_bases, bob_bases, alice_bits, bob_bits):
    """Basis sifting: keep only positions where Alice and Bob used the SAME basis.
    (The bases are announced publicly; the bit values never are.)  ~50 % survive."""
    keep = np.asarray(alice_bases) == np.asarray(bob_bases)
    return np.asarray(alice_bits)[keep], np.asarray(bob_bits)[keep]


def sample_bits(alice_key, bob_key, check_fraction, rng):
    """Publicly compare a random sample of the sifted key to estimate the QBER.

    The compared bits are now public (Eve knows them), so they are REMOVED from both
    keys and never used for encryption.   Returns (qber, alice_rest, bob_rest, k).
    """
    n = len(alice_key)
    if n < 2:
        raise ValueError("Sifted key too short to sample (need at least 2 bits).")
    k = int(min(max(1, round(check_fraction * n)), n - 1))
    idx = rng.choice(n, size=k, replace=False)
    qber = float(np.mean(alice_key[idx] != bob_key[idx]))
    keep = np.ones(n, dtype=bool)
    keep[idx] = False
    return qber, alice_key[keep], bob_key[keep], k


def security_verdict(qber, threshold=SECURITY_THRESHOLD):
    """The intrusion alarm."""
    return "INTRUSION" if qber > threshold else "SAFE"


@dataclass
class SessionResult:
    N: int
    p_eve: float
    noise_gate: float
    noise_readout: float
    sifted_len: int
    check_bits: int
    qber: float
    threshold: float
    verdict: str
    final_key_len: int
    keys_match: bool
    eve_known_fraction: float       # share of sifted bits Eve learned with certainty
    seed: object = None
    alice_key: np.ndarray = field(default=None, repr=False)     # final secret key (check bits removed)
    bob_key: np.ndarray = field(default=None, repr=False)
    alice_sifted: np.ndarray = field(default=None, repr=False)  # sifted key BEFORE sampling
    bob_sifted: np.ndarray = field(default=None, repr=False)
    alice_bits: np.ndarray = field(default=None, repr=False)
    alice_bases: np.ndarray = field(default=None, repr=False)
    bob_bases: np.ndarray = field(default=None, repr=False)
    bob_bits: np.ndarray = field(default=None, repr=False)


def run_bb84_session(N=256, p_eve=0.0, noise=None, check_fraction=0.25,
                     threshold=SECURITY_THRESHOLD, seed=None, engine="aer"):
    """One complete BB84 session:  Alice -> (Eve) -> Bob -> sift -> QBER -> verdict.
    engine: "aer" (default, supports noise) or "statevector" (Qiskit StatevectorSampler, ideal only)."""
    rng = np.random.default_rng(seed)
    backend = get_backend(noise, engine)
    p_gate, p_readout = normalize_noise(noise)

    # 1. Alice picks random bits and random bases, then encodes them as qubits.
    alice_bits = generate_random_bits(N, rng)
    alice_bases = generate_random_bits(N, rng)
    circuits = encode_message(alice_bits, alice_bases)

    # 2. The quantum channel: Eve may intercept a fraction p_eve of the qubits.
    eve_log = None
    if p_eve > 0:
        circuits, eve_log = intercept_resend(circuits, p_eve, rng, backend)

    # 3. Bob picks random bases and measures (shots=1, one batch).
    bob_bases = generate_random_bits(N, rng)
    bob_bits = measure_message(circuits, bob_bases, backend, seed=int(rng.integers(0, 2**31 - 1)))

    # 4. Public discussion: sift, sample, verdict.
    a_sift, b_sift = sift_keys(alice_bases, bob_bases, alice_bits, bob_bits)
    qber, a_key, b_key, k = sample_bits(a_sift, b_sift, check_fraction, rng)
    verdict = security_verdict(qber, threshold)

    eve_known = 0.0
    if eve_log is not None:
        keep = alice_bases == bob_bases
        known = eve_log.intercepted & (eve_log.eve_bases == alice_bases)
        eve_known = float(known[keep].mean()) if keep.any() else 0.0

    return SessionResult(
        N=N, p_eve=float(p_eve), noise_gate=p_gate, noise_readout=p_readout,
        sifted_len=len(a_sift), check_bits=k, qber=qber, threshold=threshold, verdict=verdict,
        final_key_len=len(a_key), keys_match=bool(np.array_equal(a_key, b_key)),
        eve_known_fraction=eve_known, seed=seed,
        alice_key=a_key, bob_key=b_key, alice_sifted=a_sift, bob_sifted=b_sift,
        alice_bits=alice_bits, alice_bases=alice_bases, bob_bases=bob_bases, bob_bits=bob_bits)
