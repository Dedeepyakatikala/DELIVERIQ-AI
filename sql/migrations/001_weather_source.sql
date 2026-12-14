-- Additive schema-evolution example: identify the source of weather features.
-- Safe to run repeatedly and compatible with existing orders.
ALTER TABLE orders
    ADD COLUMN IF NOT EXISTS weather_source TEXT NOT NULL DEFAULT 'unknown';
