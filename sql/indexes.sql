CREATE INDEX IF NOT EXISTS idx_orders_zone_timestamp ON orders (city_zone_id, order_timestamp);
CREATE INDEX IF NOT EXISTS idx_orders_rider_timestamp ON orders (rider_id, order_timestamp, order_id);
