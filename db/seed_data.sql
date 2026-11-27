-- Sample seed data for Hamming (7,4) Message Recovery Simulator
-- Matches db/schema.sql (messages -> transmissions -> error_log)

PRAGMA foreign_keys = ON;

INSERT INTO messages (id, original_text, utf8_bit_length, created_at) VALUES
(1, 'HELLO HAMMING', 104, '2026-11-27 10:00:00'),
(2, 'LINEAR ALGEBRA GF(2)', 160, '2026-11-27 10:15:00');

INSERT INTO transmissions (
    id, message_id, error_rate, transmitted_bits,
    flipped_bits, corrected_blocks, decoded_text, created_at
) VALUES
(
    1, 1, 0.05,
    '10011001100001110001011001011101100011011100100101001111011000111000110111111101110110000100110100111011101100010001100110111110001100011001101111101101110110001001100110011010001000100111',
    3, 3, 'HELLO HAMMING', '2026-11-27 10:01:00'
),
(
    2, 1, 0.25,
    '10011001100001110001011001011101100011011100100101001111011000111000110111111101110110000100110100111011101100010001100110111110001100011001101111101101110110001001100110011010001000100111',
    18, 12, 'HEMLO H@MMING', '2026-11-27 10:05:00'
),
(
    3, 2, 0.05,
    '110011001100110011001100',
    2, 2, 'LINEAR ALGEBRA GF(2)', '2026-11-27 10:16:00'
);

INSERT INTO error_log (
    id, transmission_id, block_number, actual_flipped_positions, decoder_corrected_position
) VALUES
(1, 1, 4, '3', 3),
(2, 1, 11, '6', 6),
(3, 1, 19, '2', 2),
(4, 2, 3, '1,5', 4),
(5, 2, 7, '2,6', 4),
(6, 3, 2, '5', 5),
(7, 3, 9, '7', 7);
