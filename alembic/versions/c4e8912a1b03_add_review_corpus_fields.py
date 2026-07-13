"""add review corpus fields

Revision ID: c4e8912a1b03
Revises: b3a554dd2633
Create Date: 2026-07-06 16:52:00.000000

Adds nlp_ready flag and source_review_id for deduplicated multi-source imports.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c4e8912a1b03"
down_revision: Union[str, None] = "b3a554dd2633"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "reviews",
        sa.Column("source_review_id", sa.String(length=512), nullable=True),
    )
    op.add_column(
        "reviews",
        sa.Column("nlp_ready", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_reviews_source_review_id", "reviews", ["source_review_id"])
    op.create_index("ix_reviews_nlp_ready", "reviews", ["nlp_ready"])
    op.create_index(
        "uq_reviews_source_external_id",
        "reviews",
        ["source", "source_review_id"],
        unique=True,
        postgresql_where=sa.text("source_review_id IS NOT NULL"),
    )
    op.alter_column("reviews", "nlp_ready", server_default=None)


def downgrade() -> None:
    op.drop_index("uq_reviews_source_external_id", table_name="reviews")
    op.drop_index("ix_reviews_nlp_ready", table_name="reviews")
    op.drop_index("ix_reviews_source_review_id", table_name="reviews")
    op.drop_column("reviews", "nlp_ready")
    op.drop_column("reviews", "source_review_id")
