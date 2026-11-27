-- Relational database design for storing messages and transmission traces.
-- This schema is documentation / an optional persistence layer.
-- The deployed Vercel site is static and does NOT connect to a database.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_text TEXT NOT NULL,
    utf8_bit_length INTEGER NOT NULL CHECK (utf8_bit_length >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS transmissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER NOT NULL,
    error_rate REAL NOT NULL CHECK (error_rate >= 0 AND error_rate <= 1),
    transmitted_bits TEXT NOT NULL,
    flipped_bits INTEGER NOT NULL DEFAULT 0 CHECK (flipped_bits >= 0),
    corrected_blocks INTEGER NOT NULL DEFAULT 0 CHECK (corrected_blocks >= 0),
    decoded_text TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS error_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transmission_id INTEGER NOT NULL,
    block_number INTEGER NOT NULL CHECK (block_number > 0),
    actual_flipped_positions TEXT NOT NULL,
    decoder_corrected_position INTEGER,
    FOREIGN KEY (transmission_id) REFERENCES transmissions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_transmissions_message_id
    ON transmissions(message_id);
CREATE INDEX IF NOT EXISTS idx_error_log_transmission_id
    ON error_log(transmission_id);

-- Relationships:
-- messages (1) -------- (N) transmissions
-- transmissions (1) --- (N) error_log
