import pandas as pd

from src.data.validate_data import validate_orders


def test_invalid_distance_is_rejected():
    frame = pd.DataFrame({
        'order_id': ['a'], 'order_timestamp': ['2025-01-01'], 'city': ['Bengaluru'],
        'city_zone': ['Central'], 'restaurant_id': ['r'], 'rider_id': ['x'],
        'distance_km': [-1], 'estimated_prep_time_min': [15], 'weather_condition': ['Clear'],
        'temperature_c': [25], 'rainfall_mm': [0], 'traffic_level': ['Medium'],
        'rider_rating': [4.2], 'active_rider_orders': [1], 'vehicle_type': ['Motorcycle'],
        'vehicle_condition': ['Good'], 'is_festival': [0], 'actual_delivery_time_min': [30],
    })
    clean, issues = validate_orders(frame)
    assert clean.empty
    assert issues
