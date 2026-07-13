"""
MouthShut product review pages for our 5 health insurance companies.

Find pages via: mouthshut.com → Insurance Companies → Health Insurance → company name
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class MouthShutCompany:
    name: str
    product_url: str
    review_slug: str  # used to filter review links on listing pages


MOUTHSHUT_HEALTH_COMPANIES: tuple[MouthShutCompany, ...] = (
    MouthShutCompany(
        "Star Health",
        "https://www.mouthshut.com/product-reviews/star-health-insurance-reviews-925865246",
        "star-health-insurance-review",
    ),
    MouthShutCompany(
        "HDFC ERGO Health",
        "https://www.mouthshut.com/product-reviews/hdfc-ergo-health-insurance-reviews-925865222",
        "hdfc-ergo-health-insurance-review",
    ),
    MouthShutCompany(
        "ICICI Lombard Health",
        "https://www.mouthshut.com/product-reviews/icici-lombard-health-insurance-reviews-925076599",
        "icici-lombard-health-insurance-review",
    ),
    MouthShutCompany(
        "Niva Bupa Health",
        "https://www.mouthshut.com/product-reviews/niva-bupa-health-insurance-reviews-925608449",
        "niva-bupa-health-insurance-review",
    ),
    MouthShutCompany(
        "Care Health Insurance",
        "https://www.mouthshut.com/product-reviews/care-health-insurance-reviews-926058063",
        "care-health-insurance-review",
    ),
)
