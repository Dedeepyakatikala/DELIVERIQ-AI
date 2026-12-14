from src.features.feature_engineering import add_prediction_features


def validate_order(order: dict) -> tuple[dict, list[str]]:
    errors = []
    distance = order.get('distance_km')
    prep = order.get('estimated_prep_time_min')
    rating = order.get('rider_rating')
    if distance is None or not 0.1 <= float(distance) <= 50:
        errors.append('distance_km must be between 0.1 and 50')
    if prep is None or not 1 <= float(prep) <= 120:
        errors.append('estimated_prep_time_min must be between 1 and 120')
    if rating is None or not 1 <= float(rating) <= 5:
        errors.append('rider_rating must be between 1 and 5')
    return order, errors


def calculate_order_features(order: dict) -> dict:
    import pandas as pd

    frame = pd.DataFrame([order])
    return add_prediction_features(frame).iloc[0].to_dict()
