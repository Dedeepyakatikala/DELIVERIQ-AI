"""Recreate synthetic data, seal a temporal test, train, evaluate and predict."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.create_temporal_split import create_split
from scripts.evaluate_sealed_test import evaluate_once
from scripts.generate_test_predictions import main as generate_predictions
from scripts.train_models import main as train_models
from scripts.verify_split_integrity import verify
from src.data.generate_synthetic_data import generate_orders


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rows', type=int, default=500_000)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--test-fraction', type=float, default=0.15)
    args = parser.parse_args()
    if args.rows < 5_000:
        parser.error('--rows must be at least 5000 to include meaningful normal and shifted-festival test slices')
    if not 0.15 <= args.test_fraction < 0.5:
        parser.error('--test-fraction must be at least 0.15 and less than 0.5')

    os.chdir(ROOT)
    data_path = ROOT / 'data/processed/orders.csv'
    data_path.parent.mkdir(parents=True, exist_ok=True)
    generate_orders(args.rows, seed=args.seed).to_csv(data_path, index=False)
    split_info = create_split(str(data_path), str(ROOT / 'data/splits'), args.test_fraction)
    verify(str(ROOT / 'data/splits'))
    train_models()
    evaluation = evaluate_once(str(ROOT / 'data/splits'))
    generate_predictions()
    print(json.dumps({'rows_generated': args.rows, 'split': split_info, 'evaluation': evaluation}, indent=2))


if __name__ == '__main__':
    main()
