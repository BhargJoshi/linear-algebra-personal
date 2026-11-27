# Hamming (7,4) Message Recovery Simulator

A minimal browser-based simulator and reference linear-algebra engine demonstrating how a text message can be encoded, transmitted through a noisy binary channel, and reconstructed using Hamming (7,4) error correction.

## Problem Statement

Digital communication channels (such as wireless links, satellite relays, and noisy serial buses) introduce random bit flips during transmission. Even a single flipped bit alters UTF-8 character decoding and corrupts the received message. Error-control coding adds structured parity redundancy over the finite field $\text{GF}(2)$ so the receiver can detect and correct single-bit errors per codeword without retransmission.

## Repository Structure

```text
hamming-74-message-recovery/
├── README.md
├── .gitignore
├── app/
│   └── index.html
├── math_engine/
│   ├── __init__.py
│   └── hamming.py
├── ds/
│   ├── __init__.py
│   └── structures.py
├── db/
│   ├── schema.sql
│   ├── seed_data.sql
│   ├── queries.sql
│   └── Hamming_74_ER_Diagram.png
├── tests/
│   ├── test_hamming.py
│   └── validation_results.txt
├── report/
│   ├── Hamming_74_Message_Recovery_Report.pdf
│   ├── Hamming_74_Message_Recovery_Report.docx
│   └── Hamming_74_ER_Diagram.png
└── screenshots/
```

## Architecture Overview

- **`app/index.html`**: Self-contained HTML/CSS/JS Message Recovery Terminal featuring live channel distortion simulation, block-by-block syndrome trace, and local transmission audit logging with JSON/CSV export.
- **`math_engine/hamming.py`**: From-scratch Python implementation of $\text{GF}(2)$ matrix encoding ($c = mG \bmod 2$), syndrome computation ($s = Hr^T \bmod 2$), single-bit error correction, and UTF-8 message reconstruction.
- **`ds/structures.py`**: Custom data structure implementations (`BitVector`, `GF2Matrix`, `SyndromeLookupTable`, and `TransmissionAuditLog`).
- **`db/`**: Relational SQLite schema (`schema.sql`), sample records (`seed_data.sql`), analytical queries (`queries.sql`), and ER diagram (`Hamming_74_ER_Diagram.png`).
- **`tests/`**: Automated unit tests (`test_hamming.py`) covering all $16 \times 7 = 112$ single-bit error cases and recorded output (`validation_results.txt`).
- **`report/`**: Final project report in PDF (`Hamming_74_Message_Recovery_Report.pdf`) and editable DOCX (`Hamming_74_Message_Recovery_Report.docx`) formats.

## Mathematics

All calculations are performed over the finite field $\text{GF}(2) = \{0, 1\}$, where addition is XOR and multiplication is AND.

### Generator Matrix

```text
G =
[1 1 1 0 0 0 0]
[1 0 0 1 1 0 0]
[0 1 0 1 0 1 0]
[1 1 0 1 0 0 1]
```

For a 4-bit row vector $m$, the encoded 7-bit codeword is:

```text
c = mG (mod 2)
```

### Parity-Check Matrix

```text
H =
[1 0 1 0 1 0 1]
[0 1 1 0 0 1 1]
[0 0 0 1 1 1 1]
```

For a received 7-bit row vector $r$, the syndrome is:

```text
s = Hr^T (mod 2)
```

A zero syndrome (`000`) indicates no error detected. For a single-bit error, the syndrome equals one of the seven distinct non-zero columns of $H$, identifying the 1-based bit position to flip. The decoder then extracts the data bits at positions 3, 5, 6, and 7.

### Important Limitation

Hamming (7,4) guarantees correction of at most one flipped bit per 7-bit block. If two or more bits flip in the same block, the syndrome can point to an incorrect bit and exact recovery is not guaranteed.

## Setup & Execution Steps

### 1. Run the Browser UI (`app/index.html`)

No build step or external dependencies are required:

```bash
python -m http.server 8000
```

Open `http://localhost:8000/app/index.html` in your browser (or open `app/index.html` directly).

### 2. Run the Math Engine CLI (`math_engine/hamming.py`)

```bash
python math_engine/hamming.py "HELLO HAMMING" --error-rate 0.05 --seed 7
```

### 3. Run Unit Tests (`tests/test_hamming.py`)

```bash
python -m unittest discover -s tests -v
```

### 4. Initialize Local SQLite Database (`db/`)

```bash
sqlite3 hamming_audit.db < db/schema.sql
sqlite3 hamming_audit.db < db/seed_data.sql
sqlite3 hamming_audit.db < db/queries.sql
```

## Screenshots

Place UI capture screenshots inside `screenshots/` (for example, `screenshots/terminal_recovery.png` and `screenshots/audit_log.png`) and link them below:

```markdown
![Message Recovery Terminal](screenshots/terminal_recovery.png)
![Transmission Audit Log](screenshots/audit_log.png)
```
