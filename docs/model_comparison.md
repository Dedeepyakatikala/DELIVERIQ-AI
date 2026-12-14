# Validation Model Comparison

No current-version comparison is committed yet. Run `python scripts/prepare_submission.py --rows 500000 --seed 42`; the training stage replaces this file with validation-only scores for the median baseline, Random Forest, HistGradientBoosting, and the validation tuning grid for the better model family. These are development results. Sealed-test metrics are reported separately in `sealed_test_evaluation.json`.
