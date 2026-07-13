"""
Pydantic schemas for Region API.

Why two models?
- RegionCreate = what the CLIENT sends (input)
- RegionRead   = what the API returns (output, includes id + timestamps)

The DB model (app/models/region.py) is separate — that's the table.
These schemas are the API contract.
"""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class RegionCreate(BaseModel):
    """Data required to create a region."""

    name: str = Field(..., min_length=1, max_length=255, examples=["Mumbai"])
    state: str | None = Field(None, max_length=100, examples=["Maharashtra"])
    country: str = Field(default="India", max_length=100)
    region_code: str | None = Field(None, max_length=10, examples=["MH"])


class RegionRead(BaseModel):
    """Data returned after creating or fetching a region."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    state: str | None
    country: str
    region_code: str | None
    created_at: datetime
