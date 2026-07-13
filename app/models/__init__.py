"""
Import all models here so Alembic can discover every table.

Alembic needs to see every model class before generating migrations.
"""

from app.models.company import Company
from app.models.region import Region
from app.models.regional_score import RegionalScore
from app.models.review import Review
from app.models.user import User

__all__ = ["User", "Region", "Company", "Review", "RegionalScore"]
