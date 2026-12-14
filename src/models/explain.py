from __future__ import annotations

from src.features.feature_engineering import FEATURE_COLUMNS


FEATURE_LABELS = {
    'distance_km': 'Distance',
    'estimated_prep_time_min': 'Restaurant preparation estimate',
    'temperature_c': 'Temperature',
    'rainfall_mm': 'Rainfall',
    'route_duration_min': 'Estimated route duration',
    'rider_rating': 'Rider rating',
    'active_rider_orders': 'Rider workload',
    'order_hour': 'Order hour',
    'is_weekend': 'Weekend',
    'is_peak_hour': 'Peak hour',
    'is_festival': 'Festival period',
    'city': 'City',
    'city_zone': 'Delivery zone',
    'weather_condition': 'Weather',
    'traffic_level': 'Traffic',
    'vehicle_type': 'Vehicle type',
    'demand_level': 'Demand level',
}


def _json_value(value):
    if hasattr(value, 'item'):
        return value.item()
    if isinstance(value, float):
        return float(value)
    return value


def _human_reason(feature: str, value, contribution: float) -> str:
    direction = 'is associated with an increase' if contribution > 0 else 'is associated with a decrease'
    labels = FEATURE_LABELS.get(feature, feature)

    if feature == 'traffic_level' and str(value) in ('High', 'Jam'):
        return f'{labels} is {value.lower()}, which {direction} in the model’s predicted delivery time.'
    if feature == 'weather_condition' and str(value) in ('Rain', 'Heavy Rain'):
        return f'{labels} is {str(value).lower()}, which {direction} in the model’s predicted delivery time.'
    if feature == 'active_rider_orders':
        return f'The rider has {value} active orders, which {direction} in the model’s prediction.'
    if feature == 'estimated_prep_time_min':
        return f'The restaurant preparation estimate is {value} minutes, which {direction} in the model’s prediction.'
    if feature == 'distance_km':
        return f'The delivery distance is {value} km, which {direction} in the model’s prediction.'
    if feature == 'is_peak_hour' and int(value) == 1:
        return f'This is a peak-hour order, which {direction} in the model’s prediction.'
    if feature == 'is_festival' and int(value) == 1:
        return f'This is a festival-period order, which {direction} in the model’s prediction.'
    if feature == 'rider_rating':
        return f'The rider rating is {value}, which {direction} in the model’s prediction.'
    return f'{labels} ({value}) {direction} in the model’s predicted delivery time.'


def explain_prediction(model, order_frame: dict) -> list[dict]:
    """Build an individual model-attribution explanation for one order."""
    import pandas as pd

    frame = pd.DataFrame([order_frame])
    baseline = float(model.predict(frame[FEATURE_COLUMNS])[0])
    transformed = model.named_steps['preprocessor'].transform(frame[FEATURE_COLUMNS])

    contributions = []
    method = 'deterministic-perturbation'
    try:
        import shap

        explainer = shap.TreeExplainer(model.named_steps['model'])
        shap_values = explainer.shap_values(transformed)
        if hasattr(shap_values, 'ndim') and getattr(shap_values, 'ndim') == 3:
            shap_values = shap_values[0, :, 0]
        elif hasattr(shap_values, 'ndim') and getattr(shap_values, 'ndim') == 2:
            shap_values = shap_values[0]

        feature_names = list(model.named_steps['preprocessor'].get_feature_names_out())
        ranked = sorted(zip(feature_names, shap_values), key=lambda item: abs(float(item[1])), reverse=True)
        method = 'shap-tree-explainer'

        for encoded_name, shap_value in ranked[:8]:
            matched_feature = next((name for name in FEATURE_COLUMNS if encoded_name.startswith(f'numeric__{name}') or encoded_name.startswith(f'categorical__{name}_')), None)
            if matched_feature is None:
                continue
            value = frame[matched_feature].iloc[0]
            contribution = float(shap_value)
            contributions.append({
                'feature': matched_feature,
                'label': FEATURE_LABELS.get(matched_feature, matched_feature),
                'observed_value': _json_value(value),
                'contribution': round(contribution, 3),
                'effect': 'longer' if contribution > 0 else 'shorter',
                'reason': _human_reason(matched_feature, value, contribution),
            })
        if contributions:
            return [{**item, 'attribution_method': method, 'model_prediction': round(baseline, 2)} for item in contributions]
    except Exception:
        pass

    import pandas as pd
    from pathlib import Path

    reference = None
    reference_path = Path('data/processed/orders.csv')
    if reference_path.exists():
        reference = pd.read_csv(reference_path)

    for column in FEATURE_COLUMNS:
        value = frame[column].iloc[0] if column in frame else None
        if value is None:
            continue
        perturbed = frame.copy()
        if reference is not None and column in reference:
            series = reference[column].dropna()
            if len(series) and pd.api.types.is_numeric_dtype(series):
                perturbed[column] = float(series.median())
            elif len(series):
                perturbed[column] = series.mode().iloc[0]
        elif isinstance(value, (int, float)):
            perturbed[column] = 0
        else:
            continue
        alternate = float(model.predict(perturbed[FEATURE_COLUMNS])[0])
        contribution = round(baseline - alternate, 3)
        contributions.append({
            'feature': column,
            'label': FEATURE_LABELS.get(column, column),
            'observed_value': _json_value(value),
            'contribution': contribution,
            'effect': 'longer' if contribution > 0 else 'shorter',
            'reason': _human_reason(column, value, contribution),
            'attribution_method': method,
            'model_prediction': round(baseline, 2),
        })
    return sorted(contributions, key=lambda item: abs(item['contribution']), reverse=True)[:8]
