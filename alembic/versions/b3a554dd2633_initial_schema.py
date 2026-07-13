"""initial_schema

Revision ID: b3a554dd2633
Revises:
Create Date: 2026-06-30 15:17:52.827041

Creates all tables: users, regions, companies, reviews, regional_scores
"""

from typing import Sequence, Union

from alembic import op

from app.core.database import Base
import app.models  # noqa: F401 — register all models with Base.metadata

revision: str = "b3a554dd2633"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all tables from SQLAlchemy models."""
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    """Drop all tables (reverse of upgrade)."""
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
