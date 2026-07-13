"""Company model — insurance providers being reviewed."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin
from app.models.enums import InsuranceCategory

if TYPE_CHECKING:
    from app.models.region import Region
    from app.models.regional_score import RegionalScore
    from app.models.review import Review


class Company(Base, TimestampMixin):
    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint("name", "category", name="uq_company_name_category"),
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    category: Mapped[InsuranceCategory] = mapped_column(
        Enum(InsuranceCategory, name="insurance_category"), index=True
    )
    website: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    headquarters_region_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regions.id")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    headquarters_region: Mapped["Region | None"] = relationship(
        back_populates="companies_headquartered"
    )
    reviews: Mapped[list["Review"]] = relationship(back_populates="company")
    regional_scores: Mapped[list["RegionalScore"]] = relationship(
        back_populates="company"
    )
