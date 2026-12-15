CREATE TABLE IF NOT EXISTS city_zones (
    city_zone_id TEXT PRIMARY KEY,
    city TEXT NOT NULL,
    zone_name TEXT NOT NULL,
    zone_category TEXT
);

CREATE TABLE IF NOT EXISTS restaurants (
    restaurant_id TEXT PRIMARY KEY,
    restaurant_name TEXT,
    city_zone_id TEXT REFERENCES city_zones(city_zone_id),
    average_prep_time_min NUMERIC(6,2)
);

CREATE TABLE IF NOT EXISTS riders (
    rider_id TEXT PRIMARY KEY,
    rider_rating NUMERIC(3,2) CHECK (rider_rating BETWEEN 1 AND 5),
    vehicle_type TEXT,
    vehicle_condition TEXT
);

CREATE TABLE IF NOT EXISTS festivals (
    festival_id BIGSERIAL PRIMARY KEY,
    festival_name TEXT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    city TEXT,
    CHECK (end_date >= start_date)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    restaurant_id TEXT REFERENCES restaurants(restaurant_id),
    rider_id TEXT REFERENCES riders(rider_id),
    city_zone_id TEXT REFERENCES city_zones(city_zone_id),
    order_timestamp TIMESTAMPTZ NOT NULL,
    state TEXT,
    distance_km NUMERIC(6,3) CHECK (distance_km >= 0),
    estimated_prep_time_min NUMERIC(6,2),
    actual_prep_time_min NUMERIC(6,2),
    weather_condition TEXT,
    weather_source TEXT NOT NULL DEFAULT 'unknown',
    temperature_c NUMERIC(5,2),
    rainfall_mm NUMERIC(8,3),
    traffic_level TEXT CHECK (traffic_level IN ('Low', 'Medium', 'High', 'Jam')),
    route_duration_min NUMERIC(8,2),
    rider_rating NUMERIC(3,2),
    active_rider_orders INTEGER CHECK (active_rider_orders >= 0),
    vehicle_type TEXT,
    vehicle_condition TEXT,
    order_hour SMALLINT,
    order_day TEXT,
    is_weekend SMALLINT CHECK (is_weekend IN (0,1)),
    is_peak_hour SMALLINT CHECK (is_peak_hour IN (0,1)),
    is_festival SMALLINT CHECK (is_festival IN (0,1)),
    festival_shift SMALLINT CHECK (festival_shift IN (0,1)),
    festival_name TEXT,
    demand_level TEXT,
    actual_delivery_time_min NUMERIC(8,2) CHECK (actual_delivery_time_min >= 0),
    data_source TEXT,
    is_synthetic SMALLINT CHECK (is_synthetic IN (0,1))
);
