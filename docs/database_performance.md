# Database Performance

## Schema rationale

The normalized dimension tables preserve restaurants, riders, zones, and festivals. The wide `orders` table optimizes analytical queries and ML loading.

## Indexes

- Timestamp index supports time-range and split queries.
- Zone/timestamp index supports festival and zone trend queries.
- Rider/timestamp index supports rider window calculations.
- Festival/timestamp index supports distribution-shift analysis.

## Window features

Rider history uses exactly `ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING`, excluding the current row. Zone history uses a prior one-hour RANGE frame ending one second before the current timestamp.

## Benchmark status

No live PostgreSQL instance or actual `EXPLAIN ANALYZE` evidence was available in this environment, so no performance improvement is claimed. The repository does not include an automated benchmark script. After loading the history table, run the representative queries from `sql/features/` with `EXPLAIN (ANALYZE, BUFFERS)` before and after applying `sql/indexes.sql`, and save the actual plans under `docs/database/query_plans/`.
