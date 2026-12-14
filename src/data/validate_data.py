from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = [
    'order_id', 'order_timestamp', 'city', 'city_zone', 'restaurant_id', 'rider_id',
    'distance_km', 'estimated_prep_time_min', 'weather_condition', 'temperature_c',
    'rainfall_mm', 'traffic_level', 'rider_rating', 'active_rider_orders',
    'vehicle_type', 'vehicle_condition', 'is_festival', 'actual_delivery_time_min',
]

VALID_TRAFFIC = {'Low', 'Medium', 'High', 'Jam'}
VALID_VEHICLES = {'Motorcycle', 'Scooter', 'Bicycle', 'Other'}


def validate_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    data = df.copy()
    issues: list[str] = []
    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        return data, [f'Missing required columns: {", ".join(missing)}']

    data['order_timestamp'] = pd.to_datetime(data['order_timestamp'], errors='coerce')
    data = data.drop_duplicates(subset=['order_id'])

    valid_distance = data['distance_km'].between(0.1, 50)
    valid_prep = data['estimated_prep_time_min'].between(1, 120)
    valid_rating = data['rider_rating'].between(1, 5)
    valid_duration = data['actual_delivery_time_min'].between(5, 180)
    valid_coordinates = True
    if 'latitude' in data and 'longitude' in data:
        valid_coordinates = data['latitude'].between(-90, 90).fillna(True) & data['longitude'].between(-180, 180).fillna(True)

    valid_mask = valid_distance & valid_prep & valid_rating & valid_duration & valid_coordinates & data['order_timestamp'].notna()
    invalid_count = int((~valid_mask).sum())
    if invalid_count:
        issues.append(f'Rejected {invalid_count} rows with invalid timestamps, ranges, or coordinates')
    data = data.loc[valid_mask].copy()

    data['traffic_level'] = data['traffic_level'].where(data['traffic_level'].isin(VALID_TRAFFIC), 'Medium')
    data['vehicle_type'] = data['vehicle_type'].where(data['vehicle_type'].isin(VALID_VEHICLES), 'Other')
    for column in ('weather_condition', 'city', 'city_zone', 'vehicle_condition'):
        data[column] = data[column].fillna('Unknown').astype(str)
    if 'weather_source' in data:
        data['weather_source'] = data['weather_source'].fillna('unknown').astype(str)

    data['order_hour'] = data['order_timestamp'].dt.hour
    data['order_day'] = data['order_timestamp'].dt.day_name()
    data['is_weekend'] = data['order_timestamp'].dt.dayofweek.ge(5).astype(int)
    data['is_peak_hour'] = data['order_hour'].isin([12, 13, 18, 19, 20, 21]).astype(int)
    data['demand_level'] = data['traffic_level'].map({'Low': 'Normal', 'Medium': 'Normal', 'High': 'High', 'Jam': 'Very High'})

    return data.reset_index(drop=True), issues
