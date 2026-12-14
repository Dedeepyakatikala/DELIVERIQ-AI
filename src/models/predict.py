from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from src.features.feature_engineering import FEATURE_COLUMNS, add_prediction_features


@lru_cache(maxsize=4)
def _load_model(path_string: str):
    return joblib.load(path_string)


class DeliveryPredictor:
    def __init__(self, model_path: str = 'artifacts/models/delivery_time_model.joblib'):
        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(f'Model artifact missing: {path}')
        self.model = _load_model(str(path.resolve()))

    def predict(self, order: dict) -> tuple[float, dict]:
        frame = pd.DataFrame([order])
        frame = add_prediction_features(frame)
        prediction = float(self.model.predict(frame[FEATURE_COLUMNS])[0])
        availability = {column: bool(column in frame and frame[column].notna().iloc[0]) for column in FEATURE_COLUMNS}
        return max(0.0, prediction), {'feature_availability': availability}
