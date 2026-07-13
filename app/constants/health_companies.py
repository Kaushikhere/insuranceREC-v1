"""
The 5 health insurance companies — with Play Store app IDs for live collection.

Use google-play-scraper (not Selenium) to fetch real, current reviews.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class HealthCompany:
    name: str
    play_store_app_id: str
    play_store_keywords: tuple[str, ...]  # for filtering Kaggle CSV if needed


HEALTH_INSURANCE_COMPANIES: tuple[HealthCompany, ...] = (
    HealthCompany(
        "Star Health",
        "com.star.customer_app",
        ("star health", "star customer"),
    ),
    HealthCompany(
        "HDFC ERGO Health",
        "com.hdfcergo.here",
        ("hdfc ergo", "here by hdfc"),
    ),
    HealthCompany(
        "ICICI Lombard Health",
        "icici.lombard.ghi",
        ("icici lombard", "il takecare", "takecare"),
    ),
    HealthCompany(
        "Niva Bupa Health",
        "com.maxbupa.healthapp",
        ("niva bupa", "max bupa"),
    ),
    HealthCompany(
        "Care Health Insurance",
        "com.religare.healthinsurance",
        ("care health", "religare"),
    ),
)


def match_company(app_name: str) -> HealthCompany | None:
    app_lower = app_name.lower()
    for company in HEALTH_INSURANCE_COMPANIES:
        if any(keyword in app_lower for keyword in company.play_store_keywords):
            return company
    return None


def get_company_by_app_id(app_id: str) -> HealthCompany | None:
    for company in HEALTH_INSURANCE_COMPANIES:
        if company.play_store_app_id == app_id:
            return company
    return None
