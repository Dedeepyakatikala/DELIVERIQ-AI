import requests


class RoutingClient:
    def __init__(self, ors_api_key: str = '', osrm_base_url: str = 'https://router.project-osrm.org', timeout: int = 10):
        self.ors_api_key = ors_api_key
        self.osrm_base_url = osrm_base_url.rstrip('/')
        self.timeout = timeout

    def route(self, start: tuple[float, float], end: tuple[float, float]) -> dict:
        if self.ors_api_key:
            try:
                response = requests.post(
                    'https://api.openrouteservice.org/v2/directions/driving-car/geojson',
                    json={'coordinates': [[start[1], start[0]], [end[1], end[0]]]},
                    headers={'Authorization': self.ors_api_key}, timeout=self.timeout)
                response.raise_for_status()
                payload = response.json()
                route = payload['features'][0]
                summary = route['properties']['summary']
                geometry = [[point[1], point[0]] for point in route['geometry']['coordinates']]
                return {'road_distance_km': summary['distance'] / 1000, 'road_duration_min': summary['duration'] / 60, 'geometry': geometry, 'source': 'openrouteservice-driving'}
            except (requests.RequestException, KeyError, IndexError, TypeError, ValueError):
                pass
        try:
            response = requests.get(f'{self.osrm_base_url}/route/v1/driving/{start[1]},{start[0]};{end[1]},{end[0]}', params={'overview': 'full', 'geometries': 'geojson'}, timeout=self.timeout)
            response.raise_for_status()
            route = response.json()['routes'][0]
            geometry = [[point[1], point[0]] for point in route.get('geometry', {}).get('coordinates', [])]
            return {'road_distance_km': route['distance'] / 1000, 'road_duration_min': route['duration'] / 60, 'geometry': geometry, 'source': 'osrm-driving'}
        except (requests.RequestException, KeyError, IndexError, TypeError, ValueError):
            return {'road_distance_km': None, 'road_duration_min': None, 'source': 'unavailable'}
