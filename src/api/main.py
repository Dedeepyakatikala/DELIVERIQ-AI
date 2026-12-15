from __future__ import annotations

import json
import logging
import math
import os
import subprocess
from functools import lru_cache
from pathlib import Path
from datetime import datetime, timezone
from typing import Literal

import pandas as pd
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from src.agents.supervisor import Supervisor
from src.config.settings import settings
from src.database.repository import OrderRepository
from src.integrations.place_client import PlaceClient
from src.models.predict import DeliveryPredictor

app = FastAPI(title='DeliverIQ AI', version=settings.app_version)
logger = logging.getLogger(__name__)
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])
place_client = PlaceClient(settings.photon_base_url, settings.overpass_api_url, settings.google_places_api_key)


@lru_cache(maxsize=1)
def _read_processed_orders(path: str, modified_ns: int, size: int) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=['order_timestamp'])


def processed_orders() -> pd.DataFrame:
    path = Path('data/processed/orders.csv')
    stat = path.stat()
    return _read_processed_orders(str(path.resolve()), stat.st_mtime_ns, stat.st_size)


class OrderRequest(BaseModel):
    order_id: str = Field('LIVE-001', min_length=1, max_length=100)
    city: str = Field('Bengaluru', min_length=2, max_length=100)
    state: str = Field('Karnataka', min_length=2, max_length=100)
    city_zone: str = Field('Central', min_length=1, max_length=100)
    distance_km: float = Field(5.0, ge=0.1, le=50)
    estimated_prep_time_min: float = Field(18.0, ge=1, le=120)
    order_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    weather_condition: Literal['Clear', 'Cloudy', 'Rain', 'Heavy Rain'] = 'Clear'
    temperature_c: float = Field(27.0, ge=-20, le=55)
    rainfall_mm: float = Field(0.0, ge=0, le=500)
    traffic_level: Literal['Low', 'Medium', 'High', 'Jam'] = 'Medium'
    rider_rating: float = Field(4.25, ge=1, le=5)
    active_rider_orders: int = Field(1, ge=0, le=20)
    vehicle_type: Literal['Motorcycle', 'Scooter', 'Bicycle', 'Other'] = 'Motorcycle'
    is_festival: int = Field(0, ge=0, le=1)
    route_duration_min: float | None = Field(None, ge=0, le=300)

    @field_validator('city', 'state', 'city_zone', mode='before')
    @classmethod
    def trim_location_fields(cls, value):
        if not isinstance(value, str):
            return value
        return value.strip()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class RouteRequest(BaseModel):
    start_latitude: float = Field(..., ge=-90, le=90)
    start_longitude: float = Field(..., ge=-180, le=180)
    end_latitude: float = Field(..., ge=-90, le=90)
    end_longitude: float = Field(..., ge=-180, le=180)


def git_commit() -> str:
    configured = os.getenv('GIT_COMMIT') or os.getenv('RENDER_GIT_COMMIT') or os.getenv('SOURCE_VERSION')
    if configured:
        return configured[:40]
    try:
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd='.', text=True).strip()
    except Exception:
        return 'unavailable'


def read_model_metadata() -> dict:
    try:
        value = json.loads(Path(settings.model_metadata_path).read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


@app.get('/health')
def health():
    database_status = 'unavailable'
    try:
        OrderRepository().health()
        database_status = 'connected'
    except Exception:
        database_status = 'unavailable'
    model_status = 'available' if Path(settings.model_path).exists() else 'missing'
    return {'status': 'ok', 'database': database_status, 'model': model_status, 'external_apis': 'optional'}


@app.get('/version')
def version():
    metadata = read_model_metadata()
    return {
        'application_version': settings.app_version,
        'git_commit': git_commit(),
        'model_version': metadata.get('model_version', 'not-trained'),
        'dataset_version': metadata.get('dataset_version', 'synthetic-v3-india-state-cities-festival-shift-seed42'),
        'api_version': 'v1',
    }


@app.post('/predict')
def predict(request: OrderRequest):
    order = request.model_dump()
    order['order_hour'] = pd.Timestamp(request.order_timestamp).hour
    order['is_peak_hour'] = int(order['order_hour'] in [12, 13, 18, 19, 20, 21])
    order['is_weekend'] = int(pd.Timestamp(request.order_timestamp).dayofweek >= 5)
    order['demand_level'] = 'Very High' if request.is_festival else ('High' if order['is_peak_hour'] else 'Normal')
    order['route_duration_min'] = request.route_duration_min
    if order['route_duration_min'] is None:
        order['route_duration_min'] = request.distance_km * ({'Low': 2.6, 'Medium': 3.0, 'High': 3.8, 'Jam': 4.2}[request.traffic_level])
    try:
        try:
            predictor = DeliveryPredictor(settings.model_path)
            prediction, details = predictor.predict(order)
            method = 'trained-model'
            available = details['feature_availability']
            model_version = read_model_metadata().get('model_version', 'unknown')
        except FileNotFoundError:
            raise
        except Exception:
            logger.exception('Trained model failed; using the documented ETA fallback')
            traffic_delay = {'Low': 0, 'Medium': 3, 'High': 9, 'Jam': 16}[request.traffic_level]
            vehicle_delay = {'Motorcycle': 0, 'Scooter': 1, 'Bicycle': 4, 'Other': 3}[request.vehicle_type]
            rainfall_delay = request.rainfall_mm * (0.7 if request.rainfall_mm > 8 else 0.2)
            prediction = max(10.0, min(180.0, 8 + order['route_duration_min'] + request.estimated_prep_time_min * 0.55
                + request.distance_km * 0.7 + traffic_delay + rainfall_delay + request.active_rider_orders * 2.2
                + 4 * order['is_peak_hour'] + 7 * request.is_festival + (5 - request.rider_rating) * 2.5 + vehicle_delay))
            method = 'transparent-heuristic-fallback'
            available = {}
            model_version = 'fallback'
        return {
            'predicted_delivery_time_min': round(prediction, 2),
            'model_version': model_version,
            'prediction_method': method,
            'prediction_stage': 'order-placement-estimate',
            'important_features': available,
            'unavailable_optional_fields': [],
        }
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        logger.exception('Delivery prediction failed')
        raise HTTPException(status_code=503, detail=f'Delivery model could not process this request: {exc}') from exc


@app.post('/explain')
def explain(request: OrderRequest):
    try:
        predictor = DeliveryPredictor(settings.model_path)
        order = request.model_dump()
        order['order_hour'] = pd.Timestamp(request.order_timestamp).hour
        order['is_peak_hour'] = int(order['order_hour'] in [12, 13, 18, 19, 20, 21])
        order['is_weekend'] = int(pd.Timestamp(request.order_timestamp).dayofweek >= 5)
        order['demand_level'] = 'Very High' if request.is_festival else ('High' if order['is_peak_hour'] else 'Normal')
        order['route_duration_min'] = getattr(request, 'route_duration_min', None)
        if order['route_duration_min'] is None:
            order['route_duration_min'] = request.distance_km * 3.0
        prediction, _ = predictor.predict(order)
        from src.features.feature_engineering import add_prediction_features
        frame = add_prediction_features(pd.DataFrame([order])).iloc[0].to_dict()
        from src.models.explain import explain_prediction
        factors = explain_prediction(predictor.model, frame)
        leading = '; '.join(item['reason'] for item in factors[:3])
        return {
            'predicted_delivery_time_min': round(prediction, 2),
            'main_contributors': factors[:5],
            'plain_english': leading,
            'caveats': [
                'These are model attributions, not proof that changing a factor will cause the delivery to be faster.',
                'A prediction is an estimate, not a guarantee that a delay has already occurred.',
                'Optional external weather, routing, and traffic values may be unavailable.',
            ],
        }
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        logger.exception('Model explanation unavailable; returning a transparent condition breakdown')
        order = request.model_dump()
        order['order_hour'] = pd.Timestamp(request.order_timestamp).hour
        order['is_peak_hour'] = int(order['order_hour'] in [12, 13, 18, 19, 20, 21])
        route_minutes = request.route_duration_min if request.route_duration_min is not None else request.distance_km * ({'Low': 2.6, 'Medium': 3.0, 'High': 3.8, 'Jam': 4.2}[request.traffic_level])
        values = [
            ('Road travel estimate', route_minutes, route_minutes, 'Estimated route time contributes to the duration.'),
            ('Preparation estimate', request.estimated_prep_time_min, request.estimated_prep_time_min * 0.55, 'Preparation time contributes to the duration.'),
            ('Traffic', request.traffic_level, {'Low': 0, 'Medium': 3, 'High': 9, 'Jam': 16}[request.traffic_level], 'Higher traffic adds time in this fallback estimate.'),
            ('Rainfall', request.rainfall_mm, request.rainfall_mm * (0.7 if request.rainfall_mm > 8 else 0.2), 'Rainfall adds time in this fallback estimate.'),
            ('Active rider orders', request.active_rider_orders, request.active_rider_orders * 2.2, 'Rider workload adds time in this fallback estimate.'),
            ('Peak hour', bool(order['is_peak_hour']), 4 * order['is_peak_hour'], 'Peak hours add time in this fallback estimate.'),
            ('Festival demand', bool(request.is_festival), 7 * request.is_festival, 'Festival demand adds time in this fallback estimate.'),
            ('Rider rating', request.rider_rating, max(0, (5 - request.rider_rating) * 2.5), 'A lower rider rating adds time in this fallback estimate.'),
        ]
        factors = [
            {'label': label, 'observed_value': observed, 'contribution': round(float(minutes), 2),
             'effect': 'longer', 'reason': reason}
            for label, observed, minutes, reason in values if float(minutes) > 0
        ]
        factors.sort(key=lambda item: item['contribution'], reverse=True)
        return {
            'predicted_delivery_time_min': None,
            'main_contributors': factors[:5],
            'plain_english': 'Rule-based condition breakdown: ' + '; '.join(item['reason'] for item in factors[:3]),
            'explanation_method': 'transparent-heuristic',
            'caveats': ['These are components of a fallback rule, not measured causes of the actual delay.'],
        }


@app.post('/agent/analyze')
def agent_analyze(request: OrderRequest):
    try:
        return Supervisor().analyze(request.model_dump())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get('/locations/cities')
def location_cities(state: str = Query(min_length=2, max_length=100)):
    try:
        places = place_client.search(f'{state}, India', limit=20)
        filtered = [place for place in places if place['country'].lower() in {'india', 'भारत'} and (not place['state'] or place['state'].casefold() == state.casefold())]
        unique = {place['name'].casefold(): place for place in filtered}
        return {'state': state, 'cities': list(unique.values()), 'source': places[0].get('source', 'OpenStreetMap') if places else 'OpenStreetMap'}
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(status_code=503, detail=f'City lookup is temporarily unavailable: {exc}')


@app.get('/locations/search')
def location_search(q: str = Query(min_length=3, max_length=200)):
    try:
        results = place_client.search(f'{q}, India', limit=8)
        filtered = [place for place in results if place['country'].lower() in {'india', 'भारत'}]
        return {'results': filtered, 'source': filtered[0].get('source', 'OpenStreetMap') if filtered else 'OpenStreetMap'}
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(status_code=503, detail=f'Address search is temporarily unavailable: {exc}')


@app.get('/locations/restaurants')
def location_restaurants(latitude: float = Query(ge=-90, le=90), longitude: float = Query(ge=-180, le=180)):
    try:
        places = place_client.places(latitude, longitude, category='restaurant', radius_m=8000)
        return {'restaurants': places, 'source': places[0]['source'] if places else 'OpenStreetMap search', 'attribution': '© OpenStreetMap contributors'}
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(status_code=503, detail=f'Restaurant search is temporarily unavailable: {exc}')


@app.get('/locations/places')
def location_places(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    category: str = Query(default='restaurant', pattern='^(restaurant|hotel|both)$'),
    radius_m: int = Query(default=8000, ge=500, le=8000),
    location: str = Query(default='', max_length=200),
    page_token: str | None = Query(default=None, max_length=2000),
):
    try:
        if settings.google_places_api_key and location:
            category_query = {'restaurant': 'restaurants', 'hotel': 'hotels', 'both': 'restaurants and hotels'}[category]
            try:
                result = place_client.google_places(f'{category_query} in {location}, India', page_token=page_token, category=category)
                places = result['places']
                next_page_token = result['next_page_token']
                source = result['source']
            except (requests.RequestException, ValueError):
                places = place_client.places(latitude, longitude, category=category, radius_m=radius_m)
                next_page_token = None
                source = places[0]['source'] if places else 'OpenStreetMap search'
        else:
            places = place_client.places(latitude, longitude, category=category, radius_m=radius_m)
            next_page_token = None
            source = places[0]['source'] if places else 'OpenStreetMap search'
        return {'places': places, 'next_page_token': next_page_token, 'category': category, 'source': source, 'attribution': '© OpenStreetMap contributors' if source.startswith('OpenStreetMap') else None}
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(status_code=503, detail=f'Place search is temporarily unavailable: {exc}')


@app.post('/routing/route')
def routing_route(request: RouteRequest):
    from src.integrations.routing_client import RoutingClient

    route = RoutingClient(
        ors_api_key=settings.openrouteservice_api_key,
        osrm_base_url=settings.osrm_base_url,
    ).route(
        (request.start_latitude, request.start_longitude),
        (request.end_latitude, request.end_longitude),
    )
    if route['road_distance_km'] is None:
        # Return an explicit straight-line fallback so the dashboard can still
        # show both stops and offer external driving directions.
        lat1, lon1 = math.radians(request.start_latitude), math.radians(request.start_longitude)
        lat2, lon2 = math.radians(request.end_latitude), math.radians(request.end_longitude)
        delta_lat, delta_lon = lat2 - lat1, lon2 - lon1
        haversine = 2 * 6371 * math.asin(math.sqrt(
            math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
        ))
        return {
            'road_distance_km': None, 'road_duration_min': None,
            'straight_line_distance_km': round(haversine, 2),
            'geometry': [[request.start_latitude, request.start_longitude], [request.end_latitude, request.end_longitude]],
            'source': 'straight-line-fallback',
        }
    return route


@app.post('/chat')
def chat(request: ChatRequest):
    processed = Path('data/processed/orders.csv')
    if not processed.exists():
        return {'answer': 'There is no delivery data available to answer that question yet.', 'sources': []}

    frame = processed_orders()
    question = request.message.lower().strip()
    zone_names = [str(zone) for zone in frame['city_zone'].dropna().unique()]
    requested_zone = next((zone for zone in zone_names if zone.lower() in question), None)

    if 'list' in question and 'delay' in question:
        zone = requested_zone or 'South'
        delayed = frame[(frame['city_zone'].astype(str).str.lower() == zone.lower()) & (frame['actual_delivery_time_min'] > 45)].sort_values('actual_delivery_time_min', ascending=False).head(10)
        if len(delayed):
            rows = ', '.join(f"{row.order_id} ({row.actual_delivery_time_min:.0f} min)" for row in delayed.itertuples())
            answer = f'The {zone} zone has delayed orders in the current dataset: {rows}. These are observed historical/synthetic records, not live customer orders.'
        else:
            answer = f'There are no records above 45 minutes in the {zone} zone in the available dataset.'
        sources = ['Current operational dataset']
    elif requested_zone:
        zone_frame = frame[frame['city_zone'].astype(str).str.lower() == requested_zone.lower()]
        avg = float(zone_frame['actual_delivery_time_min'].mean())
        delayed = int((zone_frame['actual_delivery_time_min'] > 45).sum())
        answer = f'The {requested_zone} zone averages {avg:.1f} minutes per delivery, with {delayed:,} of {len(zone_frame):,} records above 45 minutes. Common operational actions are to add rider capacity and review restaurants with slow preparation times during peak periods.'
        sources = ['Current operational dataset']
    elif any(word in question for word in ('rain', 'weather', 'wet')):
        weather = frame.groupby('weather_condition')['actual_delivery_time_min'].mean().sort_values(ascending=False)
        answer = f'{weather.index[0]} has the highest average delivery duration at {float(weather.iloc[0]):.1f} minutes. Prepare extra rider capacity and review route conditions when this weather category is forecast.'
        sources = ['Current operational dataset']
    elif any(word in question for word in ('zone', 'which zones')):
        zones = frame.groupby('city_zone')['actual_delivery_time_min'].agg(['mean', 'count']).sort_values('mean', ascending=False)
        rows = '; '.join(f'{zone}: {float(values["mean"]):.1f} min average' for zone, values in zones.head(3).iterrows())
        answer = f'The zones with the strongest delay risk are {rows}. Prioritize rider capacity and preparation monitoring in the highest-average zone.'
        sources = ['Current operational dataset']
    elif any(word in question for word in ('rider', 'workload', 'capacity', 'assignment')):
        riders = frame.groupby('rider_id').agg(order_count=('order_id', 'count'), avg_active=('active_rider_orders', 'mean'), avg_delivery=('actual_delivery_time_min', 'mean'))
        overloaded = riders.sort_values(['avg_active', 'avg_delivery'], ascending=False).head(5)
        answer = f'The busiest rider group averages {float(overloaded["avg_active"].mean()):.1f} active orders and {float(overloaded["avg_delivery"].mean()):.1f} minutes per delivery. Rebalance assignments when workload reaches this level.'
        sources = ['Current operational dataset']
    elif any(word in question for word in ('peak', 'hour', 'busy')):
        peak = frame.loc[frame['is_peak_hour'] == 1, 'actual_delivery_time_min']
        normal = frame.loc[frame['is_peak_hour'] == 0, 'actual_delivery_time_min']
        difference = float(peak.mean() - normal.mean())
        answer = f'Peak-hour deliveries average {float(peak.mean()):.1f} minutes versus {float(normal.mean()):.1f} outside peak periods, a {difference:.1f}-minute increase. Prepare riders and restaurant capacity before peak demand.'
        sources = ['Current operational dataset']
    elif any(word in question for word in ('festival', 'season', 'demand')):
        normal = frame.loc[frame['is_festival'] == 0, 'actual_delivery_time_min']
        festival = frame.loc[frame['is_festival'] == 1, 'actual_delivery_time_min']
        answer = f'Festival-period deliveries average {float(festival.mean()):.1f} minutes versus {float(normal.mean()):.1f} normally, a {float(festival.mean() - normal.mean()) :.1f}-minute shift. Increase rider and kitchen capacity before the festival period.'
        sources = ['Current operational dataset']
    else:
        average = float(frame['actual_delivery_time_min'].mean())
        delayed = int((frame['actual_delivery_time_min'] > 45).sum())
        answer = f'The available data contains {len(frame):,} records, averaging {average:.1f} minutes. {delayed:,} records exceeded 45 minutes. Ask specifically about a zone, peak hours, rain, rider workload, or festivals.'
        sources = ['Current operational dataset']

    if settings.groq_api_key:
        try:
            response = requests.post(
                'https://api.groq.com/openai/v1/chat/completions',
                headers={'Authorization': f'Bearer {settings.groq_api_key}', 'Content-Type': 'application/json'},
                json={
                    'model': settings.groq_model,
                    'messages': [
                        {'role': 'system', 'content': 'Rewrite the supplied operational answer naturally. Use only the supplied numbers and facts. Do not invent orders, causes, locations, or predictions.'},
                        {'role': 'user', 'content': f'Question: {request.message}\nVerified answer: {answer}'},
                    ],
                    'temperature': 0.2,
                    'max_tokens': 300,
                },
                timeout=12,
            )
            response.raise_for_status()
            answer = response.json()['choices'][0]['message']['content'].strip()
            sources.append('Groq language formatting')
        except requests.RequestException:
            pass

    return {'answer': answer, 'sources': [{'source': source, 'score': 1.0} for source in sources]}


@app.get('/analytics/overview')
def analytics_overview():
    try:
        overview = OrderRepository().overview()
        overview['data_source'] = 'postgresql'
        return overview
    except Exception:
        # Keep the dashboard useful without a configured database.
        pass
    processed = Path('data/processed/orders.csv')
    if processed.exists():
        frame = processed_orders()
        if frame.empty:
            raise HTTPException(status_code=503, detail='Processed analytics dataset is empty')
        average = float(frame['actual_delivery_time_min'].mean())
        delay_count = int((frame['actual_delivery_time_min'] > 45).sum())
        trend_frame = frame.copy()
        latest_date = trend_frame['order_timestamp'].max()
        trend_frame = trend_frame.loc[
            trend_frame['order_timestamp'] >= latest_date - pd.Timedelta(days=29)
        ]
        trend = trend_frame.assign(date=trend_frame['order_timestamp'].dt.floor('D')).groupby('date').agg(
            orders=('order_id', 'count'),
            delivered=('actual_delivery_time_min', lambda values: int((values <= 45).sum())),
        ).reset_index()
        delays = {}
        for column, key in (
            ('city_zone', 'zone'),
            ('traffic_level', 'traffic'),
            ('weather_condition', 'weather'),
        ):
            grouped = frame.groupby(column)['actual_delivery_time_min'].mean().sort_values(ascending=False)
            delays[key] = grouped.reset_index().rename(
                columns={column: 'city_zone' if key == 'zone' else column,
                         'actual_delivery_time_min': 'average_delivery_time'}
            ).to_dict(orient='records')
        source_flags = pd.to_numeric(
            frame.get('is_synthetic', pd.Series(index=frame.index, dtype='float64')),
            errors='coerce',
        )
        return {
            'total_orders': int(len(frame)),
            'average_delivery_time': round(average, 2),
            'average_predicted_time': None,
            'average_absolute_error': None,
            'delayed_order_count': delay_count,
            'on_time_delivery_percentage': round((1 - delay_count / len(frame)) * 100, 2),
            'synthetic_orders': int(source_flags.eq(1).sum()),
            'public_orders': int(source_flags.eq(0).sum()),
            'unknown_source_orders': int(source_flags.isna().sum()),
            'data_source': 'processed-csv',
            'trend': trend.assign(date=trend['date'].astype(str)).to_dict(orient='records'),
            'delays': delays,
        }
    try:
        return OrderRepository().overview()
    except Exception:
        raise HTTPException(status_code=503, detail='Analytics data and database are unavailable')


@app.get('/analytics/provenance')
def analytics_provenance():
    try:
        return {**OrderRepository().provenance(), 'data_source': 'postgresql'}
    except Exception:
        processed = Path('data/processed/orders.csv')
        if not processed.exists():
            raise HTTPException(status_code=503, detail='Dataset provenance is unavailable')
        frame = processed_orders()
        if 'is_synthetic' in frame:
            source_flags = pd.to_numeric(frame['is_synthetic'], errors='coerce')
            synthetic = int(source_flags.eq(1).sum())
            public = int(source_flags.eq(0).sum())
            unknown = int(source_flags.isna().sum())
        else:
            synthetic, public, unknown = 0, 0, int(len(frame))
        return {
            'total_orders': int(len(frame)), 'synthetic_orders': synthetic,
            'public_orders': public, 'unknown_source_orders': unknown,
            'data_source': 'processed-csv',
        }


@app.get('/analytics/orders')
def analytics_orders(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    search: str = Query(default='', max_length=100),
):
    """Return a paginated historical-order slice; it never treats it as live orders."""
    try:
        return OrderRepository().historical_orders(limit=limit, offset=offset, search=search.strip())
    except Exception:
        processed = Path('data/processed/orders.csv')
        if not processed.exists():
            raise HTTPException(status_code=503, detail='Historical orders are unavailable')
        frame = processed_orders()
        if search.strip():
            needle = search.strip()
            mask = frame['order_id'].astype(str).str.contains(needle, case=False, na=False, regex=False)
            for column in ('city', 'city_zone'):
                if column in frame:
                    mask |= frame[column].astype(str).str.contains(needle, case=False, na=False, regex=False)
            frame = frame.loc[mask]
        frame = frame.sort_values('order_timestamp', ascending=False)
        total = len(frame)
        columns = [column for column in (
            'order_id', 'order_timestamp', 'city', 'city_zone', 'traffic_level',
            'weather_condition', 'rider_id', 'actual_delivery_time_min',
            'data_source', 'is_synthetic',
        ) if column in frame]
        orders = frame.iloc[offset:offset + limit][columns].copy()
        orders['order_timestamp'] = orders['order_timestamp'].astype(str)
        return {'total_orders': int(total), 'orders': orders.where(pd.notna(orders), None).to_dict(orient='records')}


@app.get('/analytics/live')
def analytics_live():
    try:
        return OrderRepository().analytics_live()
    except Exception:
        logger.info('PostgreSQL unavailable for live analytics; checking the bundled historical dataset')
    processed = Path('data/processed/orders.csv')
    if not processed.exists():
        return {
            'status': 'no-data',
            'source': 'unavailable',
            'captured_at': datetime.now(timezone.utc).isoformat(),
            'data_is_synthetic': None,
            'last_order_timestamp': None,
            'database': 'unavailable',
        }
    frame = processed_orders()
    synthetic = bool(frame['is_synthetic'].fillna(0).astype(int).eq(1).all()) if 'is_synthetic' in frame else None
    return {
        'status': 'available',
        'source': 'processed-csv',
        'captured_at': datetime.now(timezone.utc).isoformat(),
        'data_is_synthetic': synthetic,
        'last_order_timestamp': frame['order_timestamp'].max().isoformat() if len(frame) else None,
        'database': 'not-connected',
        'row_count': int(len(frame)),
        'public_order_count': int(pd.to_numeric(frame['is_synthetic'], errors='coerce').eq(0).sum()) if 'is_synthetic' in frame else 0,
        'synthetic_order_count': int(pd.to_numeric(frame['is_synthetic'], errors='coerce').eq(1).sum()) if 'is_synthetic' in frame else 0,
        'unknown_source_order_count': int(pd.to_numeric(frame['is_synthetic'], errors='coerce').isna().sum()) if 'is_synthetic' in frame else int(len(frame)),
    }


@app.get('/analytics/delays')
def analytics_delays():
    try:
        return OrderRepository().analytics_delays()
    except Exception:
        logger.info('PostgreSQL unavailable for delay analytics; using the bundled historical dataset')
    processed = Path('data/processed/orders.csv')
    if not processed.exists():
        raise HTTPException(status_code=503, detail='Processed analytics data unavailable')
    frame = processed_orders()
    zone = frame.groupby('city_zone')['actual_delivery_time_min'].mean().sort_values(ascending=False)
    traffic = frame.groupby('traffic_level')['actual_delivery_time_min'].mean().sort_values(ascending=False)
    weather = frame.groupby('weather_condition')['actual_delivery_time_min'].mean().sort_values(ascending=False)
    return {
        'zone': zone.reset_index().rename(columns={'actual_delivery_time_min': 'average_delivery_time'}).to_dict(orient='records'),
        'traffic': traffic.reset_index().rename(columns={'actual_delivery_time_min': 'average_delivery_time'}).to_dict(orient='records'),
        'weather': weather.reset_index().rename(columns={'actual_delivery_time_min': 'average_delivery_time'}).to_dict(orient='records'),
    }


@app.get('/analytics/festival')
def analytics_festival():
    try:
        return OrderRepository().analytics_festival()
    except Exception:
        logger.info('PostgreSQL unavailable for festival analytics; using the bundled historical dataset')
    processed = Path('data/processed/orders.csv')
    if not processed.exists():
        raise HTTPException(status_code=503, detail='Processed analytics data unavailable')
    frame = processed_orders()
    normal = frame.loc[frame['is_festival'] == 0, 'actual_delivery_time_min']
    festival = frame.loc[frame['is_festival'] == 1, 'actual_delivery_time_min']
    if normal.empty or festival.empty:
        raise HTTPException(status_code=503, detail='Festival comparison requires both normal and festival orders')
    return {
        'normal_average_delivery_min': round(float(normal.mean()), 2),
        'festival_average_delivery_min': round(float(festival.mean()), 2),
        'normal_order_count': int(len(normal)),
        'festival_order_count': int(len(festival)),
        'difference_min': round(float(festival.mean() - normal.mean()), 2),
    }


@app.get('/analytics/model')
def analytics_model():
    metadata = read_model_metadata()
    comparison = metadata.get('validation_metrics', {})
    sealed_test = None
    sealed_path = Path('docs/sealed_test_evaluation.json')
    if sealed_path.exists():
        try:
            sealed_test = json.loads(sealed_path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            sealed_test = {'status': 'unavailable', 'reason': 'Evaluation metadata is unreadable'}
    return {'model_metadata': comparison, 'sealed_test': sealed_test}


@app.get('/analytics/riders')
def analytics_riders():
    processed = Path('data/processed/orders.csv')
    if not processed.exists():
        raise HTTPException(status_code=503, detail='Processed analytics data unavailable')
    frame = processed_orders()
    workload = frame.groupby('rider_id').agg(order_count=('order_id', 'count'), avg_delivery_min=('actual_delivery_time_min', 'mean'), avg_active_orders=('active_rider_orders', 'mean')).sort_values('avg_delivery_min', ascending=False)
    return {'riders': workload.head(100).reset_index().to_dict(orient='records')}
