from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42


def generate_orders(row_count: int = 500_000, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    start = pd.Timestamp('2024-01-01 08:00:00')
    # Two years place festival periods in the newest 15% temporal test window,
    # making the announced distribution-shift evaluation reproducible.
    seconds = rng.integers(0, 730 * 24 * 3600, size=row_count)
    timestamps = pd.Series(start + pd.to_timedelta(seconds, unit='s'))

    zones = np.array(['Central', 'North', 'South', 'East', 'West'])
    locations = [
        ('Andhra Pradesh', 'Visakhapatnam'), ('Arunachal Pradesh', 'Itanagar'),
        ('Assam', 'Guwahati'), ('Bihar', 'Patna'), ('Chhattisgarh', 'Raipur'),
        ('Goa', 'Panaji'), ('Gujarat', 'Ahmedabad'), ('Haryana', 'Gurugram'),
        ('Himachal Pradesh', 'Shimla'), ('Jharkhand', 'Ranchi'),
        ('Karnataka', 'Bengaluru'), ('Kerala', 'Kochi'), ('Madhya Pradesh', 'Indore'),
        ('Maharashtra', 'Mumbai'), ('Manipur', 'Imphal'), ('Meghalaya', 'Shillong'),
        ('Mizoram', 'Aizawl'), ('Nagaland', 'Kohima'), ('Odisha', 'Bhubaneswar'),
        ('Punjab', 'Ludhiana'), ('Rajasthan', 'Jaipur'), ('Sikkim', 'Gangtok'),
        ('Tamil Nadu', 'Chennai'), ('Telangana', 'Hyderabad'), ('Tripura', 'Agartala'),
        ('Uttar Pradesh', 'Lucknow'), ('Uttarakhand', 'Dehradun'), ('West Bengal', 'Kolkata'),
        ('Delhi', 'New Delhi'), ('Jammu and Kashmir', 'Srinagar'),
        ('Ladakh', 'Leh'), ('Puducherry', 'Puducherry'),
        ('Chandigarh', 'Chandigarh'), ('Andaman and Nicobar Islands', 'Port Blair'),
        ('Dadra and Nagar Haveli and Daman and Diu', 'Daman'),
        ('Lakshadweep', 'Kavaratti')
    ]
    location_index = rng.integers(0, len(locations), row_count)
    states = np.array([item[0] for item in locations])[location_index]
    cities = np.array([item[1] for item in locations])[location_index]
    weather = np.array(['Clear', 'Cloudy', 'Rain', 'Heavy Rain'])
    traffic = np.array(['Low', 'Medium', 'High', 'Jam'])
    vehicles = np.array(['Motorcycle', 'Scooter', 'Bicycle', 'Other'])

    hour = timestamps.dt.hour
    is_peak = np.isin(hour, [12, 13, 18, 19, 20, 21]).astype(int)
    is_weekend = timestamps.dt.dayofweek.ge(5).astype(int)
    is_festival = (
        ((timestamps.dt.month == 10) & timestamps.dt.day.between(1, 12)) |
        ((timestamps.dt.month == 12) & timestamps.dt.day.between(20, 31))
    ).astype(int)
    # The second-year festival window represents the announced distribution
    # shift: stronger demand, worse traffic, and longer kitchen preparation.
    festival_shift = (is_festival.eq(1) & timestamps.dt.year.ge(2025)).astype(int).to_numpy()

    distance = np.clip(rng.gamma(2.2, 1.8, row_count), 0.1, 50)
    prep = np.clip(rng.normal(18 + 5 * is_peak + 4 * is_festival + 5 * festival_shift, 5, row_count), 5, 60)
    traffic_index = rng.choice([0, 1, 2, 3], row_count, p=[0.25, 0.45, 0.23, 0.07])
    shifted_rows = festival_shift == 1
    if shifted_rows.any():
        traffic_index[shifted_rows] = rng.choice([0, 1, 2, 3], int(shifted_rows.sum()), p=[0.03, 0.17, 0.45, 0.35])
    selected_traffic = traffic[traffic_index]
    weather_index = rng.choice([0, 1, 2, 3], row_count, p=[0.58, 0.25, 0.13, 0.04])
    selected_weather = weather[weather_index]
    rainfall = np.where(selected_weather == 'Heavy Rain', rng.gamma(8, 1.2, row_count),
                       np.where(selected_weather == 'Rain', rng.gamma(3, 1.0, row_count), rng.uniform(0, 0.5, row_count)))
    temperature = np.clip(rng.normal(27, 6, row_count), 8, 48)
    rider_rating = np.clip(rng.normal(4.25, 0.35, row_count), 3.0, 5.0)
    active_orders = rng.poisson(1.2 + is_peak + 1.2 * is_festival + 2.0 * festival_shift, row_count)
    vehicle_index = rng.choice([0, 1, 2, 3], row_count, p=[0.55, 0.30, 0.10, 0.05])
    restaurant_numbers = rng.integers(1, 500, row_count)
    rider_numbers = rng.integers(1, 2500, row_count)

    route_duration = distance * np.array([2.6, 3.0, 3.8, 3.5])[traffic_index]
    duration = (
        8.0 + route_duration + prep * 0.55 + distance * 0.7
        + np.array([0, 3, 9, 16])[traffic_index]
        + rainfall * np.where(rainfall > 8, 0.7, 0.2)
        + active_orders * 2.2 + 4.0 * is_peak + 7.0 * is_festival + 5.0 * festival_shift
        + (5.0 - rider_rating) * 2.5
        + np.array([0, 1, 4, 3])[vehicle_index]
        + rng.normal(0, 5.5, row_count)
    )
    duration = np.clip(duration, 10, 180)

    return pd.DataFrame({
        'order_id': [f'SYN-{index:07d}' for index in range(row_count)],
        'order_timestamp': timestamps,
        'city': cities,
        'state': states,
        'city_zone': rng.choice(zones, row_count),
        'restaurant_id': [f'RST-{location_index[i]:02d}-{restaurant_numbers[i]:04d}' for i in range(row_count)],
        'rider_id': [f'RID-{location_index[i]:02d}-{rider_numbers[i]:05d}' for i in range(row_count)],
        'distance_km': distance,
        'estimated_prep_time_min': prep,
        'actual_prep_time_min': np.clip(prep + rng.normal(0, 4, row_count), 5, 70),
        'weather_condition': selected_weather,
        'weather_source': 'synthetic',
        'temperature_c': temperature,
        'rainfall_mm': rainfall,
        'traffic_level': selected_traffic,
        'route_duration_min': route_duration,
        'rider_rating': rider_rating,
        'active_rider_orders': active_orders,
        'vehicle_type': vehicles[vehicle_index],
        'vehicle_condition': rng.choice(['Good', 'Average', 'Needs Maintenance'], row_count, p=[0.68, 0.27, 0.05]),
        'order_hour': hour,
        'order_day': timestamps.dt.day_name(),
        'is_weekend': is_weekend,
        'is_peak_hour': is_peak,
        'is_festival': is_festival,
        'festival_shift': festival_shift,
        'festival_name': np.where(is_festival == 1, 'Festival Season', None),
        'demand_level': np.where(is_festival == 1, 'Very High', np.where(is_peak == 1, 'High', 'Normal')),
        'actual_delivery_time_min': duration,
        'data_source': 'synthetic',
        'is_synthetic': 1,
    })


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--rows', type=int, default=500_000)
    parser.add_argument('--seed', type=int, default=SEED)
    parser.add_argument('--output', default='data/processed/orders.csv')
    args = parser.parse_args()
    frame = generate_orders(args.rows, args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    print(f'Generated {len(frame):,} rows to {output}')


if __name__ == '__main__':
    main()
