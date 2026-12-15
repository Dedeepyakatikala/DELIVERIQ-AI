# Validation Model Comparison

Development validation results only; do not use these values as sealed-test scores.

| Candidate | MAE (min) | RMSE (min) | R² | Within 5 min | Within 10 min |
|---|---:|---:|---:|---:|---:|
| hist_gradient_boosting_tuned_160 **(selected)** | 4.4053 | 5.5270 | 0.8508 | 63.5% | 93.0% |
| hist_gradient_boosting_tuned_120 | 4.4099 | 5.5334 | 0.8504 | 63.5% | 93.0% |
| hist_gradient_boosting | 4.4212 | 5.5489 | 0.8496 | 63.3% | 92.9% |
| random_forest | 4.5673 | 5.7220 | 0.8401 | 61.5% | 92.1% |
| median_baseline | 11.1303 | 14.3491 | -0.0057 | 28.4% | 53.8% |
