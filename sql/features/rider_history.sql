SELECT
    order_id,
    rider_id,
    order_timestamp,
    AVG(actual_delivery_time_min) OVER (
        PARTITION BY rider_id
        ORDER BY order_timestamp, order_id
        ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING
    ) AS previous_20_rider_avg_delivery_min,
    COUNT(*) OVER (
        PARTITION BY rider_id
        ORDER BY order_timestamp, order_id
        ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING
    ) AS previous_20_rider_order_count
FROM orders
ORDER BY rider_id, order_timestamp, order_id;
