import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def regression_metrics(actual, predicted) -> dict:
    actual = np.asarray(actual)
    predicted = np.asarray(predicted)
    absolute_errors = np.abs(actual - predicted)
    return {
        'mae': float(mean_absolute_error(actual, predicted)),
        'rmse': float(np.sqrt(mean_squared_error(actual, predicted))),
        'r2': float(r2_score(actual, predicted)),
        'median_absolute_error': float(np.median(absolute_errors)),
        'within_5_min_pct': float(np.mean(absolute_errors <= 5) * 100),
        'within_10_min_pct': float(np.mean(absolute_errors <= 10) * 100),
    }
