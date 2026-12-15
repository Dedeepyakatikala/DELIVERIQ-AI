# Database Performance

## Schema rationale

The normalized dimension tables preserve restaurants, riders, zones, and festivals. The wide `orders` table optimizes analytical queries and ML loading.

## Indexes

- Zone/timestamp index supports the zone/time query and zone rolling feature.
- Rider/timestamp/order index supports rider history with a stable tie-breaker.

## Window features

Rider history uses exactly `ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING`, excluding the current row, with `order_id` as a stable tie-breaker. Zone history uses a prior one-hour RANGE frame ending one second before the current timestamp. `python scripts/export_sql_features.py` executes both queries against PostgreSQL and exports their results for operational analysis. These offline historical features are not passed into the live ETA model because their current values need a serving/update design.

## Reproducible benchmark

Load at least 500,000 rows, then run `python scripts/benchmark_postgres.py`. It creates a temporary scratch copy so the comparison never drops or alters production indexes, measures zone/time and rider-history queries before and after the relevant composite indexes, and saves the actual JSON plans under `docs/database/query_plans/`. Review those plans before claiming an index improved performance; planner choices vary by PostgreSQL version and machine. No measured plan is currently committed because PostgreSQL was unavailable during this review.

## Schema evolution

`weather_source` was added as a provenance field. New databases get it from `sql/schema.sql`; existing databases apply `sql/migrations/001_weather_source.sql`. Existing databases also apply `sql/migrations/002_rider_history_index.sql` once to replace the old rider index with the stable order tie-break index. The loader maps the field by column name and fills `unknown` for older source files. After loading, run `python scripts/check_schema_evolution.py` to verify the field and that the established zone/time query still executes.

`festival_shift` is stored for the dataset's shifted-festival analysis. New databases get it from `sql/schema.sql`; existing databases apply `sql/migrations/003_festival_shift.sql` before reloading data. The local Compose stack applies this migration on first database initialization.

The API reuses SQLAlchemy engines and caches the processed CSV by file signature for the CSV fallback. The main dashboard reads pre-aggregated trend and delay data from the API and requests only a small, paginated order slice; it does not reread the full history on each refresh.

## Partitioning design (optional stretch)

For a sustained 500,000-row and growing history, monthly range partitions on `order_timestamp` are the proposed next step. Time-bounded festival and history queries can prune unrelated months; the same boundary aligns with chronological model splits and allows old periods to be archived. PostgreSQL unique constraints on a partitioned table must include the partition key, so a migration must change the current global `order_id` primary key to `(order_id, order_timestamp)` or maintain a separate global order-ID registry. The app currently assumes a global order ID, so partitioning is documented in `sql/partitioning.sql` but deliberately not activated until that key behavior is designed and tested.
