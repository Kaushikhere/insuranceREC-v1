"""
Collect health insurance experience posts from Reddit (batch / offline only).

Requires Reddit API credentials in .env:
    REDDIT_CLIENT_ID=...
    REDDIT_CLIENT_SECRET=...
    REDDIT_USER_AGENT=insuranceREC/1.0 by YourUsername

Run:
    python scripts/collect_reddit_reviews.py
    python scripts/collect_reddit_reviews.py --company "HDFC ERGO Health"

Output:
    data/raw/reddit_health_reviews.csv
"""

from __future__ import annotations

import csv
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.constants.reddit_sources import REDDIT_HEALTH_SEARCHES

OUTPUT_CSV = ROOT / "data" / "raw" / "reddit_health_reviews.csv"
MAX_POSTS_PER_COMPANY = 20
MAX_COMMENTS = 3
REQUEST_DELAY_SEC = 1.5

INSURER_ALIASES: dict[str, tuple[str, ...]] = {
    "HDFC ERGO Health": ("hdfc", "ergo", "optima secure", "optima restore"),
    "Star Health": ("star health", "star insurance"),
    "ICICI Lombard Health": ("icici lombard", "icici health"),
    "Niva Bupa Health": ("niva bupa", "max bupa", "reassure"),
    "Care Health Insurance": ("care health", "care supreme", "religare"),
}


@dataclass
class ScrapedReview:
    company_name: str
    rating: int
    title: str
    content: str
    reviewed_at: str
    review_url: str
    subreddit: str


def safe_print(text: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding), flush=True)


def load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def reddit_client():
    load_dotenv()
    client_id = os.environ.get("REDDIT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("REDDIT_CLIENT_SECRET", "").strip()
    user_agent = os.environ.get("REDDIT_USER_AGENT", "insuranceREC/1.0").strip()
    if not client_id or not client_secret:
        return None
    try:
        import praw
    except ImportError:
        safe_print("Install: pip install praw")
        return None
    return praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
    )


def mentions_insurer(text: str, company_name: str) -> bool:
    lowered = text.lower()
    return any(alias in lowered for alias in INSURER_ALIASES.get(company_name, ()))


def experience_rating(text: str) -> int:
    lowered = text.lower()
    negative = ("rejected", "denied", "worst", "fraud", "pathetic", "horrible", "scam", "delay")
    positive = ("smooth", "approved", "settled", "happy", "recommend", "good experience", "won")
    neg_hits = sum(1 for word in negative if word in lowered)
    pos_hits = sum(1 for word in positive if word in lowered)
    if neg_hits > pos_hits:
        return 1
    if pos_hits > neg_hits:
        return 5
    return 3


def collect_for_target(reddit, target, seen_urls: set[str]) -> list[ScrapedReview]:
    rows: list[ScrapedReview] = []
    for query in target.queries:
        safe_print(f"  r/{target.subreddit} q={query!r}")
        try:
            for submission in reddit.subreddit(target.subreddit).search(query, limit=15, time_filter="all"):
                post_url = f"https://www.reddit.com{submission.permalink}"
                if post_url in seen_urls:
                    continue

                body_parts = [submission.title.strip()]
                if submission.selftext and len(submission.selftext.strip()) > 20:
                    body_parts.append(submission.selftext.strip())

                submission.comments.replace_more(limit=0)
                comment_count = 0
                for comment in submission.comments:
                    if comment_count >= MAX_COMMENTS:
                        break
                    comment_body = getattr(comment, "body", "") or ""
                    if len(comment_body) < 40:
                        continue
                    if not mentions_insurer(comment_body, target.company_name):
                        continue
                    body_parts.append(comment_body.strip())
                    comment_count += 1

                content = "\n\n".join(body_parts).strip()
                if len(content) < 60:
                    continue
                if not mentions_insurer(content, target.company_name):
                    continue

                seen_urls.add(post_url)
                reviewed_at = ""
                if submission.created_utc:
                    from datetime import UTC, datetime

                    reviewed_at = datetime.fromtimestamp(submission.created_utc, tz=UTC).strftime("%Y-%m-%d")

                rows.append(
                    ScrapedReview(
                        company_name=target.company_name,
                        rating=experience_rating(content),
                        title=submission.title.strip(),
                        content=content[:4000],
                        reviewed_at=reviewed_at,
                        review_url=post_url,
                        subreddit=target.subreddit,
                    )
                )
                if len(rows) >= MAX_POSTS_PER_COMPANY:
                    return rows
        except Exception as exc:
            safe_print(f"    Search failed: {exc}")
        time.sleep(REQUEST_DELAY_SEC)
    return rows


def save_csv(rows: list[ScrapedReview]) -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "company_name",
        "rating",
        "title",
        "content",
        "reviewed_at",
        "review_url",
        "subreddit",
        "source",
    ]
    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "company_name": row.company_name,
                    "rating": row.rating,
                    "title": row.title,
                    "content": row.content,
                    "reviewed_at": row.reviewed_at,
                    "review_url": row.review_url,
                    "subreddit": row.subreddit,
                    "source": "reddit",
                }
            )


def parse_company_filter(argv: list[str]) -> str | None:
    for index, arg in enumerate(argv):
        if arg == "--company" and index + 1 < len(argv):
            return argv[index + 1]
    return None


def collect(company_filter: str | None = None) -> None:
    reddit = reddit_client()
    if reddit is None:
        safe_print(
            "Reddit credentials missing. Add REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, "
            "and REDDIT_USER_AGENT to .env — skipping Reddit collection."
        )
        if not OUTPUT_CSV.exists():
            save_csv([])
        return

    targets = list(REDDIT_HEALTH_SEARCHES)
    if company_filter:
        targets = [target for target in targets if target.company_name == company_filter]
        if not targets:
            safe_print(f"No Reddit targets matched: {company_filter}")
            sys.exit(1)

    all_rows: list[ScrapedReview] = []
    seen_urls: set[str] = set()
    company_counts: dict[str, int] = {}

    for target in targets:
        if company_counts.get(target.company_name, 0) >= MAX_POSTS_PER_COMPANY:
            continue
        safe_print(f"\nCollecting Reddit: {target.company_name}")
        rows = collect_for_target(reddit, target, seen_urls)
        remaining = MAX_POSTS_PER_COMPANY - company_counts.get(target.company_name, 0)
        rows = rows[:remaining]
        company_counts[target.company_name] = company_counts.get(target.company_name, 0) + len(rows)
        all_rows.extend(rows)
        safe_print(f"  Added {len(rows)} (total {company_counts[target.company_name]} for {target.company_name})")

    save_csv(all_rows)
    if not all_rows:
        safe_print(f"\nNo Reddit posts collected. Empty file written to {OUTPUT_CSV}")
        return
    safe_print(f"\nSUCCESS: saved {len(all_rows)} posts to {OUTPUT_CSV}")


if __name__ == "__main__":
    collect(company_filter=parse_company_filter(sys.argv))
