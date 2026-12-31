"""Database engine, session factory, and declarative base."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from core.config import get_settings

settings = get_settings()

engine = create_engine(settings.database_url, pool_pre_ping=True)
LocalSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
BASE = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and guarantee cleanup."""
    db = LocalSession()
    try:
        yield db
    finally:
        db.close()
