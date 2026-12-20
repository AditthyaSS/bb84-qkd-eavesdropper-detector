"""One-Time Pad: encrypt a message with the verified BB84 key using bitwise XOR."""
import numpy as np


def text_to_bits(text):
    """ASCII text -> array of bits (8 per character)."""
    return np.array([int(b) for ch in text for b in format(ord(ch), "08b")], dtype=int)


def bits_to_text(bits):
    bits = [int(b) for b in bits]
    chars = [chr(int("".join(map(str, bits[i:i + 8])), 2)) for i in range(0, len(bits), 8)]
    return "".join(chars)


def _check(session_verdict, key_bits, needed):
    if session_verdict == "INTRUSION":
        raise PermissionError("INTRUSION detected - key discarded, refusing to encrypt.")
    if len(key_bits) < needed:
        raise ValueError(f"Key too short: need {needed} bits, have {len(key_bits)}.")


def otp_encrypt(message, key_bits, session_verdict="SAFE"):
    """Return (ciphertext_bits, key_bits_used). Uses the FIRST len(message)*8 key bits.
    A one-time-pad key must never be reused, so the caller should drop the used bits."""
    m = text_to_bits(message)
    _check(session_verdict, key_bits, len(m))
    used = np.asarray(key_bits[: len(m)])
    return m ^ used, used


def otp_decrypt(cipher_bits, key_bits, session_verdict="SAFE"):
    c = np.asarray(cipher_bits)
    _check(session_verdict, key_bits, len(c))
    return bits_to_text(c ^ np.asarray(key_bits[: len(c)]))
