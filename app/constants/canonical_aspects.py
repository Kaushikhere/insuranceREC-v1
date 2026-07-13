"""
Six canonical aspect buckets for multi-label review organization.

All sources (Play Store, PolicyBazaar, MouthShut) are mapped into these buckets.
"""

from __future__ import annotations

from enum import Enum


class CanonicalAspect(str, Enum):
    CLAIMS = "claims"
    CUSTOMER_SUPPORT = "customer_support"
    TRANSPARENCY = "transparency"
    HOSPITAL_NETWORK = "hospital_network"
    APP_EXPERIENCE = "app_experience"
    PRICING_VALUE = "pricing_value"


CANONICAL_ASPECT_LABELS: dict[CanonicalAspect, str] = {
    CanonicalAspect.CLAIMS: "Claims",
    CanonicalAspect.CUSTOMER_SUPPORT: "Customer Support",
    CanonicalAspect.TRANSPARENCY: "Transparency",
    CanonicalAspect.HOSPITAL_NETWORK: "Hospital Network",
    CanonicalAspect.APP_EXPERIENCE: "App Experience",
    CanonicalAspect.PRICING_VALUE: "Price / Value",
}

# MouthShut structured fields → canonical bucket.
# premium is tracked separately as structured evidence, not text-based Price/Value.
MOUTHSHUT_FIELD_MAP: dict[str, CanonicalAspect] = {
    "claims_settlement": CanonicalAspect.CLAIMS,
    "customer_service": CanonicalAspect.CUSTOMER_SUPPORT,
    "staff_attitude": CanonicalAspect.CUSTOMER_SUPPORT,
}

MOUTHSHUT_PREMIUM_FIELD = "premium"

# Substring keyword lists (validated strong: Claims, Support; Transparency kept as-is).
ASPECT_KEYWORDS: dict[CanonicalAspect, tuple[str, ...]] = {
    CanonicalAspect.CLAIMS: (
        "claim",
        "settlement",
        "cashless",
        "reimbursement",
        "approved",
        "rejected",
        "rejection",
        "denied",
        "intimation",
    ),
    CanonicalAspect.CUSTOMER_SUPPORT: (
        "customer service",
        "customer care",
        "support",
        "helpline",
        "call center",
        "response",
        "staff",
        "advisor",
        "executive",
        "customer support",
    ),
    CanonicalAspect.TRANSPARENCY: (
        "fraud",
        "cheat",
        "scam",
        "misleading",
        "hidden",
        "dishonest",
        "deceptive",
        "false promise",
        "without reason",
        "looted",
        "cheating",
    ),
}

# Hospital: phrase-only — must indicate network/access, not mere admission/treatment.
HOSPITAL_PHRASE_KEYWORDS: tuple[str, ...] = (
    "network hospital",
    "network hospitals",
    "hospital network",
    "cashless hospital",
    "empanelled hospital",
    "empanelled hospitals",
    "impanelled hospital",
    "panel hospital",
    "nearby hospital",
    "list of hospitals",
    "hospitals in the network",
)

# App: whole-word singles + explicit phrases; no bare "online".
APP_WHOLE_WORD_KEYWORDS: tuple[str, ...] = (
    "app",
    "crash",
    "hang",
    "login",
    "password",
    "otp",
    "bug",
    "portal",
)

APP_PHRASE_KEYWORDS: tuple[str, ...] = (
    "mobile app",
    "insurance app",
    "the app",
    "app crash",
    "app login",
    "user interface",
)

# Price/Value: text evidence only — no bare "premium"; require price context.
PRICING_WHOLE_WORD_KEYWORDS: tuple[str, ...] = (
    "affordable",
    "expensive",
    "overpriced",
    "cheap",
    "budget",
)

PRICING_PHRASE_KEYWORDS: tuple[str, ...] = (
    "value for money",
    "low cost",
    "high premium",
    "low premium",
    "premium increased",
    "premium increase",
    "increased premium",
    "expensive premium",
    "premium is",
    "premium was",
    "premium are",
    "premium rate",
    "premium price",
    "premium amount",
    "premium too",
    "premium every",
    "pay premium",
    "paid premium",
    "paying premium",
    "premium cost",
    "premium charges",
    "premium hike",
    "hike in premium",
    "renewal premium",
)

ALL_ASPECTS: tuple[CanonicalAspect, ...] = tuple(CanonicalAspect)

STRUCTURED_PREMIUM_LABEL = "Price / Value (MouthShut score)"
