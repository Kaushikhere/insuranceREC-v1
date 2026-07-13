"""
Shared enums — stored as PostgreSQL ENUM types.

Using Python enums keeps values consistent in code and in the database.
"""

import enum


class UserRole(str, enum.Enum):
    USER = "user"
    MODERATOR = "moderator"
    ADMIN = "admin"


class InsuranceCategory(str, enum.Enum):
    HEALTH = "health"
    LIFE = "life"
    AUTO = "auto"
    HOME = "home"
    TRAVEL = "travel"
    BUSINESS = "business"


class SentimentLabel(str, enum.Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class ModerationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ConfidenceLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
