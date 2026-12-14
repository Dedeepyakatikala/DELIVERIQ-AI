import pandas as pd
import pytest

from scripts.create_temporal_split import create_split
from scripts.verify_split_integrity import verify


def test_split_integrity(tmp_path):
    from src.data.generate_synthetic_data import generate_orders

    data = generate_orders(200, seed=42)
    source = tmp_path / 'orders.csv'
    data.to_csv(source, index=False)
    split = tmp_path / 'splits'
    create_split(str(source), str(split), test_fraction=0.15)
    result = verify(str(split))
    assert result['status'] == 'valid'
    features = pd.read_csv(split / 'sealed_test_features.csv')
    labels = pd.read_csv(split / 'sealed_test_labels_protected.csv')
    assert 'actual_delivery_time_min' not in features
    assert len(features) == len(labels)
    assert len(features) / len(data) >= 0.15


def test_split_rejects_a_test_fraction_below_problem_requirement(tmp_path):
    from src.data.generate_synthetic_data import generate_orders

    source = tmp_path / 'orders.csv'
    generate_orders(200, seed=42).to_csv(source, index=False)
    with pytest.raises(ValueError, match='at least 0.15'):
        create_split(str(source), str(tmp_path / 'splits'), test_fraction=0.1)
