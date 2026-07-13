"""Region model — geographic area for regional trust scores."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.review import Review


class Region(Base, TimestampMixin):
    __tablename__ = "regions"
    __table_args__ = (
        UniqueConstraint("name", "state", "country", name="uq_region_location"),
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    state: Mapped[str | None] = mapped_column(String(100), index=True)
    country: Mapped[str] = mapped_column(String(100), default="India")
    region_code: Mapped[str | None] = mapped_column(String(10))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    population: Mapped[int | None] = mapped_column(Integer)
    area_sq_km: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    reviews: Mapped[list["Review"]] = relationship(back_populates="region")
    companies_headquartered: Mapped[list["Company"]] = relationship(
        back_populates="headquarters_region"
    )
