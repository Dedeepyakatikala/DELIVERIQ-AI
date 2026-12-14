-- One-time upgrade for an existing database: add the order_id tie-breaker used
-- by the preceding-only rider window query.
DROP INDEX IF EXISTS idx_orders_rider_timestamp;
CREATE INDEX idx_orders_rider_timestamp
    ON orders (rider_id, order_timestamp, order_id);
