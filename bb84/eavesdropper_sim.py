"""Eve, the test attacker: the textbook intercept-resend attack.

Eve exists only to prove that the alarm works (like lighting a test fire to check a
smoke detector).  She cannot copy a qubit (no-cloning theorem), so to learn anything
she must MEASURE it - and measuring in the wrong basis destroys the original state.
"""
from dataclasses import dataclass
import numpy as np

from .bb84_channel import encode_message, measure_message, generate_random_bits


@dataclass
class EveLog:
    intercepted: np.ndarray   # True where Eve touched the qubit
    eve_bases: np.ndarray     # basis Eve guessed for each qubit
    eve_bits: np.ndarray      # what Eve measured


def intercept_resend(circuits, p_eve, rng, backend):
    """Intercept each qubit with probability p_eve; measure it in a random basis and
    re-send a fresh qubit prepared in what she saw.

    Why this leaves a trace: if Eve guesses the SAME basis as Alice (50 %), she reads the
    bit correctly and re-sends the identical state - no damage.  If she guesses the WRONG
    basis (50 %), her measurement collapses the qubit into a state of the wrong basis, so
    when Bob later measures in Alice's basis his answer is random (wrong 50 % of the time).
    Net effect on bits where Alice and Bob agree on a basis:  0.5 * 0.5 = 25 % errors.
    """
    n = len(circuits)
    intercepted = rng.random(n) < p_eve
    eve_bases = generate_random_bits(n, rng)
    seed = int(rng.integers(0, 2**31 - 1))
    eve_bits = measure_message(circuits, eve_bases, backend, seed=seed)  # shots=1, batched

    resent = encode_message(eve_bits, eve_bases)       # Eve's fresh replacement qubits
    new_circuits = [resent[i] if intercepted[i] else circuits[i] for i in range(n)]
    return new_circuits, EveLog(intercepted, eve_bases, eve_bits)
