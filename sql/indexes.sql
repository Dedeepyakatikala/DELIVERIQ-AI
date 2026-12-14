CREATE INDEX IF NOT EXISTS idx_orders_timestamp ON orders (order_timestamp);
CREATE INDEX IF NOT EXISTS idx_orders_zone_timestamp ON orders (city_zone_id, order_timestamp);
CREATE INDEX IF NOT EXISTS idx_orders_rider_timestamp ON orders (rider_id, order_timestamp);
CREATE INDEX IF NOT EXISTS idx_orders_festival_timestamp ON orders (is_festival, order_timestamp);
CREATE INDEX IF NOT EXISTS idx_orders_traffic_timestamp ON orders (traffic_level, order_timestamp);
