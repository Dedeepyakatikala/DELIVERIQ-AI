# Query plan evidence

Run `python scripts/benchmark_postgres.py` after loading at least 500,000 orders. The script copies the relevant columns into a temporary table, captures `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` for zone/time and rider-history access before and after matching composite indexes, and writes a timestamped JSON report here. Review the actual index scans, buffers, and elapsed times before making any performance claim. The report is generated from the user's PostgreSQL version and machine; no plan is checked in as fabricated evidence.
