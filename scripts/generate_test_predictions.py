from __future__ import annotations

import sys
from pathlib import Path

import joblib
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.features.feature_engineering import FEATURE_COLUMNS, add_prediction_features


def main() -> None:
    model = joblib.load('artifacts/models/delivery_time_model.joblib')
    test = add_prediction_features(pd.read_csv('data/splits/sealed_test_features.csv', parse_dates=['order_timestamp']))
    if 'actual_delivery_time_min' in test:
        raise ValueError('Sealed-test features contain the target column')
    labels = pd.read_csv('data/splits/sealed_test_labels_protected.csv')
    if len(test) != len(labels) or not test['order_id'].reset_index(drop=True).equals(labels['order_id'].reset_index(drop=True)):
        raise ValueError('Sealed-test features and labels do not match in row count and order_id sequence')
    prediction = model.predict(test[FEATURE_COLUMNS])
    output = pd.DataFrame({
        'order_id': test['order_id'],
        'predicted_delivery_time_min': prediction,
    })
    destination = Path('data/predictions/sealed_test_predictions.csv')
    destination.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(destination, index=False)
    print(f'Wrote {len(output):,} predictions to {destination}')


if __name__ == '__main__':
    main()
