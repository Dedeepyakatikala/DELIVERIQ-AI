import requests

from src.integrations.api_cache import JsonCache


class WeatherClient:
    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.cache = JsonCache()

    def forecast(self, latitude: float, longitude: float) -> dict | None:
        key = f'weather:{latitude}:{longitude}'
        cached = self.cache.get(key)
        if cached:
            return cached
        try:
            response = requests.get(f'{self.base_url}/forecast', params={
                'latitude': latitude, 'longitude': longitude,
                'current': 'temperature_2m,rain,weather_code,wind_speed_10m',
            }, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            if 'current' not in data:
                return None
            self.cache.set(key, data)
            return data
        except (requests.RequestException, ValueError, TypeError):
            return None
