WITH zone_history AS (
    SELECT
        order_id,
        city_zone_id,
        order_timestamp,
        AVG(actual_delivery_time_min) OVER (
            PARTITION BY city_zone_id
            ORDER BY order_timestamp
            RANGE BETWEEN INTERVAL '1 hour' PRECEDING AND INTERVAL '1 second' PRECEDING
        ) AS previous_hour_zone_avg_delivery_min,
        COUNT(*) OVER (
            PARTITION BY city_zone_id
            ORDER BY order_timestamp
            RANGE BETWEEN INTERVAL '1 hour' PRECEDING AND INTERVAL '1 second' PRECEDING
        ) AS previous_hour_zone_order_count
    FROM orders
)
SELECT * FROM zone_history ORDER BY city_zone_id, order_timestamp;
