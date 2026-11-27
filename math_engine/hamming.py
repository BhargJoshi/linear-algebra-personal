"""Hamming (7,4) message encoding, noisy-channel simulation and recovery.

This module mirrors the mathematics used by the browser implementation.
All arithmetic is over GF(2), so addition is XOR.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable

G = (
    (1, 1, 1, 0, 0, 0, 0),
    (1, 0, 0, 1, 1, 0, 0),
    (0, 1, 0, 1, 0, 1, 0),
    (1, 1, 0, 1, 0, 0, 1),
)

H = (
    (1, 0, 1, 0, 1, 0, 1),
    (0, 1, 1, 0, 0, 1, 1),
    (0, 0, 0, 1, 1, 1, 1),
)

DATA_POSITIONS = (2, 4, 5, 6)  # zero-based: displayed positions 3, 5, 6, 7


@dataclass
class BlockTrace:
    block_number: int
    data_bits: tuple[int, ...]
    encoded_bits: tuple[int, ...]
    received_bits: tuple[int, ...]
    syndrome: tuple[int, ...]
    flipped_positions: tuple[int, ...]  # one-based positions flipped by channel
    corrected_position: int | None      # one-based position flipped by decoder
    corrected_bits: tuple[int, ...]
    recovered_bits: tuple[int, ...]


@dataclass
class RecoveryResult:
    original_text: str
    received_text: str
    recovered_text: str
    bit_error_rate: float
    original_bit_length: int
    total_flips: int
    traces: list[BlockTrace]
    guaranteed_recovery: bool


def _bits_from_bytes(data: bytes) -> list[int]:
    return [(byte >> shift) & 1 for byte in data for shift in range(7, -1, -1)]


def _bytes_from_bits(bits: Iterable[int]) -> bytes:
    values = list(bits)
    if len(values) % 8:
        raise ValueError("Bit length must be a multiple of 8 to decode UTF-8 bytes.")
    output = bytearray()
    for start in range(0, len(values), 8):
        value = 0
        for bit in values[start:start + 8]:
            value = (value << 1) | int(bit)
        output.append(value)
    return bytes(output)


def _chunks(values: list[int], size: int) -> list[list[int]]:
    return [values[i:i + size] for i in range(0, len(values), size)]


def encode_block(data_bits: Iterable[int]) -> tuple[int, ...]:
    """Encode exactly four data bits using c = mG (mod 2)."""
    data = tuple(int(x) for x in data_bits)
    if len(data) != 4 or any(x not in (0, 1) for x in data):
        raise ValueError("A Hamming (7,4) input block must contain four binary bits.")
    return tuple(
        sum(data[row] * G[row][col] for row in range(4)) % 2
        for col in range(7)
    )


def calculate_syndrome(received_bits: Iterable[int]) -> tuple[int, ...]:
    """Calculate s = Hr^T (mod 2) for a seven-bit received word."""
    received = tuple(int(x) for x in received_bits)
    if len(received) != 7 or any(x not in (0, 1) for x in received):
        raise ValueError("A received codeword must contain seven binary bits.")
    return tuple(
        sum(H[row][col] * received[col] for col in range(7)) % 2
        for row in range(3)
    )


def syndrome_error_position(syndrome: Iterable[int]) -> int | None:
    """Return the zero-based bit index matching the syndrome column, or None."""
    syndrome = tuple(int(x) for x in syndrome)
    if len(syndrome) != 3 or any(x not in (0, 1) for x in syndrome):
        raise ValueError("A syndrome must contain three binary bits.")
    if syndrome == (0, 0, 0):
        return None
    for col in range(7):
        if tuple(H[row][col] for row in range(3)) == syndrome:
            return col
    return None


def decode_block(received_bits: Iterable[int]) -> tuple[tuple[int, ...], tuple[int, ...], int | None]:
    """Correct a single-bit error (if indicated) and extract four data bits."""
    received = tuple(int(x) for x in received_bits)
    syndrome = calculate_syndrome(received)
    position = syndrome_error_position(syndrome)
    corrected = list(received)
    if position is not None:
        corrected[position] ^= 1
    data = tuple(corrected[i] for i in DATA_POSITIONS)
    return tuple(corrected), data, (position + 1 if position is not None else None)


def transmit_and_recover(
    message: str,
    error_rate: float = 0.05,
    seed: int | None = None,
) -> RecoveryResult:
    """Encode UTF-8 text, flip channel bits independently, and decode blocks."""
    if not 0 <= error_rate <= 1:
        raise ValueError("error_rate must be between 0 and 1 inclusive.")

    original_bits = _bits_from_bytes(message.encode("utf-8"))
    if not original_bits:
        return RecoveryResult(message, "", "", error_rate, 0, 0, [], True)

    padded = original_bits[:]
    while len(padded) % 4:
        padded.append(0)

    rng = random.Random(seed)
    traces: list[BlockTrace] = []
    received_data: list[int] = []
    recovered_data: list[int] = []
    total_flips = 0
    guaranteed = True

    for block_number, block in enumerate(_chunks(padded, 4), start=1):
        encoded = encode_block(block)
        received = list(encoded)
        flips = []
        for i in range(7):
            if rng.random() < error_rate:
                received[i] ^= 1
                flips.append(i + 1)

        syndrome = calculate_syndrome(received)
        corrected, recovered, corrected_position = decode_block(received)
        received_data.extend(received[i] for i in DATA_POSITIONS)
        recovered_data.extend(recovered)
        total_flips += len(flips)
        if len(flips) > 1:
            guaranteed = False

        traces.append(BlockTrace(
            block_number=block_number,
            data_bits=tuple(block),
            encoded_bits=encoded,
            received_bits=tuple(received),
            syndrome=syndrome,
            flipped_positions=tuple(flips),
            corrected_position=corrected_position,
            corrected_bits=corrected,
            recovered_bits=recovered,
        ))

    received_bits = received_data[:len(original_bits)]
    recovered_bits = recovered_data[:len(original_bits)]
    received_text = _bytes_from_bits(received_bits).decode("utf-8", errors="replace")
    recovered_text = _bytes_from_bits(recovered_bits).decode("utf-8", errors="replace")

    return RecoveryResult(
        original_text=message,
        received_text=received_text,
        recovered_text=recovered_text,
        bit_error_rate=error_rate,
        original_bit_length=len(original_bits),
        total_flips=total_flips,
        traces=traces,
        guaranteed_recovery=guaranteed,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Hamming (7,4) message recovery demo")
    parser.add_argument("message", nargs="?", default="HELLO HAMMING")
    parser.add_argument("--error-rate", type=float, default=0.05,
                        help="Independent bit-flip probability from 0.0 to 1.0")
    parser.add_argument("--seed", type=int, default=7,
                        help="Random seed for repeatable demonstration")
    args = parser.parse_args()

    result = transmit_and_recover(args.message, args.error_rate, args.seed)
    print("Original :", result.original_text)
    print("Received :", result.received_text)
    print("Recovered:", result.recovered_text)
    print(f"Channel bit flips: {result.total_flips}")
    print("Single-error guarantee applicable:", result.guaranteed_recovery)
    for trace in result.traces:
        print(
            f"Block {trace.block_number:02d}: "
            f"encoded={''.join(map(str, trace.encoded_bits))} "
            f"received={''.join(map(str, trace.received_bits))} "
            f"syndrome={''.join(map(str, trace.syndrome))} "
            f"corrected={''.join(map(str, trace.corrected_bits))}"
        )
