import pandas as pd

from src.features.feature_engineering import FEATURE_COLUMNS, add_prediction_features


def test_prediction_features_cover_model_columns_and_operational_conditions():
    orders = pd.DataFrame([{
        'order_timestamp': '2025-10-03 19:00:00',
        'distance_km': 5.0,
        'estimated_prep_time_min': 20.0,
        'temperature_c': 27.0,
        'rainfall_mm': 4.0,
        'rider_rating': 4.5,
        'active_rider_orders': 2,
        'is_festival': 1,
        'city': 'Chennai',
        'city_zone': 'South',
        'weather_condition': 'Rain',
        'traffic_level': 'High',
        'vehicle_type': 'Motorcycle',
    }])

    result = add_prediction_features(orders)

    assert set(FEATURE_COLUMNS).issubset(result.columns)
    assert result.loc[0, 'order_hour'] == 19
    assert result.loc[0, 'is_peak_hour'] == 1
    assert result.loc[0, 'demand_level'] == 'Very High'
    assert result.loc[0, 'distance_band'] == 'Medium'
    assert result.loc[0, 'rainfall_intensity'] == 'Light'
    assert result.loc[0, 'traffic_score'] == 3


def test_missing_optional_order_time_is_handled_without_target_leakage():
    orders = pd.DataFrame([{
        'order_timestamp': '2025-02-03 10:00:00',
        'distance_km': 2.0,
        'estimated_prep_time_min': 12.0,
        'temperature_c': 24.0,
        'rainfall_mm': 0.0,
        'rider_rating': 4.0,
        'active_rider_orders': 1,
        'is_festival': 0,
        'city': 'Pune',
        'city_zone': 'Central',
        'weather_condition': 'Clear',
        'traffic_level': 'Low',
        'vehicle_type': 'Scooter',
    }])

    result = add_prediction_features(orders)

    assert result.loc[0, 'route_duration_min'] == 6.0
    assert result.loc[0, 'demand_level'] == 'Normal'
    assert 'actual_delivery_time_min' not in result
