# Data Documentation

## Source strategy

The project is designed to accept the Hugging Face Zomato delivery mirror and Kaggle source, but it does not redistribute data until licence terms are explicitly verified.

- Hugging Face: https://huggingface.co/datasets/allenborochin/zomato_delivery_EDA
- Kaggle: https://www.kaggle.com/datasets/saurabhbadole/zomato-delivery-operations-analytics-dataset

A mirror licence does not replace the original dataset's terms. The repository therefore provides a seeded synthetic fallback and source labels rather than assuming licensing or column availability.

The bundled `data/processed/orders.csv` contains 500,000 synthetic historical rows. The synthetic rows are not real delivery transactions. `scripts/prepare_submission.py` regenerates this dataset; no external data is fetched by that pipeline. The dashboard's Public Restaurant Directory separately uses live public OpenStreetMap listings; those are business/place records, not order records.

## Internal schema

The current generated CSV columns are: `order_id`, `order_timestamp`, `city`, `state`, `city_zone`, `restaurant_id`, `rider_id`, `distance_km`, `estimated_prep_time_min`, `actual_prep_time_min`, `weather_condition`, `weather_source`, `temperature_c`, `rainfall_mm`, `traffic_level`, `route_duration_min`, `rider_rating`, `active_rider_orders`, `vehicle_type`, `vehicle_condition`, `order_hour`, `order_day`, `is_weekend`, `is_peak_hour`, `is_festival`, `festival_shift`, `festival_name`, `demand_level`, `actual_delivery_time_min`, `data_source`, and `is_synthetic`. `actual_delivery_time_min` is the only target. The API accepts free-text Indian city/town names and a state/UT selection.

## Synthetic assumptions

The default seed is 42. The generator samples a representative city in each of India's states and union territories and can create 500,000 rows over 730 days. Second-year festival periods intentionally have stronger demand, heavier traffic and longer kitchen preparation than earlier periods, placing a shifted festival slice in the latest 15% chronological test window. Delivery duration increases with distance, preparation, traffic, rainfall, workload, peak hours, festivals, and rider-rating deviation. City itself does not alter the generated target, so the model estimate is based on operational conditions rather than unsupported city-level assumptions. Gaussian noise creates realistic exceptions. `weather_source` is the additive schema-evolution field.

Synthetic records are marked `data_source=synthetic` and `is_synthetic=1`. They must not be presented as real transactions.

## Leakage protection

The current split script partitions chronologically with at least 15% in the latest sealed-test period, excludes `actual_delivery_time_min` from sealed-test features, and stores labels in a separate file. The legacy 5,000-row split copied the target into its sealed feature file; its historical metrics are therefore not a valid sealed-test result. Regenerate a clean split before reporting results for the current generator.

## Known limitations

- Public source availability and licence must be checked by the operator.
- The verified sample is synthetic and not geographically representative.
- Cities are represented by one generated city per state/UT, not by a population-weighted sample of India's delivery market.
- Festival windows are simplified calendar assumptions; the shifted 2025 period is deliberately more congested and busy than earlier festival periods.
- External APIs are optional and may produce missing values.
- SQL historical features are implemented but require PostgreSQL loading to execute at database scale.
