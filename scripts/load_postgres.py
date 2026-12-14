from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config.settings import settings
from src.database.bulk_loader import load_csv


def main() -> None:
    parser = argparse.ArgumentParser(description='Validate and load an orders CSV into the normalized PostgreSQL schema.')
    parser.add_argument('--input', default='data/processed/orders.csv')
    parser.add_argument('--database-url', default=settings.database_url)
    parser.add_argument('--chunk-size', type=int, default=10_000)
    args = parser.parse_args()
    loaded = load_csv(args.input, database_url=args.database_url, chunk_size=args.chunk_size)
    print(f'Loaded {loaded:,} new orders into PostgreSQL.')


if __name__ == '__main__':
    main()
