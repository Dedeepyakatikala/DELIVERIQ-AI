from src.integrations.routing_client import RoutingClient
from src.integrations.traffic_client import TrafficClient
from src.integrations.weather_client import WeatherClient


def enrich_order(order: dict, weather_url: str, ors_key: str = '', tomtom_key: str = '') -> dict:
    enriched = dict(order)
    latitude = order.get('latitude')
    longitude = order.get('longitude')
    if latitude is not None and longitude is not None:
        weather = WeatherClient(weather_url).forecast(float(latitude), float(longitude))
        if weather:
            current = weather.get('current', {})
            enriched['weather_available'] = True
            enriched['temperature_c'] = current.get('temperature_2m', enriched.get('temperature_c'))
            enriched['rainfall_mm'] = current.get('rain', enriched.get('rainfall_mm'))
            code = current.get('weather_code')
            if code is not None:
                code = int(code)
                enriched['weather_condition'] = (
                    'Clear' if code == 0 else
                    'Cloudy' if code in {1, 2, 3, 45, 48} else
                    'Heavy Rain' if code in {95, 96, 99} else
                    'Rain'
                )
        traffic = TrafficClient(tomtom_key).current_traffic(float(latitude), float(longitude))
        enriched['traffic_source'] = traffic['source']
        if traffic['traffic_level'] != 'Unknown':
            enriched['traffic_level'] = traffic['traffic_level']
    return enriched
