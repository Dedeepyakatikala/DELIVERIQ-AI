-- Preserve the generated festival-shift marker used by model evaluation.
ALTER TABLE orders
    ADD COLUMN IF NOT EXISTS festival_shift SMALLINT
    CHECK (festival_shift IN (0, 1));
