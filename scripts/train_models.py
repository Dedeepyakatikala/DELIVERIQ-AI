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
    def make_pipeline(estimator):
        preprocessor = ColumnTransformer([
            ('numeric', numeric_transformer, numeric),
            ('categorical', categorical_transformer, categorical),
        ])
        return Pipeline([('preprocessor', preprocessor), ('model', estimator)])

    target = 'actual_delivery_time_min'
    candidates = {
        'random_forest': RandomForestRegressor(n_estimators=80, min_samples_leaf=3, random_state=42, n_jobs=-1),
        'hist_gradient_boosting': HistGradientBoostingRegressor(max_iter=80, learning_rate=0.08, random_state=42),
    }

    median = float(train[target].median())
    baseline = regression_metrics(validation[target], [median] * len(validation))
    comparison = {'median_baseline': baseline}
    fitted = {}

    for name, estimator in candidates.items():
        model = make_pipeline(estimator)
        model.fit(train[FEATURE_COLUMNS], train[target])
        prediction = model.predict(validation[FEATURE_COLUMNS])
        comparison[name] = regression_metrics(validation[target], prediction)
        fitted[name] = model

    # Tune only the family with the lower validation MAE from the initial
    # Random Forest vs. HistGradientBoosting comparison.
    winning_family = min(candidates, key=lambda name: comparison[name]['mae'])
    if winning_family == 'random_forest':
        tuning_grid = {
            'random_forest_tuned_120_leaf2': RandomForestRegressor(n_estimators=120, min_samples_leaf=2, random_state=42, n_jobs=-1),
            'random_forest_tuned_120_leaf5': RandomForestRegressor(n_estimators=120, min_samples_leaf=5, random_state=42, n_jobs=-1),
        }
    else:
        tuning_grid = {
            'hist_gradient_boosting_tuned_120': HistGradientBoostingRegressor(max_iter=120, learning_rate=0.08, random_state=42),
            'hist_gradient_boosting_tuned_160': HistGradientBoostingRegressor(max_iter=160, learning_rate=0.06, random_state=42),
        }
    for name, estimator in tuning_grid.items():
        model = make_pipeline(estimator)
        model.fit(train[FEATURE_COLUMNS], train[target])
        comparison[name] = regression_metrics(validation[target], model.predict(validation[FEATURE_COLUMNS]))
        fitted[name] = model

    eligible = [name for name in comparison if name != 'median_baseline']
    selected_name = min(eligible, key=lambda name: comparison[name]['mae'])
    selected = fitted[selected_name]
    # Once settings are selected on validation, refit on all development data.
    development = pd.concat([train, validation], ignore_index=True)
    final_model = make_pipeline(selected.named_steps['model'])
    final_model.fit(development[FEATURE_COLUMNS], development[target])

    artifact_dir = Path('artifacts/models')
    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_model, artifact_dir / 'delivery_time_model.joblib')
    joblib.dump(final_model.named_steps['preprocessor'], artifact_dir / 'preprocessor.joblib')

    metadata = {
        'model_version': datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S'),
        'dataset_version': 'synthetic-v3-india-state-cities-festival-shift-seed42',
        'selected_model': selected_name,
        'tuned_family': winning_family,
        'feature_columns': FEATURE_COLUMNS,
        'prediction_stage': 'order-placement-estimate',
        'training_timestamp': datetime.now(timezone.utc).isoformat(),
        'validation_metrics': comparison,
        'primary_metric': 'mae',
        'sealed_test_used': False,
    }
    (artifact_dir / 'model_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    table = [
        '# Validation Model Comparison',
        '',
        'Development validation results only; do not use these values as sealed-test scores.',
        '',
        '| Candidate | MAE (min) | RMSE (min) | R² | Within 5 min | Within 10 min |',
        '|---|---:|---:|---:|---:|---:|',
    ]
    for name, scores in sorted(comparison.items(), key=lambda item: item[1]['mae']):
        selected_mark = ' **(selected)**' if name == selected_name else ''
        table.append(
            f"| {name}{selected_mark} | {scores['mae']:.4f} | {scores['rmse']:.4f} | {scores['r2']:.4f} "
            f"| {scores['within_5_min_pct']:.1f}% | {scores['within_10_min_pct']:.1f}% |"
        )
    Path('docs/model_comparison.md').write_text('\n'.join(table) + '\n', encoding='utf-8')
    print(json.dumps(comparison, indent=2))
    print(f'Selected: {selected_name}')


if __name__ == '__main__':
    main()
