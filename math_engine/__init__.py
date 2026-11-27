"""Core GF(2) linear algebra and Hamming (7,4) algorithms."""

from .hamming import (
    G,
    H,
    DATA_POSITIONS,
    BlockTrace,
    RecoveryResult,
    encode_block,
    calculate_syndrome,
    syndrome_error_position,
    decode_block,
    transmit_and_recover,
)
