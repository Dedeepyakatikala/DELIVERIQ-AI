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
