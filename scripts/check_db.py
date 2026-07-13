"""Test database connection."""

from sqlalchemy import create_engine, text

from app.core.config import settings

engine = create_engine(settings.database_url)
with engine.connect() as conn:
    conn.execute(text("SELECT 1"))
print("SUCCESS: Database is reachable!")
