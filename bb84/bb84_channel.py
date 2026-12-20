"""Alice's encoder and Bob's receiver (the quantum part of BB84).

Basis convention used everywhere in this project:
    basis 0 = Z basis  (states |0>, |1>)
    basis 1 = X basis  (states |+>, |->)
"""
import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

from .noise_models import make_noise_model, normalize_noise

_BACKENDS = {}  # cache so we do not rebuild the simulator for every session


STATEVECTOR = "statevector"   # sentinel: use Qiskit's StatevectorSampler (ideal, noise-free) instead of Aer


def get_backend(noise=None, engine="aer"):
    """Return the simulator used to run circuits.

    engine="aer"          -> AerSimulator (supports the noise model). Cached per noise level.
    engine="statevector"  -> Qiskit StatevectorSampler (the primitive named in the handbook); ideal only.
    """
    p_gate, p_readout = normalize_noise(noise)
    if engine == "statevector":
        if p_gate != 0.0 or p_readout != 0.0:
            raise ValueError("StatevectorSampler is noise-free; use engine='aer' for noisy runs.")
        return STATEVECTOR
    key = (round(p_gate, 6), round(p_readout, 6))
    if key not in _BACKENDS:
        if p_gate == 0.0 and p_readout == 0.0:
            _BACKENDS[key] = AerSimulator()
        else:
            _BACKENDS[key] = AerSimulator(noise_model=make_noise_model(p_gate, p_readout))
    return _BACKENDS[key]


def generate_random_bits(n, rng):
    """n random bits (0/1). Used for Alice's bits and for ALL random basis choices."""
    return rng.integers(0, 2, n)


def encode_message(bits, bases):
    """Alice's encoder: one 1-qubit circuit per bit.

    Z basis: bit 0 -> |0>,  bit 1 -> |1>  (X gate)
    X basis: bit 0 -> |+>,  bit 1 -> |->  (X gate, then H gate)
    """
    circuits = []
    for bit, basis in zip(bits, bases):
        qc = QuantumCircuit(1, 1)
        if bit == 1:
            qc.x(0)          # flip |0> to |1>
        if basis == 1:
            qc.h(0)          # rotate into the X basis: |0>->|+>, |1>->|->
        circuits.append(qc)
    return circuits


def measure_message(circuits, bases, backend, seed=None):
    """Bob's receiver: measure every qubit in the chosen basis.

    * If the basis is X we first apply H, which rotates X-basis states back to the Z
      basis so an ordinary Z measurement can read them.
    * IMPORTANT: shots=1 per qubit. In real QKD one qubit carries one key bit - you can
      never send 1,024 copies of the same qubit (no-cloning!). All N circuits are run as
      ONE batched call, which is much faster than a Python loop of separate runs.
    """
    to_run = []
    for qc, basis in zip(circuits, bases):
        qc = qc.copy()
        if basis == 1:
            qc.h(0)
        qc.measure(0, 0)
        to_run.append(qc)
    if isinstance(backend, str) and backend == STATEVECTOR:
        # Handbook variant: one batched StatevectorSampler call, shots=1 per circuit.
        from qiskit.primitives import StatevectorSampler
        result = StatevectorSampler(seed=seed).run(to_run, shots=1).result()
        return np.array([int(next(iter(result[i].data.c.get_counts()))) for i in range(len(to_run))])
    result = backend.run(to_run, shots=1, memory=True, seed_simulator=seed).result()
    return np.array([int(result.get_memory(i)[0]) for i in range(len(to_run))])


def basis_state_circuits():
    """The four BB84 states, for drawing: returns {label: circuit}."""
    labels = {(0, 0): "|0\u27e9  (bit 0, Z basis)", (1, 0): "|1\u27e9  (bit 1, Z basis)",
              (0, 1): "|+\u27e9  (bit 0, X basis)", (1, 1): "|\u2212\u27e9  (bit 1, X basis)"}
    return {lab: encode_message([b], [s])[0] for (b, s), lab in labels.items()}
