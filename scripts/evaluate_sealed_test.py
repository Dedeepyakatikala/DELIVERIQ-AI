from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.features.feature_engineering import FEATURE_COLUMNS, add_prediction_features
from src.models.evaluate import regression_metrics


def evaluate_once(split_dir: str = 'data/splits') -> dict:
    model_path = Path('artifacts/models/delivery_time_model.joblib')
    if not model_path.exists():
        raise FileNotFoundError('Train the model before sealed-test evaluation')

    split = Path(split_dir)
    test_features = add_prediction_features(pd.read_csv(split / 'sealed_test_features.csv', parse_dates=['order_timestamp']))
    test_labels = pd.read_csv(split / 'sealed_test_labels_protected.csv')
    if 'actual_delivery_time_min' in test_features.columns:
        raise ValueError('Sealed test features contain the target column')
    if len(test_features) != len(test_labels) or not test_features['order_id'].reset_index(drop=True).equals(test_labels['order_id'].reset_index(drop=True)):
        raise ValueError('Sealed test labels do not match feature rows in order_id sequence')
    model = joblib.load(model_path)
    predicted = model.predict(test_features[FEATURE_COLUMNS])

    actual = test_labels['actual_delivery_time_min']
    metrics = regression_metrics(actual, predicted)
    output = {
        'evaluation_status': 'sealed-test-final-one-pass',
        'rows': len(test_labels),
        'metrics': metrics,
    }
    Path('docs').mkdir(exist_ok=True)
    Path('docs/sealed_test_evaluation.json').write_text(json.dumps(output, indent=2), encoding='utf-8')
    return output


if __name__ == '__main__':
    print(json.dumps(evaluate_once(), indent=2))
