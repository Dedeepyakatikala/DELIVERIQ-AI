import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    'distance_km', 'estimated_prep_time_min', 'temperature_c', 'rainfall_mm',
    'route_duration_min', 'rider_rating', 'active_rider_orders', 'order_hour',
    'is_weekend', 'is_peak_hour', 'is_festival', 'city', 'city_zone',
    'weather_condition', 'traffic_level', 'vehicle_type', 'demand_level',
]


def add_prediction_features(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    timestamps = pd.to_datetime(data['order_timestamp'], errors='coerce')
    data['order_hour'] = data.get('order_hour', timestamps.dt.hour)
    data['is_weekend'] = data.get('is_weekend', timestamps.dt.dayofweek.ge(5).astype(int))
    data['is_peak_hour'] = data.get('is_peak_hour', data['order_hour'].isin([12, 13, 18, 19, 20, 21]).astype(int))
    data['is_festival'] = data.get('is_festival', 0)
    data['demand_level'] = data.get('demand_level', np.where(data['is_festival'].astype(int).eq(1), 'Very High', np.where(data['is_peak_hour'].astype(int).eq(1), 'High', 'Normal')))
    data['hour_sin'] = np.sin(2 * np.pi * data['order_hour'] / 24)
    data['hour_cos'] = np.cos(2 * np.pi * data['order_hour'] / 24)
    data['distance_band'] = pd.cut(data['distance_km'], bins=[0, 3, 7, 15, 100], labels=['Short', 'Medium', 'Long', 'Very Long'])
    data['rainfall_intensity'] = pd.cut(data['rainfall_mm'], bins=[-1, 0.5, 5, 15, 1000], labels=['None', 'Light', 'Moderate', 'Heavy'])
    data['traffic_score'] = data['traffic_level'].map({'Low': 1, 'Medium': 2, 'High': 3, 'Jam': 4}).fillna(2)
    data['weather_severity'] = data['weather_condition'].map({'Clear': 0, 'Cloudy': 1, 'Rain': 2, 'Heavy Rain': 3}).fillna(1)
    data['route_duration_min'] = data.get('route_duration_min', data['distance_km'] * 3)
    return data
