"""Hardware-noise helpers.

Real quantum hardware is imperfect: gates slightly disturb the qubit and the
final measurement sometimes reads the wrong value.  We model both with
- a depolarizing error on the single-qubit gates (X and H), and
- a symmetric readout (measurement) error.
"""
from qiskit_aer.noise import NoiseModel, depolarizing_error, ReadoutError


def normalize_noise(noise):
    """Turn the user-friendly `noise` argument into (p_gate, p_readout).

    noise may be:  None -> (0, 0);  a float x -> (x, x);  a tuple (p_gate, p_readout).
    """
    if noise is None:
        return (0.0, 0.0)
    if isinstance(noise, (int, float)):
        return (float(noise), float(noise))
    p_gate, p_readout = noise
    return (float(p_gate), float(p_readout))


def make_noise_model(p_gate=0.02, p_readout=0.02):
    """Build an Aer NoiseModel with depolarizing gate error + symmetric readout error."""
    model = NoiseModel()
    # Every X or H gate flips/scrambles the qubit with probability p_gate.
    model.add_all_qubit_quantum_error(depolarizing_error(p_gate, 1), ["x", "h"])
    # Every measurement reports the wrong bit with probability p_readout.
    model.add_all_qubit_readout_error(
        ReadoutError([[1 - p_readout, p_readout], [p_readout, 1 - p_readout]])
    )
    return model
