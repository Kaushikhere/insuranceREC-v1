"""
Database connection layer.

Three concepts to understand:
1. Engine  — the connection pool to PostgreSQL
2. Session — one "conversation" with the DB for a request
3. Base    — parent class all table models inherit from
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# echo=True prints SQL to console — helpful while learning
engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,  # reconnect if connection dropped
)

# SessionLocal is a factory — call SessionLocal() to get a new session
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    """All SQLAlchemy models inherit from this."""


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency: opens a DB session per request, closes it after.

    Usage in a route:
        def my_route(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
