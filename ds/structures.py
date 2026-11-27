"""From-scratch data structures supporting Hamming (7,4) encoding, decoding, and audit logs.

Structures implemented:
1. BitVector: Fixed/dynamic binary vector over GF(2) supporting XOR, bit-flipping,
   UTF-8 serialization, and 4-bit block chunking.
2. GF2Matrix: 2D binary matrix over GF(2) supporting transpose, column extraction,
   and row-vector / matrix-vector multiplication modulo 2.
3. SyndromeLookupTable: Hash-map / direct-indexed O(1) lookup table mapping
   3-bit syndromes (000..111) to 0-based codeword error positions.
4. TransmissionAuditLog: Bounded circular / append-only audit log structure
   mirroring the browser localStorage and SQLite transmission history.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator


class BitVector:
    """Binary vector over GF(2) = {0, 1}."""

    def __init__(self, bits: Iterable[int] = ()) -> None:
        self._bits: list[int] = []
        for b in bits:
            val = int(b)
            if val not in (0, 1):
                raise ValueError(f"BitVector elements must be 0 or 1, got {b!r}")
            self._bits.append(val)

    @classmethod
    def from_text(cls, text: str) -> "BitVector":
        raw = text.encode("utf-8")
        bits = [(byte >> shift) & 1 for byte in raw for shift in range(7, -1, -1)]
        return cls(bits)

    def to_text(self) -> str:
        if len(self._bits) % 8 != 0:
            raise ValueError("BitVector length must be a multiple of 8 to decode UTF-8 bytes.")
        out = bytearray()
        for i in range(0, len(self._bits), 8):
            byte_val = 0
            for bit in self._bits[i:i + 8]:
                byte_val = (byte_val << 1) | bit
            out.append(byte_val)
        return bytes(out).decode("utf-8", errors="replace")

    def pad_to_multiple(self, block_size: int = 4) -> "BitVector":
        padded = list(self._bits)
        while len(padded) % block_size != 0:
            padded.append(0)
        return BitVector(padded)

    def chunk(self, size: int = 4) -> list["BitVector"]:
        if size <= 0:
            raise ValueError("Chunk size must be positive.")
        return [BitVector(self._bits[i:i + size]) for i in range(0, len(self._bits), size)]

    def flip(self, index: int) -> "BitVector":
        if not 0 <= index < len(self._bits):
            raise IndexError("Bit index out of range.")
        updated = list(self._bits)
        updated[index] ^= 1
        return BitVector(updated)

    def __xor__(self, other: "BitVector") -> "BitVector":
        if len(self._bits) != len(other._bits):
            raise ValueError("BitVectors must have equal length for XOR.")
        return BitVector(a ^ b for a, b in zip(self._bits, other._bits))

    def __len__(self) -> int:
        return len(self._bits)

    def __getitem__(self, idx: int) -> int:
        return self._bits[idx]

    def __iter__(self) -> Iterator[int]:
        return iter(self._bits)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, BitVector):
            return self._bits == other._bits
        if isinstance(other, (list, tuple)):
            return self._bits == list(other)
        return False

    def __repr__(self) -> str:
        return f"BitVector('{''.join(map(str, self._bits))}')"

    def to_tuple(self) -> tuple[int, ...]:
        return tuple(self._bits)


class GF2Matrix:
    """2D matrix over GF(2) supporting linear transformations modulo 2."""

    def __init__(self, rows: Iterable[Iterable[int]]) -> None:
        matrix = [[int(x) for x in r] for r in rows]
        if not matrix or not matrix[0]:
            raise ValueError("GF2Matrix cannot be empty.")
        width = len(matrix[0])
        for r in matrix:
            if len(r) != width:
                raise ValueError("All rows in GF2Matrix must have equal length.")
            if any(x not in (0, 1) for x in r):
                raise ValueError("GF2Matrix entries must be 0 or 1.")
        self._rows = matrix
        self.num_rows = len(matrix)
        self.num_cols = width

    def column(self, col_idx: int) -> BitVector:
        if not 0 <= col_idx < self.num_cols:
            raise IndexError("Column index out of range.")
        return BitVector(self._rows[r][col_idx] for r in range(self.num_rows))

    def transpose(self) -> "GF2Matrix":
        return GF2Matrix(
            [[self._rows[r][c] for r in range(self.num_rows)] for c in range(self.num_cols)]
        )

    def vec_mul_left(self, vec: BitVector | Iterable[int]) -> BitVector:
        """Compute v * M (mod 2) where v is a row vector of length num_rows."""
        v = list(vec)
        if len(v) != self.num_rows:
            raise ValueError(f"Expected vector of length {self.num_rows}, got {len(v)}.")
        result = []
        for c in range(self.num_cols):
            acc = 0
            for r in range(self.num_rows):
                acc ^= (v[r] & self._rows[r][c])
            result.append(acc)
        return BitVector(result)

    def mul_vec_right(self, vec: BitVector | Iterable[int]) -> BitVector:
        """Compute M * v^T (mod 2) where v has length num_cols."""
        v = list(vec)
        if len(v) != self.num_cols:
            raise ValueError(f"Expected vector of length {self.num_cols}, got {len(v)}.")
        result = []
        for r in range(self.num_rows):
            acc = 0
            for c in range(self.num_cols):
                acc ^= (self._rows[r][c] & v[c])
            result.append(acc)
        return BitVector(result)


class SyndromeLookupTable:
    """O(1) hash map mapping 3-bit syndromes to 0-based error positions in H."""

    def __init__(self, parity_check_matrix: GF2Matrix) -> None:
        self._table: dict[tuple[int, ...], int | None] = {
            tuple(0 for _ in range(parity_check_matrix.num_rows)): None
        }
        for col in range(parity_check_matrix.num_cols):
            col_vec = parity_check_matrix.column(col).to_tuple()
            self._table[col_vec] = col

    def lookup(self, syndrome: BitVector | Iterable[int]) -> int | None:
        key = tuple(int(b) for b in syndrome)
        if key not in self._table:
            raise KeyError(f"Unknown syndrome {key}")
        return self._table[key]


@dataclass
class TransmissionAuditLog:
    """Bounded audit log queue storing recent Hamming (7,4) transmission records."""

    max_entries: int = 100
    _entries: deque[dict[str, Any]] = field(default_factory=deque, init=False)

    def __post_init__(self) -> None:
        self._entries = deque(maxlen=self.max_entries)

    def append(self, record: dict[str, Any]) -> None:
        self._entries.append(record)

    def latest(self) -> dict[str, Any] | None:
        return self._entries[-1] if self._entries else None

    def all_newest_first(self) -> list[dict[str, Any]]:
        return list(reversed(self._entries))

    def clear(self) -> None:
        self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)
