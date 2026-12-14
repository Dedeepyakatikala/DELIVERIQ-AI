# Data Documentation

## Source strategy

The project is designed to accept the Hugging Face Zomato delivery mirror and Kaggle source, but it does not redistribute data until licence terms are explicitly verified.

- Hugging Face: https://huggingface.co/datasets/allenborochin/zomato_delivery_EDA
- Kaggle: https://www.kaggle.com/datasets/saurabhbadole/zomato-delivery-operations-analytics-dataset

A mirror licence does not replace the original dataset's terms. The repository therefore provides a seeded synthetic fallback and source labels rather than assuming licensing or column availability.

## Internal schema

The analytical data includes order, rider, restaurant, zone, city, state/union territory, timestamp, distance, preparation, weather, traffic, routing, festival, demand, and delivery-duration fields. `actual_delivery_time_min` is the only target. The API accepts free-text Indian city/town names and a state/UT selection.

## Synthetic assumptions

The default seed is 42. The generator samples a representative city in each of India's states and union territories; it can create 500,000 rows. Delivery duration increases with distance, preparation, traffic, rainfall, workload, peak hours, festivals, and rider-rating deviation. City itself does not alter the generated target, so the model estimate is based on operational conditions rather than unsupported city-level assumptions. Gaussian noise creates realistic exceptions.

Synthetic records are marked `data_source=synthetic` and `is_synthetic=1`. They must not be presented as real transactions.

## Leakage protection

The current split script partitions chronologically, excludes `actual_delivery_time_min` from sealed-test features, and stores labels in a separate file. The legacy 5,000-row split copied the target into its sealed feature file; its historical metrics are therefore not a valid sealed-test result. Regenerate a clean split before reporting results for the current generator.

## Known limitations

- Public source availability and licence must be checked by the operator.
- The verified sample is synthetic and not geographically representative.
- External APIs are optional and may produce missing values.
- SQL historical features are implemented but require PostgreSQL loading to execute at database scale.
