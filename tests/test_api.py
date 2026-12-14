from fastapi.testclient import TestClient

from src.api.main import app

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
