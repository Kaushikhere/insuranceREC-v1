"""RegionalScore — aggregated trust metrics per company per region."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ConfidenceLevel

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.region import Region


class RegionalScore(Base):
    __tablename__ = "regional_scores"
    __table_args__ = (
        UniqueConstraint("company_id", "region_id", name="uq_company_region_score"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), index=True
    )
    region_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regions.id"), index=True
    )

    trust_score: Mapped[Decimal] = mapped_column(Numeric(5, 4))
    avg_rating: Mapped[Decimal] = mapped_column(Numeric(3, 2))
    total_reviews: Mapped[int] = mapped_column(Integer, default=0)
    positive_reviews: Mapped[int] = mapped_column(Integer, default=0)
    negative_reviews: Mapped[int] = mapped_column(Integer, default=0)
    confidence_level: Mapped[ConfidenceLevel | None] = mapped_column(
        Enum(ConfidenceLevel, name="confidence_level")
    )
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    company: Mapped["Company"] = relationship(back_populates="regional_scores")
    region: Mapped["Region"] = relationship()
