from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from src.config.settings import settings


@lru_cache(maxsize=8)
def get_engine(database_url: str | None = None) -> Engine:
    url = database_url or settings.database_url
    connect_args = {'connect_timeout': 2} if url.startswith(('postgresql://', 'postgresql+psycopg://')) else {}
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args)
