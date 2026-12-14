# Evaluation

Run `python scripts/prepare_submission.py --rows 500000 --seed 42` to recreate data, split, model, evaluation and predictions. The split is chronological, keeps timestamp ties together, and holds out at least 15% as the latest test period before model training. Target labels are stored separately. The integrity check rejects target leakage and overlapping IDs/timestamps.

Training writes `docs/model_comparison.md` with the median baseline, two model-family results, and validation-only tuning results for the better family. The selected candidate is refit on train plus validation; the sealed test remains unused until the separate evaluation step.

The metrics currently present in `sealed_test_evaluation.json` are historical results from the earlier 5,000-row `synthetic-v1` dataset. That version duplicated the target into the sealed-test feature file, so those numbers must not be reported as a valid sealed-test result for the current code. The reproducible pipeline writes new results only after a clean split and one sealed-test evaluation.

- Median baseline MAE: 11.5765
- Random Forest MAE: 5.2151
- HistGradientBoosting MAE: 4.6739
- Selected model: HistGradientBoosting
- Sealed-test MAE: 4.6030
- Sealed-test RMSE: 5.8164
- Sealed-test R²: 0.8230
- Within 5 minutes: 61.6%
- Within 10 minutes: 90.4%

The current pipeline reports sealed-test MAE for the development-set median baseline beside the selected model, plus RMSE, R², and tolerance rates. It separately evaluates second-year shifted festival orders (higher demand, heavier traffic and longer preparation) against normal-period orders in the latest chronological test set, and reports residual MAE by traffic, weather, zone and distance band. Do not substitute validation metrics for sealed-test results. Commit the refreshed predictions CSV and evaluation JSON from the same run. Synthetic results are not public-dataset performance.
