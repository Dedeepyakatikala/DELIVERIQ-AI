from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def create_split(input_csv: str, output_dir: str = 'data/splits', test_fraction: float = 0.15) -> dict:
    if not 0.15 <= test_fraction < 0.5:
        raise ValueError('test_fraction must be at least 0.15 and less than 0.5')
    frame = pd.read_csv(input_csv, parse_dates=['order_timestamp'])
    required = {'order_id', 'order_timestamp', 'actual_delivery_time_min'}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f'Input CSV is missing required columns: {", ".join(missing)}')
    if len(frame) < 3:
        raise ValueError('At least 3 orders are required to create train, validation, and test splits')
    if frame['order_id'].isna().any() or frame['order_id'].duplicated().any():
        raise ValueError('order_id values must be present and unique before splitting')
    if frame['order_timestamp'].isna().any():
        raise ValueError('All order_timestamp values must be valid before splitting')
    frame = frame.sort_values('order_timestamp', kind='stable').reset_index(drop=True)
    test_rows = int(len(frame) * test_fraction)
    if test_rows < 1:
        raise ValueError('test_fraction is too small for this dataset size')
    nominal_test_start = len(frame) - test_rows
    test_start_time = frame.iloc[nominal_test_start]['order_timestamp']
    development = frame.loc[frame['order_timestamp'] < test_start_time].copy()
    test = frame.loc[frame['order_timestamp'] >= test_start_time].copy()
    train_end_index = int(len(development) * 0.82)
    if train_end_index < 1 or train_end_index >= len(development):
        raise ValueError('Dataset is too small to create non-empty train, validation, and sealed test splits')
    validation_start_time = development.iloc[train_end_index]['order_timestamp']
    train = development.loc[development['order_timestamp'] < validation_start_time].copy()
    validation = development.loc[development['order_timestamp'] >= validation_start_time].copy()
    if train.empty or validation.empty or test.empty:
        raise ValueError('Split boundaries produced an empty dataset partition')

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    train.to_csv(out / 'train.csv', index=False)
    validation.to_csv(out / 'validation.csv', index=False)
    test.drop(columns=['actual_delivery_time_min']).to_csv(out / 'sealed_test_features.csv', index=False)
    test[['order_id', 'actual_delivery_time_min']].to_csv(out / 'sealed_test_labels_protected.csv', index=False)

    metadata = {
        'train_rows': len(train),
        'validation_rows': len(validation),
        'sealed_test_rows': len(test),
        'train_end_exclusive': str(validation['order_timestamp'].min()),
        'validation_end_exclusive': str(test['order_timestamp'].min()),
        'test_start': str(test['order_timestamp'].min()),
        'test_end': str(test['order_timestamp'].max()),
        'test_fraction': test_fraction,
        'labels_separate': True,
        'festival_rows_in_test': int(test['is_festival'].fillna(0).astype(int).sum()) if 'is_festival' in test else None,
        'shifted_festival_rows_in_test': int(test['festival_shift'].fillna(0).astype(int).sum()) if 'festival_shift' in test else None,
    }
    (out / 'split_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='data/processed/orders.csv')
    parser.add_argument('--output', default='data/splits')
    parser.add_argument('--test-fraction', type=float, default=0.15)
    args = parser.parse_args()
    print(json.dumps(create_split(args.input, args.output, args.test_fraction), indent=2))


if __name__ == '__main__':
    main()
