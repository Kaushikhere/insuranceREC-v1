"""
PolicyBazaar health insurance review pages for our 5 companies.

Find pages via: policybazaar.com -> company -> Reviews section
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyBazaarCompany:
    name: str
    reviews_url: str


POLICYBAZAAR_HEALTH_COMPANIES: tuple[PolicyBazaarCompany, ...] = (
    PolicyBazaarCompany(
        "Star Health",
        "https://www.policybazaar.com/star-health-insurance-reviews-881/",
    ),
    PolicyBazaarCompany(
        "HDFC ERGO Health",
        "https://www.policybazaar.com/hdfc-ergo-health-insurance-reviews-857/",
    ),
    PolicyBazaarCompany(
        "ICICI Lombard Health",
        "https://www.policybazaar.com/icici-lombard-health-plans-reviews-1077/",
    ),
    PolicyBazaarCompany(
        "Niva Bupa Health",
        "https://www.policybazaar.com/niva-bupa-health-plans-reviews-478/",
    ),
    PolicyBazaarCompany(
        "Care Health Insurance",
        "https://www.policybazaar.com/care-health-insurance-reviews-1450/",
    ),
)
