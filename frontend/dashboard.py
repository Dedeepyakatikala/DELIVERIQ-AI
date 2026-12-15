from datetime import datetime
import json
from pathlib import Path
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


@st.cache_data(ttl=300, max_entries=4, show_spinner=False)
def load_dataset(path: str, modified_ns: int, file_size: int, parse_dates: bool = False) -> pd.DataFrame:
    date_columns = ['order_timestamp'] if parse_dates else None
    return pd.read_csv(path, parse_dates=date_columns)


def cached_dataset(path: str, parse_dates: bool = False) -> pd.DataFrame:
    file_path = Path(path)
    stat = file_path.stat()
    return load_dataset(str(file_path.resolve()), stat.st_mtime_ns, stat.st_size, parse_dates)


@st.cache_data(ttl=15, max_entries=1, show_spinner=False)
def api_health_status() -> dict:
    try:
        return ApiClient().get('/health', timeout=3)
    except Exception as exc:
        return {'error': str(exc)}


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
        :root { --ink:#17243a; --muted:#708097; --panel:#ffffff; --line:#e8edf5; --cyan:#0b8bdb; }
        .stApp { background:linear-gradient(145deg,#f6f9fd 0%,#edf3fa 100%); color:var(--ink); }
        [data-testid="stSidebar"] { background:linear-gradient(180deg,#071426 0%,#101e34 100%); border-right:1px solid #1c2c44; }
        [data-testid="stSidebar"] * { color:#dce7f5; }
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color:#98abc3; }
        [data-testid="stSidebar"] [role="radiogroup"] label { border:1px solid transparent; border-radius:10px; padding:8px 10px; margin:3px 0; transition:background .18s ease,border .18s ease; }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#1b304d; border-color:#284665; }
        [data-testid="stSidebar"] [role="radiogroup"] label[data-checked="true"] { background:linear-gradient(100deg,#087bc4,#1264ac); box-shadow:0 5px 16px #057dc538; }
        [data-testid="stHeader"] { background:rgba(246,249,253,.86); }
        .block-container { max-width: 1660px; padding: 1.6rem 2rem 3rem; }
        h1,h2,h3 { color:var(--ink); letter-spacing:-.025em; }
        [data-testid="stMetric"] { background:linear-gradient(145deg,#fff,#f8fbff); border:1px solid var(--line); border-radius:16px; min-height:118px; padding:17px; box-shadow:0 8px 24px rgba(23,47,83,.06); transition:transform .18s ease,box-shadow .18s ease; }
        [data-testid="stMetric"]:hover { transform:translateY(-2px); box-shadow:0 12px 28px rgba(23,47,83,.1); }
        [data-testid="stMetricLabel"] { color:var(--muted); }
        [data-testid="stMetricValue"] { color:#17243a; font-size:28px; }
        .deliveriq-panel { background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:16px 18px; box-shadow:0 8px 24px rgba(23,47,83,.04); }
        [data-testid="stChatMessage"] { background:#fff; border:1px solid var(--line); border-radius:14px; }
        [data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
        [data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button { border-radius:10px; font-weight:650; transition:transform .16s ease,box-shadow .16s ease; }
        [data-testid="stButton"] button:hover,[data-testid="stFormSubmitButton"] button:hover { transform:translateY(-1px); box-shadow:0 6px 16px rgba(11,139,219,.16); }
        .tiny-muted { color:var(--muted); font-size:12px; }
        .brand { font-size:21px;font-weight:800;letter-spacing:.2px; }
        .brand-mark { color:#57b8ff; }
        .visual-card { min-height:116px; display:flex; align-items:center; justify-content:space-between; overflow:hidden; background:linear-gradient(145deg,#fff,#f8fbff); border:1px solid var(--line); border-radius:16px; padding:17px; box-shadow:0 8px 24px rgba(23,47,83,.06); transition:transform .18s ease,box-shadow .18s ease; }
        .visual-card:hover { transform:translateY(-2px); box-shadow:0 12px 28px rgba(23,47,83,.1); }
        .visual-card-label { color:var(--muted); font-size:11px; font-weight:750; letter-spacing:.075em; text-transform:uppercase; margin-bottom:8px; }
        .visual-card-value { color:var(--ink); font-size:27px; font-weight:800; line-height:1.05; }
        .visual-card-foot { color:var(--muted); font-size:11px; margin-top:9px; }
        .visual-card-icon { width:46px; height:46px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:24px; }
        .panel-title { font-size:15px; font-weight:800; color:var(--ink); margin:2px 0 10px; }
        .mini-list-row { display:grid; grid-template-columns:34px 1fr auto; align-items:center; gap:9px; border-bottom:1px solid #edf1f5; padding:8px 2px; }
        .mini-list-icon { width:34px;height:34px;border-radius:11px;display:flex;align-items:center;justify-content:center;background:#f1f5fb;font-size:16px; }
        .mini-list-main { font-size:12px;font-weight:800;color:#344054; }
        .mini-list-sub { font-size:10px;color:#667085;margin-top:2px; }
        .mini-list-value { font-size:11px;font-weight:800;color:#344054; }
        @media (max-width: 760px) { .block-container { padding:1rem .8rem 2rem; } .visual-card { min-height:100px; padding:12px; } .visual-card-value { font-size:22px; } }
    </style>
    ''', unsafe_allow_html=True)

    st.sidebar.markdown('<div class="brand"><span class="brand-mark">◆</span> DeliverIQ</div>', unsafe_allow_html=True)
    st.sidebar.caption('Delivery intelligence · operations workspace')

    client = ApiClient()
    page = st.sidebar.radio('Workspace', [
        '⌂ Executive Overview', '⌁ Customer ETA', '≡ Historical Orders', '⌖ Predict Delivery Time',
        '◉ Delay Intelligence', '✦ Operations Assistant', '◆ Festival Impact',
        '◎ Public Restaurant Directory',
        '▥ Model Performance', '▤ Data Intelligence', '◷ System Status'
    ])
    page = page.split(' ', 1)[1]
    api_health = api_health_status()
    if api_health.get('error'):
        st.sidebar.error(api_health['error'])
    else:
        st.sidebar.caption(f"API connected · model {api_health.get('model', 'unknown')}")

    if page == 'Customer ETA':
        st.markdown('# Your delivery estimate')
        st.caption('Explore an ETA estimate from route, preparation, traffic, weather, and courier conditions.')
        st.info('This is a planning estimate only. It does not create an order or connect to a live courier dispatch feed.')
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

    elif page == 'Public Restaurant Directory':
        st.markdown('## Public Restaurant Directory')
        st.caption('Explore publicly mapped restaurant listings. These are place records, not delivery orders or endorsements.')
        city_query = st.text_input('City or neighborhood', 'Bengaluru', key='public_places_city')
        if st.button('Find matching places', type='primary'):
            try:
                results = client.get(
                    f"/locations/search?q={requests.utils.quote(f'{city_query}, India')}",
                    timeout=20,
                ).get('results', [])
                if results:
                    st.session_state['public_place_options'] = results
                else:
                    st.session_state.pop('public_place_options', None)
                    st.warning('No matching places were found. Try a nearby landmark or another spelling.')
            except Exception as exc:
                st.error(f'Public place search is unavailable: {exc}')

        place_options = st.session_state.get('public_place_options', [])
        if place_options:
            labels = [place.get('label') or place.get('name', 'Unnamed place') for place in place_options]
            selected_label = st.selectbox('Choose a search area', labels, key='public_place_choice')
            selected_place = place_options[labels.index(selected_label)]
            radius_km = st.slider('OpenStreetMap search radius', 1, 8, 5, format='%d km')
            if st.button('Load public restaurant listings'):
                try:
                    query = (
                        f"/locations/places?latitude={selected_place['latitude']}"
                        f"&longitude={selected_place['longitude']}&category=restaurant"
                        f"&radius_m={radius_km * 1000}"
                        f"&location={requests.utils.quote(selected_label)}"
                    )
                    response = client.get(query, timeout=30)
                    st.session_state['public_restaurant_results'] = response.get('places', [])
                    st.session_state['public_restaurant_source'] = response.get('source', 'OpenStreetMap')
                    st.session_state['public_restaurant_context'] = selected_label
                except Exception as exc:
                    st.error(f'Public restaurant listings are unavailable: {exc}')

            restaurants = st.session_state.get('public_restaurant_results', [])
            if restaurants and st.session_state.get('public_restaurant_context') == selected_label:
                source = st.session_state.get('public_restaurant_source', 'OpenStreetMap')
                st.success(f'{len(restaurants)} public listings · Source: {source}')
                listing_frame = pd.DataFrame(restaurants)
                if {'latitude', 'longitude'}.issubset(listing_frame.columns):
                    st.map(listing_frame, latitude='latitude', longitude='longitude')
                display_columns = [column for column in ('name', 'address', 'category', 'source', 'osm_id') if column in listing_frame]
                st.dataframe(
                    listing_frame[display_columns].rename(columns={
                        'name': 'Restaurant', 'address': 'Mapped address',
                        'category': 'Category', 'source': 'Source', 'osm_id': 'Source record ID',
                    }),
                    use_container_width=True,
                    hide_index=True,
                )
                if source.startswith('OpenStreetMap'):
                    st.link_button('OpenStreetMap data and attribution', 'https://www.openstreetmap.org/copyright')
                    st.caption('© OpenStreetMap contributors · Listing coverage and details depend on community mapping.')
                elif source == 'Google Places':
                    st.caption('Listings supplied by the configured Google Places provider. Coverage and attribution follow its API terms.')
            elif st.session_state.get('public_restaurant_context') == selected_label:
                st.info('No named restaurant listings were returned for this search area.')

    if page == 'Executive Overview':
        @st.fragment
        def executive_view():
            try:
                overview = client.get('/analytics/overview')
                delays = overview.get('delays', {})

                header_left, header_right = st.columns([4, 1])
                header_left.markdown('## Operations Overview')
                header_left.caption('Delivery performance, service levels, and delay intelligence')
                synthetic_count = int(overview.get('synthetic_orders', 0))
                public_count = int(overview.get('public_orders', 0))
                total_count = int(overview.get('total_orders', 0))
                source_label = 'SYNTHETIC HISTORY' if total_count and synthetic_count == total_count else 'HISTORICAL RECORDS'
                backend_label = str(overview.get('data_source', 'historical dataset')).replace('-', ' ').upper()
                header_right.markdown(
                    f'<div style="text-align:right"><b>{source_label}</b>'
                    f'<div class="tiny-muted">{backend_label} · {synthetic_count:,} synthetic · '
                    f'{public_count:,} public source · Refreshed {datetime.now().strftime("%H:%M:%S")}</div></div>',
                    unsafe_allow_html=True,
                )

                search, _ = st.columns([3, 2])
                search_text = search.text_input('Search operations', placeholder='Search zones, traffic, or weather', label_visibility='collapsed')

                k1, k2, k3, k4 = st.columns(4)
                k1.markdown(visual_card('Historical orders', f"{overview['total_orders']:,}", '🧾', '#edf4ff', 'Available order records'), unsafe_allow_html=True)
                k2.markdown(visual_card('Average delivery', f"{overview['average_delivery_time']:.1f} min", '🛵', '#fff1e8', 'Across all zones'), unsafe_allow_html=True)
                k3.markdown(visual_card('Delayed orders', f"{overview['delayed_order_count']:,}", '⏱️', '#ffeded', 'Above 45 minutes'), unsafe_allow_html=True)
                k4.markdown(visual_card('On-time rate', f"{overview['on_time_delivery_percentage']:.1f}%", '✓', '#e9f7f1', 'Within 45 minutes'), unsafe_allow_html=True)

                trend = pd.DataFrame(overview.get('trend', []))
                if not trend.empty:
                    trend['date'] = pd.to_datetime(trend['date'])

                left, middle, right = st.columns([1.25, 1.25, .8])
                if not trend.empty:
                    trend_chart = px.line(trend.tail(30), x='date', y=['orders', 'delivered'], labels={'value':'Count','date':'Date','variable':''}, template='plotly_white')
                    trend_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', legend_orientation='h', margin=dict(l=20,r=20,t=45,b=20), height=300, title='Operational Volume', font=dict(color='#344054'), xaxis=dict(gridcolor='#edf1f5'), yaxis=dict(gridcolor='#edf1f5'))
                    trend_chart.update_traces(line=dict(width=3))
                    left.plotly_chart(trend_chart, use_container_width=True)
                else:
                    left.info('Daily order history is not available from the active data source.')

                zone_frame = pd.DataFrame(delays.get('zone', []))
                zone_frame = zone_frame.sort_values('average_delivery_time', ascending=False).head(8)
                if not zone_frame.empty:
                    zone_chart = px.bar(zone_frame, x='average_delivery_time', y='city_zone', orientation='h', template='plotly_white', text_auto='.1f')
                    zone_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', margin=dict(l=20,r=20,t=45,b=20), height=300, title='Zone Delay', xaxis_title='Minutes', yaxis_title='', font=dict(color='#344054'), xaxis=dict(gridcolor='#edf1f5'), yaxis=dict(gridcolor='#edf1f5'))
                    middle.plotly_chart(zone_chart, use_container_width=True)
                else:
                    middle.info('Zone delay data is not available.')

                traffic_frame = pd.DataFrame(delays.get('traffic', []))
                if not traffic_frame.empty:
                    status_chart = px.pie(traffic_frame, names='traffic_level', values='average_delivery_time', hole=.68, template='plotly_white')
                    status_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', margin=dict(l=10,r=10,t=45,b=10), height=300, title='Average Duration by Traffic', showlegend=True, font=dict(color='#344054'))
                    right.plotly_chart(status_chart, use_container_width=True)
                else:
                    right.info('Traffic impact data is not available.')

                bottom_left, bottom_right = st.columns([1.3, 1])
                weather_frame = pd.DataFrame(delays.get('weather', []))
                if not weather_frame.empty:
                    weather_frame = weather_frame.sort_values('average_delivery_time', ascending=False)
                    weather_chart = px.bar(weather_frame, x='weather_condition', y='average_delivery_time', template='plotly_white', text_auto='.1f')
                    weather_chart.update_layout(template='plotly_white', paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', margin=dict(l=20,r=20,t=45,b=20), height=260, title='Weather Impact', xaxis_title='', yaxis_title='Avg minutes', font=dict(color='#344054'), xaxis=dict(gridcolor='#edf1f5'), yaxis=dict(gridcolor='#edf1f5'))
                    bottom_left.plotly_chart(weather_chart, use_container_width=True)
                else:
                    bottom_left.info('Weather impact data is not available.')

                latest = client.get(
                    f'/analytics/orders?limit=8&offset=0&search={requests.utils.quote(search_text)}',
                    timeout=15,
                )
                live_events = pd.DataFrame(latest.get('orders', []))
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
            data = cached_dataset('data/splits/sealed_test_features.csv')
            targets = cached_dataset('data/predictions/sealed_test_predictions.csv')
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

                source = cached_dataset('data/processed/orders.csv', parse_dates=True).tail(500).copy()
                enriched = add_prediction_features(source)
                predicted = DeliveryPredictor().model.predict(enriched[FEATURE_COLUMNS])
                chart = pd.DataFrame({'predicted_delivery_time_min': predicted, 'traffic_level': source['traffic_level']})
                chart_caption = 'On-demand predictions for up to 500 recent historical records; these are estimates, not live orders.'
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

    elif page == 'Festival Impact':
        try:
            frame = cached_dataset('data/processed/orders.csv', parse_dates=True)
            if 'festival_shift' not in frame:
                frame['festival_shift'] = 0
            duration = 'actual_delivery_time_min'
            normal = frame.loc[frame['is_festival'].eq(0)]
            festival = frame.loc[frame['is_festival'].eq(1)]
            shifted = frame.loc[frame['festival_shift'].eq(1)]
            normal_mean = float(normal[duration].mean()) if len(normal) else 0.0
            festival_mean = float(festival[duration].mean()) if len(festival) else 0.0
            delta = festival_mean - normal_mean
            delay_threshold = 35
            validation_mae = None
            shift_mae = None
            try:
                model_meta = json.loads(Path('artifacts/models/model_metadata.json').read_text(encoding='utf-8'))
                validation_mae = model_meta.get('validation_metrics', {}).get(model_meta.get('selected_model', ''), {}).get('mae')
                evaluation = json.loads(Path('docs/sealed_test_evaluation.json').read_text(encoding='utf-8'))
                if evaluation.get('evaluation_status') == 'sealed-test-final-one-pass':
                    shift_mae = evaluation.get('festival_shift', {}).get('shifted_festival', {}).get('model', {}).get('mae')
            except (OSError, ValueError, TypeError):
                pass
            k1, k2, k3, k4 = st.columns(4)
            k1.metric('Normal mean duration', f'{normal_mean:.2f} min', f'{len(normal):,} orders')
            k2.metric('Festival mean duration', f'{festival_mean:.2f} min', f'{len(festival):,} orders')
            k3.metric('Selected model validation MAE', f'{validation_mae:.2f} min' if validation_mae is not None else 'Unavailable', 'Chronological validation only')
            k4.metric('Festival-shift test MAE', f'{shift_mae:.2f} min' if shift_mae is not None else 'Not evaluated', 'Valid sealed test only')
            st.info(f'Historical duration shift: {delta:+.2f} min (festival minus normal; {len(shifted):,} explicitly shifted records). Synthetic records are identified as such. Model error is shown only from saved validation or a valid sealed-test evaluation.')
            if not len(festival):
                st.warning('This dataset has no festival-period rows yet. Regenerate it with the full data pipeline to populate this analysis.')
            else:
                st.markdown('### Operational Metrics: Normal vs Festival')
                op = pd.DataFrame([
                    {'Period': 'Normal', 'Average delivery (min)': normal_mean, 'Average prep (min)': float(normal['estimated_prep_time_min'].mean()), 'Delayed (%)': float((normal[duration] >= delay_threshold).mean() * 100)},
                    {'Period': 'Festival', 'Average delivery (min)': festival_mean, 'Average prep (min)': float(festival['estimated_prep_time_min'].mean()), 'Delayed (%)': float((festival[duration] >= delay_threshold).mean() * 100)},
                ]).melt(id_vars='Period', var_name='Metric', value_name='Value')
                st.plotly_chart(px.bar(op, x='Period', y='Value', color='Metric', barmode='group', template='plotly_white', title='Duration, preparation, and delay rate'), use_container_width=True)
                zones = frame.groupby(['city', 'city_zone', 'is_festival'])[duration].mean().unstack('is_festival').rename(columns={0: 'Normal avg (min)', 1: 'Festival avg (min)'})
                if {'Normal avg (min)', 'Festival avg (min)'}.issubset(zones.columns):
                    zones['Shift (min)'] = zones['Festival avg (min)'] - zones['Normal avg (min)']
                    zones = zones.dropna().sort_values('Shift (min)', ascending=False).head(12).reset_index()
                    st.markdown('### Zone Sensitivity Under Festival Demand')
                    st.plotly_chart(px.bar(zones, x='city_zone', y=['Normal avg (min)', 'Festival avg (min)'], barmode='group', color_discrete_sequence=['#64748b', '#e11d48'], template='plotly_white'), use_container_width=True)
                    st.dataframe(zones.rename(columns={'city':'City','city_zone':'Zone'}), use_container_width=True, hide_index=True)
                distance_bins = [0, 3, 7, 12, float('inf')]
                distance_labels = ['0–3 km', '3–7 km', '7–12 km', '12+ km']
                frame['Distance band'] = pd.cut(frame['distance_km'], bins=distance_bins, labels=distance_labels, include_lowest=True)
                festival_bands = frame.loc[frame['is_festival'].eq(1)].groupby('Distance band', observed=False).agg(Orders=(duration, 'size'), **{'Festival avg min': (duration, 'mean')}).reset_index()
                st.markdown('### Festival Delivery by Distance')
                st.dataframe(festival_bands, use_container_width=True, hide_index=True)
                st.markdown('### Operating Strategies')
                if delta > 0:
                    st.warning(f'Festival deliveries in this dataset average {delta:.1f} minutes longer. Plan additional kitchen and courier capacity before forecast festival peaks; this is an operational recommendation, not a measured causal effect.')
                else:
                    st.success('The available data does not show a longer average festival duration. Continue monitoring capacity during peak demand.')
        except Exception as exc:
            st.error(str(exc))

    elif page == 'Model Performance':
        st.markdown('## Model Performance & Residual Diagnostics')
        st.caption('Validation metrics are development-only. The legacy sealed-test report is marked invalid and is intentionally excluded.')
        try:
            from src.features.feature_engineering import FEATURE_COLUMNS, add_prediction_features
            from src.models.predict import DeliveryPredictor

            metadata = json.loads(Path('artifacts/models/model_metadata.json').read_text(encoding='utf-8'))
            metrics = metadata.get('validation_metrics', {})
            st.markdown('### Candidate Model Comparison · Chronological Validation')
            selected_name = metadata.get('selected_model', '')
            table_rows = []
            for name, values in metrics.items():
                table_rows.append({'Model': f'{name} ★ selected' if name == selected_name else name.replace('_', ' ').title(), 'Validation MAE (min)': values.get('mae'), 'RMSE (min)': values.get('rmse'), 'R²': values.get('r2'), 'Median AE (min)': values.get('median_absolute_error'), 'Within ±5 min': values.get('within_5_min_pct'), 'Within ±10 min': values.get('within_10_min_pct')})
            if table_rows:
                st.dataframe(pd.DataFrame(table_rows).sort_values('Validation MAE (min)'), use_container_width=True, hide_index=True)
            left, right = st.columns(2)
            left.metric('Selected model', selected_name.replace('_', ' ').title() or 'Unavailable')
            selected_metrics = metrics.get(selected_name, {})
            right.metric('Validation MAE', f"{selected_metrics.get('mae', 0):.2f} min" if selected_metrics else 'Unavailable')
            st.caption(f"Model {metadata.get('model_version', 'unknown')} · Dataset {metadata.get('dataset_version', 'unknown')} · trained {metadata.get('training_timestamp', 'unknown')} · validation only")

            model_frame = cached_dataset('data/processed/orders.csv')
            sample = model_frame.sample(min(1000, len(model_frame)), random_state=42)
            sample = add_prediction_features(sample)
            predictor = DeliveryPredictor()
            pred = predictor.model.predict(sample[FEATURE_COLUMNS])
            diag = pd.DataFrame({'Actual (min)': sample['actual_delivery_time_min'], 'Predicted (min)': pred})
            diag['Residual (min)'] = diag['Actual (min)'] - diag['Predicted (min)']
            chart_left, chart_right = st.columns(2)
            scatter = px.scatter(diag, x='Predicted (min)', y='Actual (min)', opacity=.55, template='plotly_white', title='Actual vs Predicted · Sample from available data')
            max_axis = float(diag[['Actual (min)', 'Predicted (min)']].max().max())
            scatter.add_shape(type='line', x0=0, y0=0, x1=max_axis, y1=max_axis, line={'dash':'dash','color':'#e11d48'})
            chart_left.plotly_chart(scatter, use_container_width=True)
            chart_right.plotly_chart(px.histogram(diag, x='Residual (min)', nbins=28, template='plotly_white', title='Residual Distribution · Actual − Predicted'), use_container_width=True)
            traffic = sample.assign(_abs_error=diag['Residual (min)'].abs()).groupby('traffic_level')['_abs_error'].mean().reset_index(name='MAE (min)')
            weather = sample.assign(_abs_error=diag['Residual (min)'].abs()).groupby('weather_condition')['_abs_error'].mean().reset_index(name='MAE (min)')
            a, b = st.columns(2)
            a.plotly_chart(px.bar(traffic, x='traffic_level', y='MAE (min)', title='Error by Traffic', template='plotly_white'), use_container_width=True)
            b.plotly_chart(px.bar(weather, x='weather_condition', y='MAE (min)', title='Error by Weather', template='plotly_white'), use_container_width=True)
        except Exception as exc:
            st.error(f'Model diagnostics unavailable: {exc}')

    elif page == 'Data Intelligence':
        st.markdown('## Data Intelligence & Dataset Provenance')
        try:
            frame = cached_dataset('data/processed/orders.csv', parse_dates=True)
            try:
                provenance = client.get('/analytics/provenance', timeout=10)
            except Exception:
                source_flags = pd.to_numeric(frame.get('is_synthetic', pd.Series(index=frame.index, dtype='float64')), errors='coerce')
                synthetic_local = int(source_flags.eq(1).sum())
                public_local = int(source_flags.eq(0).sum())
                unknown_local = int(source_flags.isna().sum())
                provenance = {'total_orders': len(frame), 'synthetic_orders': synthetic_local,
                              'public_orders': public_local, 'unknown_source_orders': unknown_local,
                              'data_source': 'processed-csv'}
            total_count = int(provenance.get('total_orders', len(frame)))
            synthetic_count = int(provenance.get('synthetic_orders', 0))
            public_count = int(provenance.get('public_orders', 0))
            unknown_count = int(provenance.get('unknown_source_orders', 0))
            st.caption(f"Source: {provenance.get('data_source', 'local dataset')}. Synthetic, public, and unknown-source counts are reported separately.")
            st.caption(f'Monthly volume, missingness, and city tables below are computed from the bundled CSV ({len(frame):,} rows).')
            a, b, c, d = st.columns(4)
            a.metric('Available historical records', f'{total_count:,}')
            b.metric('Public-source orders', f'{public_count:,}')
            c.metric('Synthetic records', f'{synthetic_count:,}')
            d.metric('Unknown source', f'{unknown_count:,}')
            st.markdown('### Public restaurant records')
            st.caption('These are real public business listings, separate from delivery-order history.')
            public_city = st.text_input('City for public listings', 'Bengaluru', key='data_public_places_city')
            if 'data_public_places' not in st.session_state or st.button('Refresh public records'):
                try:
                    with st.spinner('Loading public restaurant listings...'):
                        city_results = client.get(
                            f"/locations/search?q={requests.utils.quote(f'{public_city}, India')}",
                            timeout=20,
                        ).get('results', [])
                        if not city_results:
                            st.session_state['data_public_places'] = []
                            st.session_state['data_public_places_source'] = 'OpenStreetMap'
                            st.session_state['data_public_places_city_context'] = public_city
                        else:
                            city_result = city_results[0]
                            place_query = (
                                f"/locations/places?latitude={city_result['latitude']}"
                                f"&longitude={city_result['longitude']}&category=restaurant"
                                f"&radius_m=8000&location={requests.utils.quote(city_result.get('label') or public_city)}"
                            )
                            place_result = client.get(place_query, timeout=30)
                            st.session_state['data_public_places'] = place_result.get('places', [])
                            st.session_state['data_public_places_source'] = place_result.get('source', 'OpenStreetMap')
                            st.session_state['data_public_places_city_context'] = public_city
                except Exception as exc:
                    st.error(f'Public restaurant records could not be loaded: {exc}')

            public_places = st.session_state.get('data_public_places', [])
            if st.session_state.get('data_public_places_city_context') == public_city:
                listing_count = len(public_places)
                st.metric(f'Public mapped listings near {public_city}', f'{listing_count:,}')
                if public_places:
                    listing_frame = pd.DataFrame(public_places)
                    display_columns = [column for column in ('name', 'address', 'source', 'osm_id') if column in listing_frame]
                    st.dataframe(
                        listing_frame[display_columns].rename(columns={
                            'name': 'Restaurant', 'address': 'Mapped address',
                            'source': 'Public source', 'osm_id': 'Source record ID',
                        }).head(20),
                        use_container_width=True,
                        hide_index=True,
                    )
                    source = st.session_state.get('data_public_places_source', '')
                    st.caption(f'{source} · Showing up to 20 of the returned listings; coverage varies by area.')
                    if source.startswith('OpenStreetMap'):
                        st.caption('© OpenStreetMap contributors.')
                else:
                    st.info('No public restaurant listings were returned for this search area.')
            else:
                st.caption('Change the city and refresh to load listings for that area.')
            if total_count < 500_000:
                st.warning(f'The active dataset contains {total_count:,} historical records. The public restaurant directory contains current mapped businesses; it does not add public delivery transactions.')
            else:
                st.success(f'The active source contains {total_count:,} historical records, including {synthetic_count:,} synthetic and {public_count:,} public-source records.')
            monthly = frame.set_index('order_timestamp').resample('MS').size().rename('Orders in local CSV').reset_index()
            st.plotly_chart(px.bar(monthly, x='order_timestamp', y='Orders in local CSV', title=f'Monthly Record Volume · Local CSV ({len(frame):,} rows)', template='plotly_white'), use_container_width=True)
            missing = frame.isna().sum().rename('Missing count').to_frame()
            missing['Missing (%)'] = (missing['Missing count'] / max(len(frame), 1) * 100).round(2)
            st.markdown('### Missing Data Summary')
            st.dataframe(missing[missing['Missing count'] > 0].sort_values('Missing count', ascending=False).reset_index(names='Column'), use_container_width=True, hide_index=True)
            by_city = frame.groupby(['state', 'city'], dropna=False).agg(Orders=('order_id', 'count'), **{'Avg duration (min)': ('actual_delivery_time_min', 'mean'), 'Avg distance (km)': ('distance_km', 'mean')}).reset_index().sort_values('Orders', ascending=False)
            st.markdown('### City Coverage')
            st.dataframe(by_city, use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(f'Dataset analytics unavailable: {exc}')

    elif page == 'System Status':
        st.markdown('## System & Integration Status')
        try:
            health = client.get('/health', timeout=8)
            version = client.get('/version', timeout=8)
            status_col, model_col, db_col = st.columns(3)
            status_col.metric('FastAPI backend', str(health.get('status', 'unknown')).title())
            model_col.metric('Model artifact', str(health.get('model', 'unknown')).title())
            db_col.metric('PostgreSQL', str(health.get('database', 'unknown')).title())
            st.json({'application_version': version.get('application_version'), 'git_commit': version.get('git_commit'), 'model_version': version.get('model_version'), 'dataset_version': version.get('dataset_version')})
            st.info('Weather, routing, traffic, and place providers are optional. Their availability depends on network access and configured provider keys.')
        except Exception as exc:
            st.error(f'System status unavailable: {exc}')

    elif page == 'Historical Orders':
        st.markdown('## Historical Orders')
        st.info('Historical records only; this table is paginated and is not a live customer-order feed.')
        try:
            search = st.text_input('Search order or zone')
            per_page = 100
            try:
                count_response = client.get(f'/analytics/orders?limit=1&offset=0&search={requests.utils.quote(search)}', timeout=15)
                total = int(count_response['total_orders'])
                page_count = max(1, (total + per_page - 1) // per_page)
                current_page = st.number_input('Page', min_value=1, max_value=page_count, value=1, step=1)
                payload = client.get(f'/analytics/orders?limit={per_page}&offset={(int(current_page)-1)*per_page}&search={requests.utils.quote(search)}', timeout=20)
                display = pd.DataFrame(payload['orders'])
            except Exception:
                frame = cached_dataset('data/processed/orders.csv', parse_dates=True).sort_values('order_timestamp', ascending=False)
                if search:
                    mask = frame['order_id'].astype(str).str.contains(search, case=False, na=False, regex=False) | frame['city_zone'].astype(str).str.contains(search, case=False, na=False, regex=False)
                    frame = frame.loc[mask]
                total = len(frame)
                page_count = max(1, (total + per_page - 1) // per_page)
                current_page = st.number_input('Page', min_value=1, max_value=page_count, value=1, step=1)
                display = frame.iloc[(int(current_page)-1)*per_page:int(current_page)*per_page].copy()
            st.metric('Matching historical orders', f'{total:,}', f'Page {int(current_page):,} of {page_count:,}')
            if not display.empty:
                display = display.rename(columns={'order_id':'Order','order_timestamp':'Order time','city':'City','city_zone':'Zone','traffic_level':'Traffic','weather_condition':'Weather','rider_id':'Rider','actual_delivery_time_min':'Actual delivery (min)','data_source':'Data source','is_synthetic':'Synthetic'})
                st.dataframe(display, use_container_width=True, hide_index=True)
            else:
                st.info('No historical records match this search.')
        except Exception as exc:
            st.error(f'Orders are currently unavailable: {exc}')
