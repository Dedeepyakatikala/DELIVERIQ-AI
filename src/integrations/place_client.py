from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import lru_cache
import threading
import time

import requests

_NOMINATIM_LOCK = threading.Lock()
_NOMINATIM_LAST_REQUEST = 0.0


class PlaceClient:
    """Small, cached place lookup client backed by Photon and OpenStreetMap."""

    def __init__(self, photon_base_url: str = 'https://photon.komoot.io', overpass_url: str = 'https://overpass-api.de/api/interpreter', google_places_api_key: str = ''):
        self.photon_base_url = photon_base_url.rstrip('/')
        self.overpass_url = overpass_url
        self.google_places_api_key = google_places_api_key
        self.headers = {'User-Agent': 'DeliverIQ-AI/1.0 (OpenStreetMap place search)'}

    def google_places(self, query: str, page_token: str | None = None, category: str = 'restaurant') -> dict:
        if not self.google_places_api_key:
            raise ValueError('Google Places API key is not configured')
        headers = {
            'X-Goog-Api-Key': self.google_places_api_key,
            'X-Goog-FieldMask': 'places.id,places.displayName,places.formattedAddress,places.location,nextPageToken',
            'Content-Type': 'application/json',
        }
        body = {'textQuery': query, 'pageSize': 20, 'regionCode': 'IN'}
        if page_token:
            body['pageToken'] = page_token
        response = requests.post('https://places.googleapis.com/v1/places:searchText', headers=headers, json=body, timeout=12)
        response.raise_for_status()
        payload = response.json()
        places = []
        for item in payload.get('places', []):
            location = item.get('location') or {}
            display = item.get('displayName') or {}
            if 'latitude' not in location or 'longitude' not in location:
                continue
            places.append({
                'name': display.get('text') or item.get('formattedAddress') or 'Unnamed place',
                'address': item.get('formattedAddress', ''),
                'latitude': float(location['latitude']),
                'longitude': float(location['longitude']),
                'osm_type': 'Google Places',
                'osm_id': item.get('id'),
                'category': category,
                'source': 'Google Places',
            })
        return {'places': places, 'next_page_token': payload.get('nextPageToken'), 'source': 'Google Places'}

    @lru_cache(maxsize=256)
    def search(self, query: str, limit: int = 10) -> list[dict]:
        try:
            response = requests.get(
                f'{self.photon_base_url}/api',
                params={'q': query, 'limit': min(max(limit, 1), 20), 'lang': 'en'},
                headers=self.headers,
                timeout=8,
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError('Photon returned an invalid geocoding response')
            features = payload.get('features', [])
            if not features:
                raise ValueError('Photon returned no matching places')
        except (requests.RequestException, ValueError):
            # Photon is not always reachable from hosted app networks. Nominatim
            # provides a second geocoder; keep the same normalized response shape.
            global _NOMINATIM_LAST_REQUEST
            with _NOMINATIM_LOCK:
                wait = 1.0 - (time.monotonic() - _NOMINATIM_LAST_REQUEST)
                if wait > 0:
                    time.sleep(wait)
                _NOMINATIM_LAST_REQUEST = time.monotonic()
                response = requests.get(
                    'https://nominatim.openstreetmap.org/search',
                    params={'q': query, 'format': 'jsonv2', 'addressdetails': 1, 'limit': min(max(limit, 1), 20), 'countrycodes': 'in'},
                    headers={**self.headers, 'User-Agent': 'DeliverIQ-AI/0.1'},
                    timeout=10,
                )
            response.raise_for_status()
            features = response.json()
        results = []
        if features and isinstance(features[0], dict) and 'geometry' in features[0]:
            for feature in features:
                properties = feature.get('properties') or {}
                coordinates = (feature.get('geometry') or {}).get('coordinates') or []
                if len(coordinates) < 2:
                    continue
                results.append({
                    'label': ', '.join(str(value) for value in [properties.get('name'), properties.get('city'), properties.get('state'), properties.get('country')] if value),
                    'name': properties.get('name') or properties.get('city') or 'Unnamed place',
                    'city': properties.get('city') or properties.get('name') or '',
                    'state': properties.get('state') or '', 'country': properties.get('country') or '',
                    'longitude': float(coordinates[0]), 'latitude': float(coordinates[1]),
                    'osm_id': properties.get('osm_id'), 'source': 'OpenStreetMap / Photon',
                })
        else:
            for feature in features:
                address = feature.get('address') or {}
                name = feature.get('name') or feature.get('display_name', '').split(',')[0]
                try:
                    latitude, longitude = float(feature['lat']), float(feature['lon'])
                except (KeyError, TypeError, ValueError):
                    continue
                city = address.get('city') or address.get('town') or address.get('village') or address.get('municipality') or name
                state = address.get('state', '')
                country = address.get('country', '')
                results.append({
                    'label': ', '.join(value for value in [name, city, state, country] if value),
                    'name': name or city, 'city': city, 'state': state, 'country': country,
                    'longitude': longitude, 'latitude': latitude,
                    'osm_id': feature.get('osm_id'), 'source': 'OpenStreetMap / Nominatim',
                })
        return results

    @lru_cache(maxsize=256)
    def places(self, latitude: float, longitude: float, category: str = 'restaurant', radius_m: int = 8000) -> list[dict]:
        radius = min(max(int(radius_m), 500), 8000)
        tag_groups = {
            'restaurant': [('amenity', 'restaurant')],
            'hotel': [('tourism', 'hotel'), ('tourism', 'guest_house')],
            'both': [('amenity', 'restaurant'), ('tourism', 'hotel'), ('tourism', 'guest_house')],
        }
        if category not in tag_groups:
            raise ValueError('category must be restaurant, hotel, or both')

        def photon_lookup(key: str, value: str) -> list[dict]:
            response = requests.get(
                f'{self.photon_base_url}/reverse',
                params={'lat': latitude, 'lon': longitude, 'radius': radius / 1000, 'osm_tag': f'{key}:{value}', 'limit': 60, 'lang': 'en'},
                headers=self.headers,
                timeout=8,
            )
            response.raise_for_status()
            features = response.json().get('features', [])
            if not features:
                search_term = 'restaurant' if value == 'restaurant' else ('hotel' if value == 'hotel' else 'guest house')
                response = requests.get(
                    f'{self.photon_base_url}/api',
                    params={'q': search_term, 'lat': latitude, 'lon': longitude, 'zoom': 13, 'osm_tag': f'{key}:{value}', 'limit': 60, 'lang': 'en'},
                    headers=self.headers,
                    timeout=8,
                )
                response.raise_for_status()
                features = response.json().get('features', [])
            places = []
            for feature in features:
                properties = feature.get('properties') or {}
                coordinates = feature.get('geometry', {}).get('coordinates') or []
                name = properties.get('name')
                if not name or len(coordinates) < 2:
                    continue
                places.append({
                    'name': name,
                    'address': ', '.join(str(properties[key]) for key in ('street', 'district', 'city') if properties.get(key)),
                    'latitude': float(coordinates[1]),
                    'longitude': float(coordinates[0]),
                    'osm_type': properties.get('osm_type'),
                    'osm_id': properties.get('osm_id'),
                    'category': value,
                    'source': 'OpenStreetMap / Photon',
                })
            return places

        places = []
        errors = []
        with ThreadPoolExecutor(max_workers=min(3, len(tag_groups[category]))) as pool:
            futures = [pool.submit(photon_lookup, key, value) for key, value in tag_groups[category]]
            # Each provider request already has a bounded HTTP timeout. Avoid a
            # shorter executor timeout here: as_completed would raise
            # concurrent.futures.TimeoutError and skip the Overpass fallback.
            for future in as_completed(futures):
                try:
                    places.extend(future.result())
                except Exception as exc:
                    errors.append(str(exc))

        unique = {(place.get('osm_type'), place.get('osm_id')): place for place in places}
        places = list(unique.values())
        if places:
            return places[:60]

        # Photon is the quick primary path; use Overpass as a short-timeout fallback.
        union = ''.join(f'nwr(around:{radius},{latitude},{longitude})[{key}="{value}"];' for key, value in tag_groups[category])
        query = f'[out:json][timeout:7];({union});out center tags 60;'
        try:
            response = requests.post(self.overpass_url, data={'data': query}, headers=self.headers, timeout=8)
            response.raise_for_status()
            for item in response.json().get('elements', []):
                tags = item.get('tags') or {}
                center = item.get('center') or item
                name = tags.get('name') or tags.get('brand')
                if name and center.get('lat') is not None and center.get('lon') is not None:
                    places.append({
                        'name': name,
                        'address': ', '.join(str(tags[key]) for key in ('addr:street', 'addr:suburb', 'addr:city') if tags.get(key)),
                        'latitude': float(center['lat']), 'longitude': float(center['lon']),
                        'osm_type': item.get('type'), 'osm_id': item.get('id'),
                        'category': category, 'source': 'OpenStreetMap / Overpass',
                    })
        except requests.RequestException as exc:
            errors.append(str(exc))
        if not places and errors:
            raise requests.RequestException(f'Place providers are unavailable: {errors[-1]}')
        return places[:60]
