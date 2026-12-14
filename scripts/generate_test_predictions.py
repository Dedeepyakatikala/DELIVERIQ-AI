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
