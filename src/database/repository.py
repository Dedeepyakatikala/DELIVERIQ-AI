from sqlalchemy import text

from src.database.connection import get_engine


class OrderRepository:
    def __init__(self, database_url: str | None = None):
        self.engine = get_engine(database_url)

    def overview(self) -> dict:
        query = text('''
            SELECT COUNT(*) AS total_orders,
                   AVG(actual_delivery_time_min) AS avg_delivery_time,
                   AVG(actual_delivery_time_min) FILTER (WHERE actual_delivery_time_min > 45) AS avg_delayed_time,
                   COUNT(*) FILTER (WHERE actual_delivery_time_min > 45) AS delayed_count,
                   COUNT(*) FILTER (WHERE is_synthetic = 1) AS synthetic_orders,
                   COUNT(*) FILTER (WHERE is_synthetic = 0) AS public_orders,
                   COUNT(*) FILTER (WHERE is_synthetic IS NULL) AS unknown_source_orders
            FROM orders
        ''')
        with self.engine.connect() as connection:
            row = connection.execute(query).mappings().first()
            trend_rows = connection.execute(text('''
                SELECT DATE(order_timestamp) AS date, COUNT(*) AS orders,
                       COUNT(*) FILTER (WHERE actual_delivery_time_min <= 45) AS delivered
                FROM orders
                WHERE order_timestamp >= (
                    SELECT MAX(order_timestamp) - INTERVAL '29 days' FROM orders
                )
                GROUP BY DATE(order_timestamp)
                ORDER BY date
            ''')).mappings().all()
            zone_rows = connection.execute(text('''
                SELECT z.zone_name AS city_zone, AVG(o.actual_delivery_time_min) AS average_delivery_time
                FROM orders o LEFT JOIN city_zones z ON z.city_zone_id = o.city_zone_id
                GROUP BY z.zone_name ORDER BY average_delivery_time DESC
            ''')).mappings().all()
            traffic_rows = connection.execute(text('''
                SELECT traffic_level, AVG(actual_delivery_time_min) AS average_delivery_time
                FROM orders GROUP BY traffic_level ORDER BY average_delivery_time DESC
            ''')).mappings().all()
            weather_rows = connection.execute(text('''
                SELECT weather_condition, AVG(actual_delivery_time_min) AS average_delivery_time
                FROM orders GROUP BY weather_condition ORDER BY average_delivery_time DESC
            ''')).mappings().all()
        total = int(row['total_orders'] or 0)
        delayed = int(row['delayed_count'] or 0)
        average = float(row['avg_delivery_time'] or 0)
        return {
            'total_orders': total,
            'average_delivery_time': round(average, 2),
            'delayed_order_count': delayed,
            'on_time_delivery_percentage': round((1 - delayed / total) * 100, 2) if total else 0,
            'synthetic_orders': int(row['synthetic_orders'] or 0),
            'public_orders': int(row['public_orders'] or 0),
            'unknown_source_orders': int(row['unknown_source_orders'] or 0),
            'trend': [dict(item) for item in trend_rows],
            'delays': {
                'zone': [dict(item) for item in zone_rows],
                'traffic': [dict(item) for item in traffic_rows],
                'weather': [dict(item) for item in weather_rows],
            },
            'data_source': 'postgresql',
        }

    def provenance(self) -> dict:
        query = text('''
            SELECT COUNT(*) AS total_orders,
                   COUNT(*) FILTER (WHERE is_synthetic = 1) AS synthetic_orders,
                   COUNT(*) FILTER (WHERE is_synthetic = 0) AS public_orders,
                   COUNT(*) FILTER (WHERE is_synthetic IS NULL) AS unknown_source_orders
            FROM orders
        ''')
        with self.engine.connect() as connection:
            row = connection.execute(query).mappings().first()
        return {key: int(row[key] or 0) for key in ('total_orders', 'synthetic_orders', 'public_orders', 'unknown_source_orders')}

    def analytics_delays(self) -> dict:
        queries = {
            'zone': text('''
                SELECT z.zone_name AS city_zone, AVG(o.actual_delivery_time_min) AS average_delivery_time
                FROM orders o LEFT JOIN city_zones z ON z.city_zone_id = o.city_zone_id
                GROUP BY z.zone_name ORDER BY average_delivery_time DESC
            '''),
            'traffic': text('''
                SELECT traffic_level, AVG(actual_delivery_time_min) AS average_delivery_time
                FROM orders GROUP BY traffic_level ORDER BY average_delivery_time DESC
            '''),
            'weather': text('''
                SELECT weather_condition, AVG(actual_delivery_time_min) AS average_delivery_time
                FROM orders GROUP BY weather_condition ORDER BY average_delivery_time DESC
            '''),
        }
        with self.engine.connect() as connection:
            return {
                name: [dict(row) for row in connection.execute(query).mappings().all()]
                for name, query in queries.items()
            }

    def analytics_festival(self) -> dict:
        summary_query = text('''
            SELECT
                AVG(actual_delivery_time_min) FILTER (WHERE is_festival = 0) AS normal_average,
                AVG(actual_delivery_time_min) FILTER (WHERE is_festival = 1) AS festival_average,
                COUNT(*) FILTER (WHERE is_festival = 0) AS normal_count,
                COUNT(*) FILTER (WHERE is_festival = 1) AS festival_count,
                COUNT(*) FILTER (WHERE festival_shift = 1) AS shifted_count
            FROM orders
        ''')
        with self.engine.connect() as connection:
            row = connection.execute(summary_query).mappings().one()
        return {
            'normal_average_delivery_min': round(float(row['normal_average'] or 0), 2),
            'festival_average_delivery_min': round(float(row['festival_average'] or 0), 2),
            'normal_order_count': int(row['normal_count'] or 0),
            'festival_order_count': int(row['festival_count'] or 0),
            'shifted_order_count': int(row['shifted_count'] or 0),
            'difference_min': round(float(row['festival_average'] or 0) - float(row['normal_average'] or 0), 2),
            'data_source': 'postgresql',
        }

    def analytics_live(self) -> dict:
        query = text('''
            SELECT COUNT(*) AS row_count,
                   MAX(order_timestamp) AS last_order_timestamp,
                   COUNT(*) FILTER (WHERE is_synthetic = 1) AS synthetic_count,
                   COUNT(*) FILTER (WHERE is_synthetic = 0) AS public_count,
                   COUNT(*) FILTER (WHERE is_synthetic IS NULL) AS unknown_count
            FROM orders
        ''')
        with self.engine.connect() as connection:
            row = connection.execute(query).mappings().one()
        total = int(row['row_count'] or 0)
        synthetic = int(row['synthetic_count'] or 0)
        return {
            'status': 'available' if total else 'no-data',
            'source': 'postgresql',
            'data_is_synthetic': bool(total and synthetic == total),
            'captured_at': None,
            'last_order_timestamp': row['last_order_timestamp'].isoformat() if row['last_order_timestamp'] else None,
            'database': 'connected',
            'row_count': total,
            'public_order_count': int(row['public_count'] or 0),
            'synthetic_order_count': synthetic,
            'unknown_source_order_count': int(row['unknown_count'] or 0),
        }

    def historical_orders(self, limit: int = 100, offset: int = 0, search: str = '') -> dict:
        where = "WHERE (:search = '' OR o.order_id ILIKE :pattern OR z.city ILIKE :pattern OR z.zone_name ILIKE :pattern)"
        params = {'limit': limit, 'offset': offset, 'search': search, 'pattern': f'%{search}%'}
        with self.engine.connect() as connection:
            total = connection.execute(text(f'''
                SELECT COUNT(*) FROM orders o
                LEFT JOIN city_zones z ON z.city_zone_id = o.city_zone_id
                {where}
            '''), params).scalar_one()
            rows = connection.execute(text(f'''
                SELECT o.order_id, o.order_timestamp, z.city, z.zone_name AS city_zone,
                       o.traffic_level, o.weather_condition, o.rider_id,
                       o.actual_delivery_time_min, o.data_source, o.is_synthetic
                FROM orders o
                LEFT JOIN city_zones z ON z.city_zone_id = o.city_zone_id
                {where}
                ORDER BY o.order_timestamp DESC, o.order_id
                LIMIT :limit OFFSET :offset
            '''), params).mappings().all()
        return {'total_orders': int(total), 'orders': [dict(row) for row in rows]}

    def health(self) -> bool:
        with self.engine.connect() as connection:
            connection.execute(text('SELECT 1'))
        return True
