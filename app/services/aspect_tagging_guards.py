"""
Explainable guards for canonical aspect keyword tagging.

Applied after raw keyword matches to reduce known false positives from the
50-row diagnostic audit. Does not call any ML models.
"""

from __future__ import annotations

import re

from app.constants.canonical_aspects import (
    APP_PHRASE_KEYWORDS,
    APP_WHOLE_WORD_KEYWORDS,
    ASPECT_KEYWORDS,
    PRICING_PHRASE_KEYWORDS,
    CanonicalAspect,
)

THIRD_PARTY_MARKERS: tuple[str, ...] = (
    "policybazaar",
    "policy bazaar",
    "insurancedekho",
    "insurance dekho",
    "insurance dekho's",
    "insurancedekho's",
    "the portal",
    "online portal",
    "this website",
    "trustworthy website",
    "broker",
    "team policybazaar",
    "comparison tool",
    "comparison between plans",
)

SUPPORT_AGENT_PHRASES: tuple[str, ...] = (
    "sales agent",
    "insurance agent",
    "agent helped",
    "agent was",
    "the agent",
    "an agent",
    "our agent",
    "your agent",
)

CLAIMS_CASHLESS_PHRASES: tuple[str, ...] = (
    "cashless treatment",
    "cashless facility",
    "cashless hospitalization",
    "cashless hospitalisation",
    "cashless claim",
    "approving my cashless",
    "approved my cashless",
    "cashless approval",
    "approval for the cashless",
)

PRICING_CONTEXT_WORDS: tuple[str, ...] = (
    "premium",
    "price",
    "pricing",
    "affordable",
    "expensive",
    "overpriced",
    "cheap",
    "budget",
    "value",
    "cost-effective",
    "low cost",
)

METADATA_PATTERNS: tuple[str, ...] = (
    r"Plan Name:\s*[^.\n]+",
    r"Agent Code:\s*[A-Za-z0-9]+",
)

TRANSPARENCY_KEYWORDS: tuple[str, ...] = ASPECT_KEYWORDS[CanonicalAspect.TRANSPARENCY]


def strip_metadata(text: str) -> str:
    cleaned = text
    for pattern in METADATA_PATTERNS:
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    return " ".join(cleaned.split())


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?\n])\s+", text) if part.strip()]


def _insurer_tokens(company_name: str) -> set[str]:
    tokens = {token.lower() for token in re.findall(r"[A-Za-z]+", company_name) if len(token) > 2}
    lowered = company_name.lower()
    aliases = {
        "hdfc": {"hdfc", "ergo"},
        "icici": {"icici", "lombard"},
        "care": {"care", "religare"},
        "star": {"star"},
        "niva": {"niva", "bupa", "max"},
    }
    for key, values in aliases.items():
        if key in lowered:
            tokens |= values
    return tokens


def _sentence_mentions_insurer(sentence: str, company_name: str) -> bool:
    lowered = sentence.lower()
    return any(token in lowered for token in _insurer_tokens(company_name))


def _sentence_targets_third_party(sentence: str) -> bool:
    lowered = sentence.lower()
    return any(marker in lowered for marker in THIRD_PARTY_MARKERS)


def _support_keywords(text: str) -> list[str]:
    lowered = f" {text.lower()} "
    keywords = (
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
    )
    matched = [keyword for keyword in keywords if keyword in lowered]
    for phrase in SUPPORT_AGENT_PHRASES:
        if phrase in text.lower():
            matched.append(phrase)
    return matched


def _claims_cashless_phrases(text: str) -> list[str]:
    lowered = text.lower()
    return [phrase for phrase in CLAIMS_CASHLESS_PHRASES if phrase in lowered]


def _hospital_network_phrases(text: str) -> list[str]:
    lowered = text.lower()
    matched: list[str] = []
    network_phrases = (
        "network hospital",
        "network hospitals",
        "hospital network",
        "empanelled hospital",
        "empanelled hospitals",
        "impanelled hospital",
        "panel hospital",
        "nearby hospital",
        "list of hospitals",
        "hospitals in the network",
        "finding network hospitals",
        "cashless hospital network",
    )
    for phrase in network_phrases:
        if phrase in lowered:
            matched.append(phrase)
    if re.search(r"\bcashless hospitals?\b", lowered):
        matched.append("cashless hospital")
    if "cashless hospital" in lowered and any(
        marker in lowered for marker in ("portal", "network", "list of hospitals", "panel")
    ):
        if "cashless hospital" not in matched:
            matched.append("cashless hospital")
    return matched


def _claim_rejection_expense_context(window: str) -> bool:
    return (
        any(token in window for token in ("rejection", "rejected", "reject", "claim"))
        and any(token in window for token in ("hospital", "hospitalization", "hospitalisation"))
    )


def _pricing_keywords(text: str) -> list[str]:
    lowered = text.lower()
    matched = [phrase for phrase in PRICING_PHRASE_KEYWORDS if phrase in lowered]

    for word in ("affordable", "expensive", "overpriced", "cheap", "budget"):
        if re.search(rf"\b{word}\b", lowered):
            matched.append(word)

    for word in ("cost", "price"):
        for match in re.finditer(rf"\b{word}\b", lowered):
            window = lowered[max(0, match.start() - 80) : match.end() + 80]
            if _claim_rejection_expense_context(window):
                continue
            if any(ctx in window for ctx in PRICING_CONTEXT_WORDS):
                matched.append(word)
    return sorted(set(matched))


def _transparency_keywords(text: str) -> list[str]:
    lowered = text.lower()
    matched: list[str] = []
    for keyword in TRANSPARENCY_KEYWORDS:
        start = 0
        while True:
            idx = lowered.find(keyword, start)
            if idx < 0:
                break
            before = lowered[max(0, idx - 60) : idx]
            after = lowered[idx : idx + len(keyword) + 80]
            if re.search(rf"\b(not|no|without)\s+{re.escape(keyword)}\b", before + keyword):
                start = idx + len(keyword)
                continue
            if "possibility of" in before and " but " in after:
                start = idx + len(keyword)
                continue
            if keyword in {"fraud", "scam"} and _sentence_targets_third_party(after):
                start = idx + len(keyword)
                continue
            matched.append(keyword)
            start = idx + len(keyword)
    return matched


def _aspect_sentences_with_keywords(text: str, keywords: list[str]) -> list[str]:
    if not keywords:
        return []
    sentences = _sentences(text)
    return [
        sentence
        for sentence in sentences
        if any(keyword in sentence.lower() for keyword in keywords)
    ]


def apply_attribution_filters(text: str, company_name: str, tags: set[CanonicalAspect]) -> set[CanonicalAspect]:
    filtered = set(tags)
    support_keywords = _support_keywords(text)
    support_sentences = _aspect_sentences_with_keywords(text, support_keywords)
    if CanonicalAspect.CUSTOMER_SUPPORT in filtered and support_sentences:
        if all(_sentence_targets_third_party(sentence) for sentence in support_sentences):
            filtered.discard(CanonicalAspect.CUSTOMER_SUPPORT)

    transparency_keywords = _transparency_keywords(text)
    transparency_sentences = _aspect_sentences_with_keywords(text, transparency_keywords)
    if CanonicalAspect.TRANSPARENCY in filtered and transparency_sentences:
        if all(
            _sentence_targets_third_party(sentence)
            and not _sentence_mentions_insurer(sentence, company_name)
            for sentence in transparency_sentences
        ):
            filtered.discard(CanonicalAspect.TRANSPARENCY)

    return filtered


def guarded_keyword_tags(text: str, company_name: str = "") -> dict[CanonicalAspect, list[str]]:
    """Return aspect → matched keyword reasons using guarded rules."""
    cleaned = strip_metadata(text)
    if not cleaned:
        return {}

    reasons: dict[CanonicalAspect, list[str]] = {}
    lowered = f" {cleaned.lower()} "

    for aspect, keywords in ASPECT_KEYWORDS.items():
        if aspect == CanonicalAspect.CUSTOMER_SUPPORT:
            matched = _support_keywords(cleaned)
        elif aspect == CanonicalAspect.TRANSPARENCY:
            matched = _transparency_keywords(cleaned)
        else:
            matched = [kw for kw in keywords if kw in lowered]
        if matched:
            reasons[aspect] = [f"keyword:{keyword}" for keyword in matched]

    hospital_matched = _hospital_network_phrases(cleaned)
    if hospital_matched:
        reasons[CanonicalAspect.HOSPITAL_NETWORK] = [f"keyword:{kw}" for kw in hospital_matched]

    claims_cashless = _claims_cashless_phrases(cleaned)
    if claims_cashless:
        existing = [r.replace("keyword:", "", 1) for r in reasons.get(CanonicalAspect.CLAIMS, [])]
        for phrase in claims_cashless:
            if phrase not in existing:
                existing.append(phrase)
        reasons[CanonicalAspect.CLAIMS] = [f"keyword:{kw}" for kw in existing]

    app_matched: list[str] = []
    for phrase in APP_PHRASE_KEYWORDS:
        if phrase in cleaned.lower():
            app_matched.append(phrase)
    for word in APP_WHOLE_WORD_KEYWORDS:
        if re.search(rf"\b{re.escape(word)}\b", cleaned, flags=re.IGNORECASE):
            app_matched.append(word)
    if app_matched:
        reasons[CanonicalAspect.APP_EXPERIENCE] = [f"keyword:{kw}" for kw in app_matched]

    pricing_matched = _pricing_keywords(cleaned)
    if pricing_matched:
        reasons[CanonicalAspect.PRICING_VALUE] = [f"keyword:{kw}" for kw in pricing_matched]

    tags = {aspect for aspect, matched in reasons.items() if matched}
    if company_name:
        tags = apply_attribution_filters(cleaned, company_name, tags)
        reasons = {aspect: reasons[aspect] for aspect in tags if aspect in reasons}

    return reasons
