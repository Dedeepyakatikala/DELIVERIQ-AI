SELECT
    date_trunc('hour', order_timestamp) AS hour_bucket,
    city_zone_id,
    COUNT(*) AS order_count,
    AVG(actual_delivery_time_min) AS avg_delivery_min,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY actual_delivery_time_min) AS p95_delivery_min
FROM orders
WHERE order_timestamp >= COALESCE(:start_timestamp, '1900-01-01'::timestamptz)
  AND order_timestamp < COALESCE(:end_timestamp, '2100-01-01'::timestamptz)
GROUP BY 1, 2
ORDER BY 1, 2;
