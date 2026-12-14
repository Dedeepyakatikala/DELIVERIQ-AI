-- Stretch migration: monthly range partitioning by order_timestamp.
-- Requires the orders table to be recreated or migrated to a partitioned parent.
-- This SQL documents the target design and can be run by a migration that first
-- renames the existing table and creates matching partition tables.

-- Example for one month:
-- CREATE TABLE orders_2026_01 PARTITION OF orders
-- FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');

-- Festival-season query benefits from pruning only when it constrains order_timestamp:
-- SELECT COUNT(*), AVG(actual_delivery_time_min)
-- FROM orders
-- WHERE order_timestamp >= '2025-10-01'
--   AND order_timestamp < '2026-01-01'
--   AND is_festival = 1;
