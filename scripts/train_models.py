from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.features.feature_engineering import FEATURE_COLUMNS, add_prediction_features
from src.models.evaluate import regression_metrics


def main() -> None:
    split = Path('data/splits')
    train = add_prediction_features(pd.read_csv(split / 'train.csv', parse_dates=['order_timestamp']))
    validation = add_prediction_features(pd.read_csv(split / 'validation.csv', parse_dates=['order_timestamp']))

    numeric = [
        column for column in FEATURE_COLUMNS
        if column not in {'city', 'city_zone', 'weather_condition', 'traffic_level', 'vehicle_type', 'demand_level'}
    ]
    categorical = ['city', 'city_zone', 'weather_condition', 'traffic_level', 'vehicle_type', 'demand_level']

    numeric_transformer = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
    ])
    categorical_transformer = Pipeline([
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('encoder', OneHotEncoder(handle_unknown='ignore', sparse_output=False)),
    ])
    preprocessor = ColumnTransformer([
        ('numeric', numeric_transformer, numeric),
        ('categorical', categorical_transformer, categorical),
    ])

    target = 'actual_delivery_time_min'
    candidates = {
        'random_forest': RandomForestRegressor(n_estimators=80, min_samples_leaf=3, random_state=42, n_jobs=-1),
        'hist_gradient_boosting': HistGradientBoostingRegressor(max_iter=120, learning_rate=0.08, random_state=42),
    }

    median = float(train[target].median())
    baseline = regression_metrics(validation[target], [median] * len(validation))
    comparison = {'median_baseline': baseline}
    fitted = {}

    for name, estimator in candidates.items():
        model = Pipeline([('preprocessor', preprocessor), ('model', estimator)])
        model.fit(train[FEATURE_COLUMNS], train[target])
        prediction = model.predict(validation[FEATURE_COLUMNS])
        comparison[name] = regression_metrics(validation[target], prediction)
        fitted[name] = model

    selected_name = min(comparison.keys() - {'median_baseline'}, key=lambda name: comparison[name]['mae'])
    selected = fitted[selected_name]

    artifact_dir = Path('artifacts/models')
    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(selected, artifact_dir / 'delivery_time_model.joblib')
    joblib.dump(selected.named_steps['preprocessor'], artifact_dir / 'preprocessor.joblib')

    metadata = {
        'model_version': datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S'),
        'dataset_version': 'synthetic-v2-india-state-cities-seed42',
        'selected_model': selected_name,
        'feature_columns': FEATURE_COLUMNS,
        'prediction_stage': 'order-placement-estimate',
        'training_timestamp': datetime.now(timezone.utc).isoformat(),
        'validation_metrics': comparison,
        'primary_metric': 'mae',
        'sealed_test_used': False,
    }
    (artifact_dir / 'model_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print(json.dumps(comparison, indent=2))
    print(f'Selected: {selected_name}')


if __name__ == '__main__':
    main()
