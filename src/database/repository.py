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
                   COUNT(*) FILTER (WHERE actual_delivery_time_min > 45) AS delayed_count
            FROM orders
        ''')
        with self.engine.connect() as connection:
            row = connection.execute(query).mappings().first()
        total = int(row['total_orders'] or 0)
        delayed = int(row['delayed_count'] or 0)
        average = float(row['avg_delivery_time'] or 0)
        return {
            'total_orders': total,
            'average_delivery_time': round(average, 2),
            'delayed_order_count': delayed,
            'on_time_delivery_percentage': round((1 - delayed / total) * 100, 2) if total else 0,
        }

    def health(self) -> bool:
        with self.engine.connect() as connection:
            connection.execute(text('SELECT 1'))
        return True
