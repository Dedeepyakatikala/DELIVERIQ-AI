from fastapi.testclient import TestClient

from src.api.main import app
from src.api import main as api_main

client = TestClient(app)


def test_health():
    response = client.get('/health')
    assert response.status_code == 200
    assert 'database' in response.json()


def test_version():
    response = client.get('/version')
    assert response.status_code == 200
    assert response.json()['git_commit']
    assert 'model_version' in response.json()


def test_predict_validation():
    response = client.post('/predict', json={'distance_km': 0, 'estimated_prep_time_min': 18, 'rider_rating': 4})
    assert response.status_code == 422


def test_chat_uses_operations_context():
    response = client.post('/chat', json={'message': 'Which zones need more riders?'})
    assert response.status_code == 200
    answer = response.json()['answer'].lower()
    assert 'zone' in answer or 'central' in answer or 'south' in answer or 'north' in answer


def test_chat_lists_delayed_south_orders():
    response = client.post('/chat', json={'message': 'list the delayed orders in the south'})
    assert response.status_code == 200
    assert 'south' in response.json()['answer'].lower()


def test_processed_csv_cache_reads_same_file_version_once(monkeypatch, tmp_path):
    source = tmp_path / 'orders.csv'
    source.write_text('fixture', encoding='utf-8')
    calls = []

    def fake_read_csv(path, parse_dates):
        calls.append((path, parse_dates))
        return object()

    api_main._read_processed_orders.cache_clear()
    monkeypatch.setattr(api_main.pd, 'read_csv', fake_read_csv)
    try:
        first = api_main._read_processed_orders(str(source), 1, 7)
        second = api_main._read_processed_orders(str(source), 1, 7)
    finally:
        api_main._read_processed_orders.cache_clear()

    assert first is second
    assert len(calls) == 1


def test_public_place_search_passes_bounded_radius(monkeypatch):
    requested = {}

    def fake_places(latitude, longitude, category, radius_m):
        requested.update(latitude=latitude, longitude=longitude, category=category, radius_m=radius_m)
        return []

    monkeypatch.setattr(api_main.place_client, 'places', fake_places)
    response = client.get('/locations/places?latitude=12.9&longitude=77.6&radius_m=2500')

    assert response.status_code == 200
    assert requested['radius_m'] == 2500
    assert requested['category'] == 'restaurant'


def test_csv_dashboard_analytics_includes_trends_and_delay_groups(monkeypatch):
    frame = api_main.pd.DataFrame({
        'order_id': ['a', 'b'],
        'order_timestamp': api_main.pd.to_datetime(['2026-01-01', '2026-01-02']),
        'actual_delivery_time_min': [30.0, 60.0],
        'city_zone': ['North', 'South'],
        'traffic_level': ['Low', 'High'],
        'weather_condition': ['Clear', 'Rain'],
        'is_synthetic': [1, 0],
    })

    def unavailable(self):
        raise RuntimeError('database unavailable')

    monkeypatch.setattr(api_main.OrderRepository, 'overview', unavailable)
    monkeypatch.setattr(api_main, 'processed_orders', lambda: frame)
    result = api_main.analytics_overview()

    assert result['data_source'] == 'processed-csv'
    assert result['synthetic_orders'] == 1
    assert result['public_orders'] == 1
    assert len(result['trend']) == 2
    assert result['trend'][0]['orders'] == 1
    assert result['delays']['zone'][0]['city_zone'] == 'South'
    assert result['delays']['traffic'][0]['traffic_level'] == 'High'
