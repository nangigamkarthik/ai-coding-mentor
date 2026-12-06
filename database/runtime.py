from functools import lru_cache

from sqlalchemy import create_engine, make_url
from sqlalchemy.orm import sessionmaker

from apps.api.app.core.config import get_settings


@lru_cache
def session_factory():
    url = make_url(get_settings().DATABASE_URL)
    driver = "sqlite" if url.get_backend_name() == "sqlite" else "postgresql+psycopg"
    url = url.set(drivername=driver)
    return sessionmaker(create_engine(url, pool_pre_ping=True), expire_on_commit=False)
