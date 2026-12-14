import requests


class TrafficClient:
    def __init__(self, api_key: str = '', timeout: int = 10):
        self.api_key = api_key
        self.timeout = timeout

    def current_traffic(self, latitude: float, longitude: float) -> dict:
        if not self.api_key:
            return {'traffic_level': 'Unknown', 'source': 'unconfigured', 'timestamp': None}
        try:
            response = requests.get(
                'https://api.tomtom.com/traffic/services/4/flowSegmentData/relative0/10/json',
                params={'point': f'{latitude},{longitude}', 'key': self.api_key}, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()['flowSegmentData']
            ratio = data.get('currentSpeed', 0) / max(data.get('freeFlowSpeed', 1), 1)
            level = 'Low' if ratio > 0.75 else 'Medium' if ratio > 0.45 else 'High' if ratio > 0.2 else 'Jam'
            return {'traffic_level': level, 'source': 'tomtom-current', 'timestamp': 'current-request'}
        except (requests.RequestException, KeyError, TypeError, ValueError):
            return {'traffic_level': 'Unknown', 'source': 'tomtom-unavailable', 'timestamp': None}
