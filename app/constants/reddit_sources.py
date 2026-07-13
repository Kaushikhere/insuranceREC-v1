"""Reddit search targets for batch review collection (offline corpus only)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RedditSearchTarget:
    company_name: str
    subreddit: str
    queries: tuple[str, ...]


REDDIT_HEALTH_SEARCHES: tuple[RedditSearchTarget, ...] = (
    RedditSearchTarget(
        "HDFC ERGO Health",
        "indiahealthinsurance",
        ("hdfc", "HDFC ERGO", "Optima Secure"),
    ),
    RedditSearchTarget(
        "HDFC ERGO Health",
        "InsuranceTroubleIndia",
        ("hdfc", "HDFC ERGO"),
    ),
    RedditSearchTarget(
        "Niva Bupa Health",
        "indiahealthinsurance",
        ("niva bupa", "Niva Bupa", "ReAssure"),
    ),
    RedditSearchTarget(
        "Star Health",
        "indiahealthinsurance",
        ("star health", "Star Health"),
    ),
    RedditSearchTarget(
        "ICICI Lombard Health",
        "indiahealthinsurance",
        ("icici lombard", "ICICI Lombard health"),
    ),
    RedditSearchTarget(
        "Care Health Insurance",
        "indiahealthinsurance",
        ("care health", "Care Supreme"),
    ),
)

REDDIT_SUBREDDITS: tuple[str, ...] = (
    "indiahealthinsurance",
    "InsuranceTroubleIndia",
    "IndiaInvestments",
)
