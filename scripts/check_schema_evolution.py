"""Verify the additive weather_source migration and loader mapping."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config.settings import settings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--minimum-rows', type=int, default=1)
    args = parser.parse_args()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            column_exists = connection.execute(text(
                "SELECT EXISTS (SELECT 1 FROM information_schema.columns "
                "WHERE table_schema=current_schema() AND table_name='orders' AND column_name='weather_source')"
            )).scalar_one()
            if not column_exists:
                raise SystemExit('Apply sql/migrations/001_weather_source.sql first.')
            row_count = connection.execute(text(
                "SELECT COUNT(*) FROM orders WHERE weather_source IS NOT NULL"
            )).scalar_one()
            if row_count < args.minimum_rows:
                raise SystemExit(f'Expected at least {args.minimum_rows} orders with weather_source; found {row_count}.')
            plans = connection.execute(text(
                "EXPLAIN (FORMAT TEXT) SELECT order_id FROM orders "
                "WHERE city_zone_id=:zone AND order_timestamp >= :start_time ORDER BY order_timestamp LIMIT 100"
            ), {'zone': 'sample-zone', 'start_time': '2025-01-01'}).scalars().all()
        print(f'Schema evolution verified: weather_source exists on {row_count:,} loaded orders.')
        print('\n'.join(plans))
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
