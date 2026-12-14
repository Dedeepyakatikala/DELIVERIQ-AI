from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

from frontend.api_client import ApiClient

INDIAN_STATES_AND_UTS = [
    'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Goa',
    'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka', 'Kerala',
    'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland',
    'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura',
    'Uttar Pradesh', 'Uttarakhand', 'West Bengal', 'Andaman and Nicobar Islands',
    'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu', 'Delhi', 'Jammu and Kashmir',
    'Ladakh', 'Lakshadweep', 'Puducherry',
]
INDIA_TZ = ZoneInfo('Asia/Kolkata')


def visual_card(label: str, value: str, icon: str, accent: str, foot: str) -> str:
    return f'''
    <div class="visual-card">
      <div>
        <div class="visual-card-label">{label}</div>
        <div class="visual-card-value">{value}</div>
        <div class="visual-card-foot">{foot}</div>
      </div>
      <div class="visual-card-icon" style="background:{accent}">{icon}</div>
    </div>
    '''


def run():
    st.set_page_config(page_title='DeliverIQ AI Operations', layout='wide', initial_sidebar_state='expanded')
    st.markdown('''
    <style>
        :root { --ink:#1d2939; --muted:#667085; --panel:#ffffff; --panel2:#f8fafc; --line:#e7ecf3; --cyan:#3185d9; --green:#2fa77b; --coral:#f56f67; }
        .stApp { background:#f4f7fb; color:var(--ink); }
        [data-testid="stSidebar"] { background:#eef4fb; border-right:1px solid #dde7f3; }
        [data-testid="stHeader"] { background:#f4f7fb; }
        .block-container { max-width: 1800px; padding: 1.2rem 1.5rem 2rem; }
        h1,h2,h3,p,label,span { color:var(--ink); }
        [data-testid="stMetric"] { background:linear-gradient(135deg,#ffffff,#f8fbff); border:1px solid var(--line); border-radius:12px; min-height:112px; padding:14px; box-shadow:0 6px 18px rgba(43,72,120,.07); }
        [data-testid="stMetricLabel"] { color:var(--muted); }
        [data-testid="stMetricValue"] { color:#1d2939; font-size:28px; }
        .deliveriq-panel { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px 14px; }
        [data-testid="stChatMessage"] { background:#ffffff; border:1px solid #e4e7ec; border-radius:8px; }
        [data-testid="stDataFrame"] { border:1px solid #e4e7ec; border-radius:8px; }
        .live-dot { width:8px;height:8px;border-radius:50%;background:#2fa77b;display:inline-block;margin-right:7px;box-shadow:0 0 8px rgba(47,167,123,.35); }
        .tiny-muted { color:var(--muted); font-size:12px; }
        .brand { font-size:21px;font-weight:800;letter-spacing:.2px; }
        .brand-mark { color:#5b8cff; }
        .visual-card { height:112px; display:flex; align-items:center; justify-content:space-between; overflow:hidden; background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:14px 16px; box-shadow:0 6px 18px rgba(43,72,120,.07); }
        .visual-card-label { color:var(--muted); font-size:12px; font-weight:700; margin-bottom:6px; }
        .visual-card-value { color:var(--ink); font-size:26px; font-weight:800; line-height:1; }
        .visual-card-foot { color:var(--muted); font-size:11px; margin-top:8px; }
        .visual-card-icon { width:72px; height:72px; border-radius:18px; display:flex; align-items:center; justify-content:center; font-size:38px; }
        .panel-title { font-size:15px; font-weight:800; color:var(--ink); margin:2px 0 10px; }
        .mini-list-row { display:grid; grid-template-columns:34px 1fr auto; align-items:center; gap:9px; border-bottom:1px solid #edf1f5; padding:8px 2px; }
        .mini-list-icon { width:34px;height:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:#f1f5fb;font-size:16px; }
        .mini-list-main { font-size:12px;font-weight:800;color:#344054; }
        .mini-list-sub { font-size:10px;color:#667085;margin-top:2px; }
        .mini-list-value { font-size:11px;font-weight:800;color:#344054; }
        [data-testid="stSidebar"] [role="radiogroup"] label { border-radius:8px; padding:5px 7px; margin:2px 0; }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#e4edfa; }
    </style>
    ''', unsafe_allow_html=True)

    st.sidebar.markdown('<div class="brand"><span class="brand-mark">◆</span> DeliverIQ</div>', unsafe_allow_html=True)
    st.sidebar.caption('Delivery intelligence · demo workspace')

    client = ApiClient()
    page = st.sidebar.radio('Workspace', [
        '⌂ Executive Overview', '⌁ Customer ETA', '≡ Historical Orders', '⌖ Predict Delivery Time',
        '◉ Delay Intelligence', '✦ Operations Assistant', '◆ Festival Analysis'
    ])
    page = page.split(' ', 1)[1]
    try:
        api_health = client.get('/health', timeout=5)
        st.sidebar.caption(f"API connected · model {api_health.get('model', 'unknown')}")
    except Exception as exc:
        st.sidebar.error(str(exc))

    if page == 'Customer ETA':
        st.markdown('# Your delivery estimate')
        st.caption('Get an estimated delivery time from current order conditions. This demo uses the trained model and the details you provide.')
        st.info('Demo mode: no restaurant, courier, or customer order is created. Connect live order and dispatch feeds before presenting this as a live customer ETA.')
        with st.form('customer_eta'):
            left, right = st.columns(2)
            with left:
                state = st.selectbox('State or union territory', INDIAN_STATES_AND_UTS, index=10)
                city = st.text_input('City or town', 'Bengaluru', help='Enter any city or town in India.')
                zone = st.selectbox('Delivery area', ['Central', 'North', 'South', 'East', 'West'])
                distance = st.number_input('Approximate route distance (km)', min_value=0.1, max_value=50.0, value=4.5, step=0.5)
                prep = st.number_input('Restaurant preparation estimate (min)', min_value=1.0, max_value=120.0, value=18.0, step=1.0)
                now_ist = datetime.now(INDIA_TZ).replace(tzinfo=None, second=0, microsecond=0)
                order_date = st.date_input('Order date', value=now_ist.date())
                order_clock = st.time_input('Order time', value=now_ist.time(), step=60)
                order_time = datetime.combine(order_date, order_clock)
            with right:
                traffic = st.selectbox('Traffic', ['Low', 'Medium', 'High', 'Jam'], index=1)
                weather = st.selectbox('Weather', ['Clear', 'Cloudy', 'Rain', 'Heavy Rain'])
                vehicle = st.selectbox('Delivery vehicle', ['Motorcycle', 'Scooter', 'Bicycle', 'Other'])
                workload = st.number_input('Courier active orders', min_value=0, max_value=20, value=1)
                festival = st.checkbox('Festival or unusually high demand')
            submitted = st.form_submit_button('Estimate delivery time', type='primary', use_container_width=True)
        if submitted:
            payload = {
                'city': city, 'state': state, 'city_zone': zone, 'distance_km': distance,
                'estimated_prep_time_min': prep, 'order_timestamp': order_time.isoformat(),
                'weather_condition': weather, 'temperature_c': 27, 'rainfall_mm': 0,
                'traffic_level': traffic, 'rider_rating': 4.5,
                'active_rider_orders': workload, 'vehicle_type': vehicle,
                'is_festival': int(festival),
            }
            try:
                prediction = client.post('/predict', payload)
                eta = float(prediction['predicted_delivery_time_min'])
                eta_col, confidence_col = st.columns(2)
                eta_col.metric('Estimated delivery duration', f'{eta:.0f} min')
                confidence_col.metric('Estimate type', 'Model estimate')
                st.success(f"If placed now, this order is estimated to arrive around {(order_time + pd.Timedelta(minutes=eta)).strftime('%I:%M %p')}.")
                method = prediction.get('prediction_method', 'trained-model')
                method_label = 'trained model' if method == 'trained-model' else 'fallback estimate (model unavailable)'
                st.caption(f"{method_label} · Model {prediction.get('model_version', 'unknown')} · based on {distance:.1f} km, {traffic.lower()} traffic, and {prep:.0f} min preparation estimate. Actual arrival times can vary.")
            except Exception as exc:
                st.error(f'Could not create an estimate: {exc}')
                st.caption('Check that the API is running and that a trained model artifact is available.')

    if page == 'Executive Overview':
        @st.fragment(run_every=30)
        def executive_view():
            try:
                overview = client.get('/analytics/overview')
                festival = client.get('/analytics/festival')
                delays = client.get('/analytics/delays')
                live = client.get('/analytics/live')

                header_left, header_right = st.columns([4, 1])
                header_left.markdown('## Operations Overview')
                header_left.caption('Delivery performance and delay intelligence · historical demo dataset')
                source_label = 'SYNTHETIC DATA' if live.get('data_is_synthetic') else 'AVAILABLE DATA'
                header_right.markdown(f'<div style="text-align:right"><b>DEMO DATA</b><div class="tiny-muted">{source_label} · Refreshed {datetime.now().strftime("%H:%M:%S")}</div></div>', unsafe_allow_html=True)

                search, _ = st.columns([3, 2])
                search_text = search.text_input('Search operations', placeholder='Search zones, traffic, or weather', label_visibility='collapsed')

                k1, k2, k3, k4 = st.columns(4)
                k1.markdown(visual_card('Historical orders', f"{overview['total_orders']:,}", '🧾', '#edf4ff', 'Recorded demo deliveries'), unsafe_allow_html=True)
                k2.markdown(visual_card('Average delivery', f"{overview['average_delivery_time']:.1f} min", '🛵', '#fff1e8', 'Across all zones'), unsafe_allow_html=True)
                k3.markdown(visual_card('Delayed orders', f"{overview['delayed_order_count']:,}", '⏱️', '#ffeded', 'Above 45 minutes'), unsafe_allow_html=True)
                k4.markdown(visual_card('On-time rate', f"{overview['on_time_delivery_percentage']:.1f}%", '✓', '#e9f7f1', 'Within 45 minutes'), unsafe_allow_html=True)

                chart_frame = pd.read_csv('data/processed/orders.csv', parse_dates=['order_timestamp'])
                for required_column in ('order_id', 'traffic_level', 'weather_condition', 'city_zone', 'actual_delivery_time_min'):
                    if required_column not in chart_frame:
                        chart_frame[required_column] = 'Unknown'
                chart_frame['date'] = chart_frame['order_timestamp'].dt.floor('D')
                trend = chart_frame.groupby('date').agg(
                    Orders=('order_id', 'count'),
                    Delivered=('actual_delivery_time_min', lambda value: int((value <= 45).sum()))
                ).reset_index()

                left, middle, right = st.columns([1.25, 1.25, .8])
                trend_chart = px.line(trend.tail(30), x='date', y=['Orders', 'Delivered'], labels={'value':'Count','date':'Date','variable':''}, template='plotly_white')
                trend_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', legend_orientation='h', margin=dict(l=20,r=20,t=45,b=20), height=300, title='Operational Volume', font=dict(color='#344054'), xaxis=dict(gridcolor='#edf1f5'), yaxis=dict(gridcolor='#edf1f5'))
                trend_chart.update_traces(line=dict(width=3))
                left.plotly_chart(trend_chart, use_container_width=True)

                zone_frame = pd.DataFrame(delays.get('zone', []))
                if zone_frame.empty or 'city_zone' not in zone_frame:
                    zone_frame = chart_frame.groupby('city_zone')['actual_delivery_time_min'].mean().reset_index().rename(columns={'actual_delivery_time_min': 'average_delivery_time'})
                zone_frame = zone_frame.sort_values('average_delivery_time', ascending=False).head(8)
                zone_chart = px.bar(zone_frame, x='average_delivery_time', y='city_zone', orientation='h', template='plotly_white', text_auto='.1f')
                zone_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', margin=dict(l=20,r=20,t=45,b=20), height=300, title='Zone Delay', xaxis_title='Minutes', yaxis_title='', font=dict(color='#344054'), xaxis=dict(gridcolor='#edf1f5'), yaxis=dict(gridcolor='#edf1f5'))
                middle.plotly_chart(zone_chart, use_container_width=True)

                traffic_frame = pd.DataFrame(delays.get('traffic', []))
                if traffic_frame.empty or 'traffic_level' not in traffic_frame:
                    traffic_frame = chart_frame.groupby('traffic_level')['actual_delivery_time_min'].mean().reset_index().rename(columns={'actual_delivery_time_min': 'average_delivery_time'})
                status_chart = px.pie(traffic_frame, names='traffic_level', values='average_delivery_time', hole=.68, template='plotly_white')
                status_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', margin=dict(l=10,r=10,t=45,b=10), height=300, title='Traffic Distribution', showlegend=True, font=dict(color='#344054'))
                right.plotly_chart(status_chart, use_container_width=True)

                bottom_left, bottom_right = st.columns([1.3, 1])
                weather_frame = pd.DataFrame(delays.get('weather', []))
                if weather_frame.empty or 'weather_condition' not in weather_frame:
                    weather_frame = chart_frame.groupby('weather_condition')['actual_delivery_time_min'].mean().reset_index().rename(columns={'actual_delivery_time_min': 'average_delivery_time'})
                weather_frame = weather_frame.sort_values('average_delivery_time', ascending=False)
                weather_chart = px.bar(weather_frame, x='weather_condition', y='average_delivery_time', template='plotly_white', text_auto='.1f')
                weather_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', margin=dict(l=20,r=20,t=45,b=20), height=260, title='Weather Impact', xaxis_title='', yaxis_title='Avg minutes', font=dict(color='#344054'), xaxis=dict(gridcolor='#edf1f5'), yaxis=dict(gridcolor='#edf1f5'))
                bottom_left.plotly_chart(weather_chart, use_container_width=True)

                live_events = chart_frame.sort_values('order_timestamp', ascending=False).copy()
                if search_text:
                    needle = search_text.casefold()
                    searchable_columns = [column for column in ('order_id', 'city_zone', 'traffic_level', 'weather_condition') if column in live_events]
                    if searchable_columns:
                        matches = live_events[searchable_columns].astype(str).apply(lambda column: column.str.casefold().str.contains(needle, na=False)).any(axis=1)
                        live_events = live_events[matches]
                live_events = live_events.head(8).copy()
                bottom_right.markdown('<div class="panel-title">Latest historical records</div>', unsafe_allow_html=True)
                mini_rows = []
                for _, record in live_events.iterrows():
                    traffic_value = str(record.get('traffic_level', 'Unknown'))
                    traffic_icon = {'Jam':'🚦','High':'🟠','Medium':'🟡','Low':'🟢'}.get(traffic_value, '📦')
                    mini_rows.append(f'''
                    <div class="mini-list-row">
                      <div class="mini-list-icon">{traffic_icon}</div>
                      <div><div class="mini-list-main">Order {record.get('order_id', 'Unknown')}</div><div class="mini-list-sub">{record.get('city_zone', 'Unknown')} · {traffic_value} traffic</div></div>
                      <div class="mini-list-value">{float(record.get('actual_delivery_time_min', 0)):.0f} min</div>
                    </div>
                    ''')
                bottom_right.markdown(''.join(mini_rows), unsafe_allow_html=True)
            except Exception as exc:
                st.error(f'Live operations data unavailable: {exc}')

        executive_view()

    elif page == 'Predict Delivery Time':
        st.markdown('## Restaurant to customer route')
        st.caption('Choose a state, city, mapped restaurant, and customer address. Place listings come from OpenStreetMap and may be incomplete.')
        loc_left, loc_right = st.columns(2)
        with loc_left:
            state = st.selectbox('State or union territory', INDIAN_STATES_AND_UTS, index=10, key='route_state')
            city_query = st.text_input('City or town', 'Bengaluru', key='route_city_query')
            place_type_label = st.selectbox('Place type', ['Restaurant', 'Hotel', 'Restaurant or hotel'], key='route_place_type')
            place_category = {'Restaurant': 'restaurant', 'Hotel': 'hotel', 'Restaurant or hotel': 'both'}[place_type_label]
            if st.button('Find cities in this state'):
                try:
                    st.session_state.pop('route', None)
                    st.session_state.pop('route_restaurants', None)
                    st.session_state.pop('selected_route_city', None)
                    found = client.get(f"/locations/cities?state={requests.utils.quote(state)}", timeout=25)['cities']
                    st.session_state['route_cities'] = found
                    st.session_state['route_cities_state'] = state
                    if not found:
                        st.warning('No city matches came back. Search the city name directly below.')
                except Exception as exc:
                    st.error(f'City lookup failed: {exc}')
            city_options = st.session_state.get('route_cities', []) if st.session_state.get('route_cities_state') == state else []
            city_labels = [item['label'] or item['name'] for item in city_options]
            selected_city_label = st.selectbox('Choose a city', city_labels, key='route_city_choice') if city_labels else None
            if st.button('Find places near city'):
                try:
                    st.session_state.pop('route', None)
                    if selected_city_label:
                        selected_city = city_options[city_labels.index(selected_city_label)]
                        st.session_state['selected_route_city'] = selected_city
                    else:
                        city_result = client.get(f"/locations/search?q={requests.utils.quote(f'{city_query}, {state}')}", timeout=25)['results']
                        st.session_state['selected_route_city'] = city_result[0] if city_result else None
                    selected_city = st.session_state.get('selected_route_city')
                    if not selected_city:
                        st.warning('Could not find that city. Check the spelling and try again.')
                    else:
                        location_name = f"{selected_city['name']}, {state}"
                        query = f"/locations/places?latitude={selected_city['latitude']}&longitude={selected_city['longitude']}&category={place_category}&location={requests.utils.quote(location_name)}"
                        response = client.get(query, timeout=30)
                        st.session_state['route_restaurants'] = response['places']
                        st.session_state['route_places_next_page_token'] = response.get('next_page_token')
                        st.session_state['route_places_source'] = response.get('source')
                        st.session_state['route_places_context'] = (
                            state, selected_city.get('osm_id') or selected_city['name'], place_category,
                        )
                except Exception as exc:
                    st.error(f'Restaurant lookup failed: {exc}')
            selected_city = city_options[city_labels.index(selected_city_label)] if selected_city_label and selected_city_label in city_labels else st.session_state.get('selected_route_city')
            city_key = (selected_city.get('osm_id') or selected_city['name']) if selected_city else city_query.strip().casefold()
            current_place_context = (state, city_key, place_category)
            restaurants = st.session_state.get('route_restaurants', []) if st.session_state.get('route_places_context') == current_place_context else []
            if restaurants:
                st.caption(f"Place source: {st.session_state.get('route_places_source', 'OpenStreetMap')} · results may be paginated")
                restaurant_labels = [f"{item['name']} · {item['address']}".strip(' ·') for item in restaurants]
                chosen_restaurant_label = st.selectbox(place_type_label, restaurant_labels, key='route_restaurant_choice')
                restaurant = restaurants[restaurant_labels.index(chosen_restaurant_label)]
                if st.session_state.get('route_places_next_page_token') and st.button('Load more places'):
                    try:
                        selected_city = st.session_state.get('selected_route_city', {})
                        location_name = f"{selected_city.get('name', city_query)}, {state}"
                        query = f"/locations/places?latitude={selected_city.get('latitude', 0)}&longitude={selected_city.get('longitude', 0)}&category={place_category}&location={requests.utils.quote(location_name)}&page_token={requests.utils.quote(st.session_state['route_places_next_page_token'])}"
                        response = client.get(query, timeout=30)
                        st.session_state['route_restaurants'].extend(response['places'])
                        st.session_state['route_places_next_page_token'] = response.get('next_page_token')
                        st.rerun()
                    except Exception as exc:
                        st.error(f'Could not load more places: {exc}')
            else:
                restaurant = None
                if 'route_restaurants' in st.session_state:
                    st.warning('No named restaurants were returned for this city area. Try another city result or nearby neighborhood.')
                else:
                    st.caption('Search a city to load nearby mapped restaurants.')
        with loc_right:
            destination_query = st.text_input('Customer address or landmark', key='customer_destination_query', placeholder='e.g. Indiranagar Metro Station, Bengaluru')
            if st.button('Search customer destination'):
                try:
                    st.session_state.pop('route', None)
                    found = client.get(f"/locations/search?q={requests.utils.quote(destination_query)}", timeout=25)['results'] if len(destination_query.strip()) >= 3 else []
                    st.session_state['destination_options'] = found
                except Exception as exc:
                    st.error(f'Destination search failed: {exc}')
            destination_options = st.session_state.get('destination_options', [])
            destination_labels = [item['label'] or item['name'] for item in destination_options]
            if destination_labels:
                destination_label = st.selectbox('Select the matching destination', destination_labels, key='destination_choice')
                destination = destination_options[destination_labels.index(destination_label)]
            else:
                destination = None
                st.caption('Search for an address, neighborhood, or landmark to place the customer pin.')

        if st.button('Get road route', type='primary'):
            if not restaurant or not destination:
                st.warning('Select a restaurant and a customer destination first.')
            else:
                try:
                    route = client.post('/routing/route', {
                        'start_latitude': restaurant['latitude'], 'start_longitude': restaurant['longitude'],
                        'end_latitude': destination['latitude'], 'end_longitude': destination['longitude'],
                    })
                    st.session_state['route'] = route
                    st.session_state['route_origin'] = restaurant
                    st.session_state['route_destination'] = destination
                    if route.get('road_distance_km') is not None:
                        st.success(f"{route['road_distance_km']:.1f} km · {route['road_duration_min']:.0f} min road estimate · {route['source']}")
                    else:
                        st.warning(f"Road routing is unavailable. Showing a straight-line preview ({route.get('straight_line_distance_km', 0):.1f} km); it is not a driving route or ETA.")
                except Exception as exc:
                    st.error(f'Road routing unavailable: {exc}')

        route_is_current = bool(
            restaurant and destination
            and st.session_state.get('route_origin', {}).get('latitude') == restaurant.get('latitude')
            and st.session_state.get('route_origin', {}).get('longitude') == restaurant.get('longitude')
            and st.session_state.get('route_destination', {}).get('latitude') == destination.get('latitude')
            and st.session_state.get('route_destination', {}).get('longitude') == destination.get('longitude')
            and 'route' in st.session_state
        )
        if route_is_current:
            route = st.session_state['route']
            origin = st.session_state['route_origin']
            destination = st.session_state['route_destination']
            origin_text = requests.utils.quote(f"{origin['name']} {origin.get('address', '')}", safe='')
            destination_text = requests.utils.quote(f"{destination['name']} {destination.get('label', '')}", safe='')
            directions_url = f'https://www.google.com/maps/dir/?api=1&origin={origin_text}&destination={destination_text}&travelmode=driving'
            if origin.get('source') == 'Google Places' and route.get('source') != 'straight-line-fallback':
                st.link_button('Open driving directions in Google Maps', directions_url)
            else:
                geometry = route.get('geometry') or [[origin['latitude'], origin['longitude']], [destination['latitude'], destination['longitude']]]
                route_map = go.Figure()
                route_map.add_trace(go.Scattermapbox(lat=[point[0] for point in geometry], lon=[point[1] for point in geometry], mode='lines', line=dict(color='#31bdf6', width=5), name='Approximate line' if route.get('source') == 'straight-line-fallback' else 'Road route'))
                route_map.add_trace(go.Scattermapbox(lat=[origin['latitude'], destination['latitude']], lon=[origin['longitude'], destination['longitude']], mode='markers+text', text=[origin['name'], destination['name']], textposition='top right', marker=dict(size=12, color=['#2563eb', '#e11d48']), name='Stops'))
                title = (f"{route['road_distance_km']:.1f} km mapped road route · © OpenStreetMap contributors" if route.get('road_distance_km') is not None else 'Approximate straight line only · © OpenStreetMap contributors')
                route_map.update_layout(mapbox=dict(style='open-street-map', center=dict(lat=sum(point[0] for point in geometry)/len(geometry), lon=sum(point[1] for point in geometry)/len(geometry)), zoom=11), margin=dict(l=0,r=0,t=20,b=0), height=320, paper_bgcolor='#ffffff', font=dict(color='#344054'), title=title)
                st.plotly_chart(route_map, use_container_width=True)
                if route.get('source') == 'straight-line-fallback':
                    st.link_button('Open driving directions in Google Maps', directions_url)

        with st.form('prediction'):
            left, right = st.columns(2)
            with left:
                zone = st.text_input('Delivery zone', 'Central')
                prep = st.number_input('Restaurant preparation estimate (min)', 1.0, 120.0, 18.0)
                now_ist = datetime.now(INDIA_TZ).replace(tzinfo=None, second=0, microsecond=0)
                order_date = st.date_input('Order date', value=now_ist.date(), key='prediction_order_date')
                order_clock = st.time_input('Order time', value=now_ist.time(), step=60, key='prediction_order_clock')
                timestamp = datetime.combine(order_date, order_clock)
                weather = st.selectbox('Weather', ['Clear', 'Cloudy', 'Rain', 'Heavy Rain'])
                temperature = st.number_input('Temperature C', -20.0, 55.0, 27.0)
                rainfall = st.number_input('Rainfall mm', 0.0, 500.0, 0.0)
            with right:
                traffic = st.selectbox('Traffic', ['Low', 'Medium', 'High', 'Jam'])
                rating = st.slider('Rider rating', 1.0, 5.0, 4.25)
                workload = st.number_input('Active rider orders', 0, 20, 1)
                vehicle = st.selectbox('Vehicle', ['Motorcycle', 'Scooter', 'Bicycle', 'Other'])
                festival = st.checkbox('Festival period')
                progress = st.selectbox('Order progress', ['In progress', 'Delivered'], key='prediction_progress')
                elapsed_from_clock = max(0.0, (datetime.now(INDIA_TZ).replace(tzinfo=None) - timestamp).total_seconds() / 60)
                if progress == 'In progress':
                    observed_minutes = min(600.0, round(elapsed_from_clock, 1))
                    st.caption(f'Elapsed time at submit: {observed_minutes:.1f} min, calculated from the order time and current clock.')
                elif progress == 'Delivered':
                    observed_minutes = st.number_input('Actual delivery duration (min)', 0.0, 600.0, 30.0, step=1.0)
            submitted = st.form_submit_button('Predict delivery time')

        if submitted and route_is_current and st.session_state['route'].get('road_distance_km') is not None and (
            float(st.session_state['route']['road_distance_km']) < 0.1
            or float(st.session_state['route']['road_distance_km']) > 50
            or float(st.session_state['route']['road_duration_min']) > 300
        ):
            st.warning('This route is outside the ETA model input range (0.1–50 km and up to 300 minutes). Choose a nearer destination or use the road route for distance and duration only.')
        elif submitted:
            payload = {
                'city': st.session_state.get('selected_route_city', {}).get('name', city_query),
                'state': state, 'city_zone': zone,
                'distance_km': float(st.session_state.get('route', {}).get('road_distance_km') or 5.0) if route_is_current else 5.0,
                'estimated_prep_time_min': prep, 'order_timestamp': timestamp.isoformat(),
                'weather_condition': weather, 'temperature_c': temperature,
                'rainfall_mm': rainfall, 'traffic_level': traffic,
                'rider_rating': rating, 'active_rider_orders': workload,
                'vehicle_type': vehicle, 'is_festival': int(festival),
            }
            if route_is_current:
                route = st.session_state['route']
                if route.get('road_distance_km') is not None:
                    payload['route_duration_min'] = float(route['road_duration_min'])
                    payload['distance_km'] = float(route['road_distance_km'])
                else:
                    payload['distance_km'] = min(50.0, max(0.1, float(route.get('straight_line_distance_km') or 4.0) * 1.3))
            try:
                prediction = client.post('/predict', payload)
                estimate = float(prediction['predicted_delivery_time_min'])
                st.metric('Estimated delivery duration', f'{estimate:.1f} min')
                method = prediction.get('prediction_method', 'trained-model')
                if method != 'trained-model':
                    st.warning('The trained model is unavailable; this duration uses the clearly labeled rule-based fallback.')
                if observed_minutes <= estimate:
                    if progress == 'Delivered':
                        st.success(f'No delay: delivered in {observed_minutes:.1f} min, within the {estimate:.1f} min estimate.')
                    else:
                        st.success(f'No delay detected: {observed_minutes:.1f} min elapsed against a {estimate:.1f} min estimate.')
                        st.caption(f'About {max(0.0, estimate - observed_minutes):.1f} estimated minutes remain.')
                else:
                    delay_minutes = observed_minutes - estimate
                    status = 'delivery is late' if progress == 'Delivered' else 'order is running late'
                    st.error(f'{status.title()} by {delay_minutes:.1f} min compared with the estimate.')
                    explanation = client.post('/explain', payload)
                    st.subheader('Delay contributing factors')
                    st.write(explanation['plain_english'])
                    for factor in explanation['main_contributors'][:5]:
                        minutes = abs(float(factor['contribution']))
                        direction = 'adds to' if factor['effect'] == 'longer' else 'reduces'
                        st.markdown(f"**{factor['label']}**: {factor['observed_value']}  ")
                        st.caption(f"This factor {direction} the model's estimate by about {minutes:.1f} minutes.")
                    if explanation.get('explanation_method') == 'transparent-heuristic':
                        st.caption('These are components of the rule-based fallback estimate, not confirmed causes of the actual overrun.')
                    else:
                        st.caption('These are model attributions from the order conditions, not confirmed causes of the actual overrun.')
            except Exception as exc:
                st.error(f'Prediction failed: {exc}')

    elif page == 'Delay Intelligence':
        try:
            data = pd.read_csv('data/splits/sealed_test_features.csv')
            targets = pd.read_csv('data/predictions/sealed_test_predictions.csv')
            chart_caption = 'Sealed-test prediction distribution.'
            if targets.empty or 'predicted_delivery_time_min' not in targets:
                raise FileNotFoundError('No stored prediction file')
            if 'order_id' in data and 'order_id' in targets and 'traffic_level' in data:
                chart = targets.merge(data[['order_id', 'traffic_level']], on='order_id', how='left')
            else:
                chart = targets.copy()
        except Exception:
            try:
                from src.features.feature_engineering import FEATURE_COLUMNS, add_prediction_features
                from src.models.predict import DeliveryPredictor

                source = pd.read_csv('data/processed/orders.csv', parse_dates=['order_timestamp']).tail(500).copy()
                enriched = add_prediction_features(source)
                predicted = DeliveryPredictor().model.predict(enriched[FEATURE_COLUMNS])
                chart = pd.DataFrame({'predicted_delivery_time_min': predicted, 'traffic_level': source['traffic_level']})
                chart_caption = 'On-demand predictions for up to 500 recent demo records; these are historical synthetic data, not live orders.'
            except Exception as exc:
                chart = pd.DataFrame()
                st.warning(f'Predictions are unavailable: {exc}')
        if not chart.empty and 'predicted_delivery_time_min' in chart:
            color = 'traffic_level' if 'traffic_level' in chart else None
            distribution = px.histogram(chart, x='predicted_delivery_time_min', color=color, nbins=30, title='Predicted Duration Distribution', template='plotly_white')
            distribution.update_layout(paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', font=dict(color='#344054'), xaxis=dict(gridcolor='#edf1f5'), yaxis=dict(gridcolor='#edf1f5'))
            st.plotly_chart(distribution, use_container_width=True)
            st.caption(chart_caption)

    elif page == 'Operations Assistant':
        st.markdown('## Operations Assistant')
        st.caption('Ask about delays, zones, traffic, rider workload, weather, restaurants, or festivals.')

        if 'chat_history' not in st.session_state:
            st.session_state.chat_history = [
                {'role': 'assistant', 'content': 'Hi, I’m your delivery operations assistant. What would you like to improve today?'}
            ]

        for message in st.session_state.chat_history:
            with st.chat_message(message['role']):
                st.write(message['content'])

        question = st.chat_input('Ask about your delivery operations')
        if question:
            st.session_state.chat_history.append({'role': 'user', 'content': question})
            with st.chat_message('user'):
                st.write(question)
            try:
                response = client.post('/chat', {'message': question})
                answer = response['answer']
            except Exception as exc:
                answer = f'I could not read the current operations data. {exc}'
            st.session_state.chat_history.append({'role': 'assistant', 'content': answer})
            with st.chat_message('assistant'):
                st.write(answer)

    elif page == 'Festival Analysis':
        try:
            festival = client.get('/analytics/festival')
            frame = pd.DataFrame([
                {'Period': 'Normal', 'Average delivery (min)': festival['normal_average_delivery_min']},
                {'Period': 'Festival', 'Average delivery (min)': festival['festival_average_delivery_min']},
            ])
            st.plotly_chart(px.bar(frame, x='Period', y='Average delivery (min)', title='Festival Distribution Shift'), use_container_width=True)
            shifted = festival['difference_min']
            if shifted > 5:
                st.warning(f"Festival demand creates a notable delay shift of {shifted:.1f} minutes.")
            elif shifted > 0:
                st.info(f"Festival orders are slower by {shifted:.1f} minutes on average.")
            else:
                st.success(f"The current data shows little or no festival delay shift ({shifted:.1f} minutes).")
        except Exception as exc:
            st.error(str(exc))

    elif page == 'Historical Orders':
        st.markdown('## Historical Orders')
        st.info('These are generated historical demo records. They are not active customer orders, and delivery status is not available in this dataset.')
        try:
            frame = pd.read_csv('data/processed/orders.csv', parse_dates=['order_timestamp']).sort_values('order_timestamp', ascending=False)
            search = st.text_input('Search order or zone')
            if search:
                mask = frame['order_id'].astype(str).str.contains(search, case=False, na=False) | frame['city_zone'].astype(str).str.contains(search, case=False, na=False)
                frame = frame.loc[mask]

            display = frame.head(100).copy()
            display = display[['order_id', 'order_timestamp', 'city_zone', 'traffic_level', 'weather_condition', 'rider_id', 'actual_delivery_time_min']]
            display.columns = ['Order', 'Order time', 'Zone', 'Traffic', 'Weather', 'Rider', 'Actual delivery (min)']
            st.dataframe(display, use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(f'Orders are currently unavailable: {exc}')
