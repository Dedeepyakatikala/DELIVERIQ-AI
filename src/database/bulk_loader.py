from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import MetaData, Table, create_engine
from sqlalchemy.dialects.postgresql import insert

from src.data.validate_data import validate_orders

ORDER_COLUMNS = [
    'order_id', 'restaurant_id', 'rider_id', 'city_zone_id', 'order_timestamp', 'state',
    'distance_km', 'estimated_prep_time_min', 'actual_prep_time_min', 'weather_condition',
    'weather_source', 'temperature_c', 'rainfall_mm', 'traffic_level', 'route_duration_min', 'rider_rating',
    'active_rider_orders', 'vehicle_type', 'vehicle_condition', 'order_hour', 'order_day',
    'is_weekend', 'is_peak_hour', 'is_festival', 'festival_shift', 'festival_name', 'demand_level',
    'actual_delivery_time_min', 'data_source', 'is_synthetic',
]


def _python_value(value):
    if pd.isna(value):
        return None
    if hasattr(value, 'to_pydatetime'):
        return value.to_pydatetime()
    if hasattr(value, 'item'):
        return value.item()
    return value


def _insert_rows(connection, table: Table, frame: pd.DataFrame, chunk_size: int) -> int:
    if frame.empty:
        return 0
    primary_keys = list(table.primary_key.columns)
    if len(primary_keys) != 1:
        raise ValueError(f'{table.name} must have a single-column primary key')
    statement = insert(table).on_conflict_do_nothing(index_elements=primary_keys)
    inserted = 0
    columns = set(table.columns.keys())
    for offset in range(0, len(frame), chunk_size):
        chunk = frame.iloc[offset:offset + chunk_size]
        records = [
            {key: _python_value(value) for key, value in row.items() if key in columns}
            for row in chunk.to_dict(orient='records')
        ]
        result = connection.execute(statement, records)
        inserted += max(result.rowcount or 0, 0)
    return inserted


def load_csv(csv_path: str, table_name: str = 'orders', database_url: str | None = None, chunk_size: int = 10_000) -> int:
    """Load a wide CSV into the normalized PostgreSQL schema, idempotently.

    The schema and indexes must be created first with the SQL files under ``sql/``.
    Repeated loads skip rows whose primary keys already exist.
    """
    if table_name != 'orders':
        raise ValueError('Only the orders table is supported; dimension tables are populated automatically')
    if not database_url:
        raise ValueError('database_url is required')
    if chunk_size < 1:
        raise ValueError('chunk_size must be at least 1')

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        if engine.dialect.name != 'postgresql':
            raise ValueError('The normalized loader requires PostgreSQL and the schema in sql/schema.sql')

        frame = pd.read_csv(Path(csv_path), parse_dates=['order_timestamp'])
        frame, issues = validate_orders(frame)
        if frame.empty:
            raise ValueError('No valid orders remain after data validation. ' + '; '.join(issues))
        if issues:
            print('Data validation: ' + '; '.join(issues))

        frame['city_zone_id'] = frame['city'].astype(str).str.strip() + '::' + frame['city_zone'].astype(str).str.strip()

        zones = frame[['city_zone_id', 'city', 'city_zone']].drop_duplicates('city_zone_id').rename(columns={'city_zone': 'zone_name'})
        restaurants = (
            frame.dropna(subset=['restaurant_id'])
            .groupby('restaurant_id', as_index=False)
            .agg(city_zone_id=('city_zone_id', 'first'), average_prep_time_min=('estimated_prep_time_min', 'mean'))
        )
        restaurants.insert(1, 'restaurant_name', None)

        def most_common(series: pd.Series):
            modes = series.dropna().mode()
            return modes.iloc[0] if len(modes) else None

        riders = (
            frame.dropna(subset=['rider_id'])
            .groupby('rider_id', as_index=False)
            .agg(
                rider_rating=('rider_rating', 'mean'),
                vehicle_type=('vehicle_type', most_common),
                vehicle_condition=('vehicle_condition', most_common),
            )
        )

        for column in ORDER_COLUMNS:
            if column not in frame:
                frame[column] = 'unknown' if column == 'weather_source' else None
        orders = frame[ORDER_COLUMNS].drop_duplicates('order_id')

        metadata = MetaData()
        tables = {
            name: Table(name, metadata, autoload_with=engine)
            for name in ('city_zones', 'restaurants', 'riders', 'orders')
        }
        with engine.begin() as connection:
            _insert_rows(connection, tables['city_zones'], zones, chunk_size)
            _insert_rows(connection, tables['restaurants'], restaurants, chunk_size)
            _insert_rows(connection, tables['riders'], riders, chunk_size)
            return _insert_rows(connection, tables['orders'], orders, chunk_size)
    finally:
        engine.dispose()
