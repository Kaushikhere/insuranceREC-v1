"""InsuranceDekho user-review pages for our 5 health insurers."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InsuranceDekhoCompany:
    name: str
    reviews_url: str


INSURANCEDEKHO_HEALTH_COMPANIES: tuple[InsuranceDekhoCompany, ...] = (
    InsuranceDekhoCompany(
        "Star Health",
        "https://www.insurancedekho.com/health-insurance/star/user-reviews",
    ),
    InsuranceDekhoCompany(
        "HDFC ERGO Health",
        "https://www.insurancedekho.com/health-insurance/hdfc-ergo/user-reviews",
    ),
    InsuranceDekhoCompany(
        "ICICI Lombard Health",
        "https://www.insurancedekho.com/health-insurance/icici-lombard/user-reviews",
    ),
    InsuranceDekhoCompany(
        "Niva Bupa Health",
        "https://www.insurancedekho.com/health-insurance/niva-bupa/user-reviews",
    ),
    InsuranceDekhoCompany(
        "Care Health Insurance",
        "https://www.insurancedekho.com/health-insurance/care-health-insurance/user-reviews",
    ),
)
