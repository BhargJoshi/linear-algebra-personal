import itertools
import os
import sys
import unittest

# Ensure repository root is importable regardless of working directory
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from math_engine.hamming import (
    G, H, calculate_syndrome, decode_block, encode_block,
    syndrome_error_position, transmit_and_recover,
)
from ds.structures import BitVector, GF2Matrix, SyndromeLookupTable, TransmissionAuditLog


class Hamming74Tests(unittest.TestCase):
    def test_all_codewords_have_zero_syndrome(self):
        for data in itertools.product((0, 1), repeat=4):
            codeword = encode_block(data)
            self.assertEqual(calculate_syndrome(codeword), (0, 0, 0))

    def test_all_single_bit_errors_are_corrected(self):
        for data in itertools.product((0, 1), repeat=4):
            encoded = encode_block(data)
            for position in range(7):
                received = list(encoded)
                received[position] ^= 1
                corrected, recovered, reported = decode_block(received)
                self.assertEqual(corrected, encoded)
                self.assertEqual(recovered, data)
                self.assertEqual(reported, position + 1)

    def test_no_error(self):
        data = (1, 0, 1, 1)
        encoded = encode_block(data)
        corrected, recovered, position = decode_block(encoded)
        self.assertEqual(corrected, encoded)
        self.assertEqual(recovered, data)
        self.assertIsNone(position)

    def test_text_recovery_with_zero_noise(self):
        result = transmit_and_recover("Hamming 7,4 — test", 0.0, seed=10)
        self.assertEqual(result.recovered_text, "Hamming 7,4 — test")

    def test_seeded_transmission_is_repeatable(self):
        a = transmit_and_recover("repeatable", 0.1, seed=42)
        b = transmit_and_recover("repeatable", 0.1, seed=42)
        self.assertEqual(a.total_flips, b.total_flips)
        self.assertEqual(a.recovered_text, b.recovered_text)

    def test_invalid_error_rate_rejected(self):
        with self.assertRaises(ValueError):
            transmit_and_recover("x", 1.1)

    def test_ds_structures_match_math_engine(self):
        g_mat = GF2Matrix(G)
        h_mat = GF2Matrix(H)
        lut = SyndromeLookupTable(h_mat)
        msg = BitVector((1, 0, 1, 1))
        codeword = g_mat.vec_mul_left(msg)
        self.assertEqual(codeword.to_tuple(), encode_block((1, 0, 1, 1)))
        corrupted = codeword.flip(4)
        syn = h_mat.mul_vec_right(corrupted)
        self.assertEqual(lut.lookup(syn), 4)

    def test_audit_log_structure(self):
        log = TransmissionAuditLog(max_entries=2)
        log.append({"id": 1})
        log.append({"id": 2})
        log.append({"id": 3})
        self.assertEqual(len(log), 2)
        self.assertEqual(log.latest(), {"id": 3})


if __name__ == "__main__":
    unittest.main()
