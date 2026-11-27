-- Analytical and operational SQL queries for Hamming (7,4) Simulator

-- 1. List all transmissions with original text and exact recovery match status
SELECT
    t.id AS transmission_id,
    m.original_text,
    t.decoded_text,
    ROUND(t.error_rate * 100, 2) AS noise_percent,
    t.flipped_bits,
    t.corrected_blocks,
    CASE WHEN m.original_text = t.decoded_text THEN 'MATCH' ELSE 'MISMATCH' END AS status,
    t.created_at
FROM transmissions t
JOIN messages m ON m.id = t.message_id
ORDER BY t.created_at DESC;

-- 2. Inspect block-level bit flips vs. decoder corrections for a specific transmission
SELECT
    e.block_number,
    e.actual_flipped_positions,
    e.decoder_corrected_position,
    CASE
        WHEN INSTR(e.actual_flipped_positions, ',') > 0 THEN 'Multi-bit flip (beyond single-error guarantee)'
        ELSE 'Single-bit flip (corrected)'
    END AS error_classification
FROM error_log e
WHERE e.transmission_id = 1
ORDER BY e.block_number ASC;

-- 3. Aggregate recovery accuracy grouped by channel noise rate
SELECT
    ROUND(t.error_rate * 100, 2) AS noise_percent,
    COUNT(*) AS total_runs,
    SUM(CASE WHEN m.original_text = t.decoded_text THEN 1 ELSE 0 END) AS exact_recoveries,
    ROUND(
        100.0 * SUM(CASE WHEN m.original_text = t.decoded_text THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS recovery_rate_percent
FROM transmissions t
JOIN messages m ON m.id = t.message_id
GROUP BY t.error_rate
ORDER BY t.error_rate ASC;
