"""Capture before/after EXPLAIN ANALYZE plans on a scratch copy of 500k orders."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config.settings import settings


def _plan(connection, statement: str, params: dict) -> list[dict]:
    result = connection.execute(text('EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' + statement), params)
    return result.scalar()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--minimum-rows', type=int, default=500_000)
    parser.add_argument('--output-dir', default='docs/database/query_plans')
    args = parser.parse_args()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            count = int(connection.execute(text('SELECT COUNT(*) FROM orders')).scalar_one())
            if count < args.minimum_rows:
                raise SystemExit(f'Need at least {args.minimum_rows:,} rows in orders; found {count:,}.')

            connection.execute(text('CREATE TEMP TABLE deliveriq_benchmark_orders AS SELECT order_id, rider_id, city_zone_id, order_timestamp FROM orders'))
            connection.execute(text('ANALYZE deliveriq_benchmark_orders'))
            zone = connection.execute(text('SELECT city_zone_id FROM deliveriq_benchmark_orders LIMIT 1')).scalar_one()
            rider = connection.execute(text('SELECT rider_id FROM deliveriq_benchmark_orders LIMIT 1')).scalar_one()
            end_time = connection.execute(text('SELECT MAX(order_timestamp) FROM deliveriq_benchmark_orders')).scalar_one()
            start_time = connection.execute(text("SELECT CAST(:end_time AS timestamptz) - INTERVAL '30 days'"), {'end_time': end_time}).scalar_one()

            queries = {
                'zone_time': (
                    'SELECT order_id FROM deliveriq_benchmark_orders WHERE city_zone_id=:zone '
                    'AND order_timestamp >= :start_time AND order_timestamp < :end_time ORDER BY order_timestamp',
                    {'zone': zone, 'start_time': start_time, 'end_time': end_time},
                ),
                'rider_history': (
                    'SELECT order_id FROM deliveriq_benchmark_orders WHERE rider_id=:rider '
                    'AND order_timestamp >= :start_time AND order_timestamp < :end_time '
                    'ORDER BY order_timestamp, order_id',
                    {'rider': rider, 'start_time': start_time, 'end_time': end_time},
                ),
            }
            before = {name: _plan(connection, sql, params) for name, (sql, params) in queries.items()}
            connection.execute(text('CREATE INDEX idx_bench_zone_time ON deliveriq_benchmark_orders (city_zone_id, order_timestamp)'))
            connection.execute(text('CREATE INDEX idx_bench_rider_time ON deliveriq_benchmark_orders (rider_id, order_timestamp, order_id)'))
            connection.execute(text('ANALYZE deliveriq_benchmark_orders'))
            after = {name: _plan(connection, sql, params) for name, (sql, params) in queries.items()}

            report = {
                'generated_at_utc': datetime.now(timezone.utc).isoformat(),
                'source_orders_rows': count,
                'benchmark_rows': count,
                'method': 'temporary copy; compare measured plans before and after the matching composite indexes',
                'before': before,
                'after': after,
            }
        output = Path(args.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        path = output / f"benchmark-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
        path.write_text(json.dumps(report, indent=2, default=str), encoding='utf-8')
        print(f'Saved measured query plans to {path}')
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
