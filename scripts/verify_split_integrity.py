import json
from pathlib import Path

import pandas as pd


def verify(split_dir: str = 'data/splits') -> dict:
    out = Path(split_dir)
    train = pd.read_csv(out / 'train.csv', parse_dates=['order_timestamp'])
    validation = pd.read_csv(out / 'validation.csv', parse_dates=['order_timestamp'])
    test = pd.read_csv(out / 'sealed_test_features.csv', parse_dates=['order_timestamp'])

    if 'actual_delivery_time_min' in test.columns:
        raise ValueError('Sealed test feature file contains the target column')
    if train.empty or validation.empty or test.empty:
        raise ValueError('Train, validation, and sealed test splits must all contain rows')
    total_rows = len(train) + len(validation) + len(test)
    if len(test) / total_rows < 0.15:
        raise ValueError('Sealed test set must contain at least 15% of all rows')
    if not train['order_timestamp'].max() < validation['order_timestamp'].min():
        raise ValueError('Train and validation timestamps overlap or are out of order')
    if not validation['order_timestamp'].max() < test['order_timestamp'].min():
        raise ValueError('Validation and sealed test timestamps overlap or are out of order')
    train_ids = set(train['order_id'])
    validation_ids = set(validation['order_id'])
    test_ids = set(test['order_id'])
    if train_ids & validation_ids or train_ids & test_ids or validation_ids & test_ids:
        raise ValueError('Order IDs overlap between temporal splits')

    result = {
        'status': 'valid',
        'train_max': str(train['order_timestamp'].max()),
        'validation_range': [str(validation['order_timestamp'].min()), str(validation['order_timestamp'].max())],
        'test_min': str(test['order_timestamp'].min()),
        'sealed_test_target_excluded': True,
    }
    print(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    verify()
