# Evaluation

The split script creates chronological train, validation, and latest sealed-test partitions. The corrected script excludes `actual_delivery_time_min` from `sealed_test_features.csv`, writes labels to `sealed_test_labels_protected.csv`, and the integrity check rejects target leakage and overlapping IDs/timestamps.

The metrics below are historical results from the earlier 5,000-row `synthetic-v1` dataset. That version duplicated the target into the sealed-test feature file, so these numbers must not be reported as a valid sealed-test result for the current code.

- Median baseline MAE: 11.5765
- Random Forest MAE: 5.2151
- HistGradientBoosting MAE: 4.6739
- Selected model: HistGradientBoosting
- Sealed-test MAE: 4.6030
- Sealed-test RMSE: 5.8164
- Sealed-test R²: 0.8230
- Within 5 minutes: 61.6%
- Within 10 minutes: 90.4%

Regenerate data and splits using the current scripts, train on train/validation only, and evaluate the new sealed test once before reporting current results. Synthetic results must not be interpreted as public-dataset performance.
