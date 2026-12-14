"""Materialize historical SQL window features for operational analysis."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config.settings import settings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', default='data/processed/sql_features')
    args = parser.parse_args()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    try:
        destination = Path(args.output_dir)
        destination.mkdir(parents=True, exist_ok=True)
        for name in ('rider_history', 'zone_history'):
            query_path = ROOT / 'sql/features' / f'{name}.sql'
            with engine.connect() as connection:
                features = pd.read_sql_query(text(query_path.read_text(encoding='utf-8')), connection)
            features.to_csv(destination / f'{name}.csv', index=False)
            print(f'{name}: wrote {len(features):,} rows')
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
