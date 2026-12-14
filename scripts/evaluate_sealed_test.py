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
    train = pd.read_csv(split / 'train.csv')
    validation = pd.read_csv(split / 'validation.csv')
    development = pd.concat([train, validation], ignore_index=True)
    baseline_prediction = float(development['actual_delivery_time_min'].median())
    baseline = regression_metrics(actual, [baseline_prediction] * len(actual))
    if 'is_festival' not in test_features:
        raise ValueError('The sealed test set must include is_festival to report the shifted slice')
    festival_mask = test_features['is_festival'].fillna(0).astype(int).eq(1)
    normal_mask = ~festival_mask
    if not festival_mask.any() or not normal_mask.any():
        raise ValueError('The sealed test must include both festival and normal orders; regenerate data with the current 730-day generator')
    shifted_mask = test_features.get('festival_shift', test_features['is_festival']).fillna(0).astype(int).eq(1)
    earlier_festival_mask = festival_mask & ~shifted_mask
    if not shifted_mask.any():
        raise ValueError('The latest sealed test has no shifted festival orders; regenerate with the current 730-day generator')

    error_frame = test_features[['order_id']].copy()
    error_frame['actual_delivery_time_min'] = actual.to_numpy()
    error_frame['predicted_delivery_time_min'] = predicted
    error_frame['absolute_error_min'] = (error_frame['actual_delivery_time_min'] - error_frame['predicted_delivery_time_min']).abs()
    error_frame['traffic_level'] = test_features.get('traffic_level', 'Unknown')
    error_frame['weather_condition'] = test_features.get('weather_condition', 'Unknown')
    error_frame['city_zone'] = test_features.get('city_zone', 'Unknown')
    error_frame['is_festival'] = test_features['is_festival'].to_numpy()

    def subgroup_metrics(mask) -> dict:
        return {
            'rows': int(mask.sum()),
            'model': regression_metrics(actual.loc[mask], predicted[mask.to_numpy()]),
            'median_baseline': regression_metrics(actual.loc[mask], [baseline_prediction] * int(mask.sum())),
        }

    residual_slices = {}
    for column in ('traffic_level', 'weather_condition', 'city_zone'):
        groups = {}
        for value, indices in error_frame.groupby(column, dropna=False).groups.items():
            label = 'Unknown' if pd.isna(value) else str(value)
            groups[label] = {
                'rows': int(len(indices)),
                'mae_min': round(float(error_frame.loc[indices, 'absolute_error_min'].mean()), 4),
            }
        residual_slices[column] = groups

    residual_slices['distance_band'] = {}
    distance_band = pd.cut(test_features['distance_km'], bins=[0, 3, 7, 15, 100], labels=['Short', 'Medium', 'Long', 'Very Long'])
    for value, indices in error_frame.groupby(distance_band, observed=True).groups.items():
        residual_slices['distance_band'][str(value)] = {
            'rows': int(len(indices)),
            'mae_min': round(float(error_frame.loc[indices, 'absolute_error_min'].mean()), 4),
        }

    output = {
        'evaluation_status': 'sealed-test-final-one-pass',
        'rows': len(test_labels),
        'baseline': {'name': 'development-set median', 'value_min': baseline_prediction, 'metrics': baseline},
        'model': {'name': 'selected validation model', 'metrics': metrics},
        'festival_shift': {
            'slice': 'second-year festival orders with increased demand, traffic and preparation time in the latest chronological sealed-test period',
            'shifted_festival': subgroup_metrics(shifted_mask),
            'earlier_regime_festival_reference': subgroup_metrics(earlier_festival_mask) if earlier_festival_mask.any() else None,
            'normal_period': subgroup_metrics(normal_mask),
        },
        'error_analysis': {
            'slices': residual_slices,
            'largest_absolute_errors': error_frame.nlargest(10, 'absolute_error_min').to_dict(orient='records'),
        },
    }
    Path('docs').mkdir(exist_ok=True)
    Path('docs/sealed_test_evaluation.json').write_text(json.dumps(output, indent=2), encoding='utf-8')
    return output


if __name__ == '__main__':
    print(json.dumps(evaluate_once(), indent=2))
