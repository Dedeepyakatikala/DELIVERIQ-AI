# Data Model

PostgreSQL is used for typed order history and operational queries. `orders` is the wide fact table used for model/data export. `restaurants`, `riders`, and `city_zones` hold normalized dimensions referenced by foreign keys; `festivals` stores named calendar periods. The CSV remains convenient for deterministic model training and demo analytics.

## Tables and protections

- `orders`: primary key `order_id`; timestamp is `TIMESTAMPTZ`; traffic and boolean-like flags are constrained; distance, ratings, workload and target duration have range constraints. `weather_source` is an additive provenance field.
- `restaurants`, `riders`, `city_zones`: primary keys and foreign keys prevent orphaned order references.
- `festivals`: date-range check requires end date on or after start date.

The idempotent loader validates the source, populates dimensions first, and inserts orders with parameterized SQLAlchemy statements and conflict handling. It accepts `weather_source` when present and uses `unknown` for older files.

## Query-driven indexes

`sql/indexes.sql` defines only the two selected zone/timestamp and rider/timestamp/order composite indexes. The rationale and repeatable scratch-table measurement are documented in [database_performance.md](database_performance.md). Index usage and performance must be judged from saved `EXPLAIN (ANALYZE, BUFFERS)` output, not assumed from DDL.

## Time and leakage

The split script sorts by `order_timestamp`, keeps equal timestamps together at boundaries, and writes target labels separately from sealed-test features. SQL rider/zone rolling features use preceding-only frames. Live use requires current rider and zone aggregates; offline historical windows alone are not suitable as present-time values without a serving/update strategy.

For a live deployment, the intended path is an order-event write to PostgreSQL plus current rider-active-order and zone-traffic aggregates refreshed by dispatch/traffic events. A materialized view or key-value store can lower inference latency, while direct SQL reads keep values fresher at the cost of query load. Neither live aggregate-serving path is implemented in this demo; never treat the historical SQL window export as a current value.

## Schema evolution exercise

`sql/migrations/001_weather_source.sql` adds weather provenance idempotently. `weather_source` is present in the current schema and synthetic generator, and the bulk loader maps it by introspected column name. Existing databases also apply `sql/migrations/002_rider_history_index.sql` once to upgrade the rider tie-break index. Apply migrations, reload data, then run `python scripts/check_schema_evolution.py` to verify the new field and existing zone/time query remain usable.
