"""
LLM-based aspect sentiment (Gemini preferred).

STATUS: PRIMARY sentiment layer for this project.
Chosen after clean v3 RoBERTa↔Gemini disagreement audit (context-sensitive).
Human-ground-truth accuracy is NOT established — claim carefully.

RoBERTa remains available as baseline only (app.services.roberta_sentiment).

On free-tier 429 quota exhaustion, requests failover across GEMINI_FALLBACK_MODELS
so a full corpus run can finish across multiple model quotas.
"""

from __future__ import annotations

import json
import re
import threading
from dataclasses import dataclass
from functools import lru_cache

from app.core.config import settings
from app.models.enums import SentimentLabel
from app.services.roberta_sentiment import RobertaResult

VALID_LABELS = frozenset({"positive", "negative", "neutral"})

# Prefer still-open quotas first; drop retired model IDs (404 for new API keys).
GEMINI_FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-flash-latest",
    "gemini-3-flash-preview",
    "gemini-3.5-flash",
    "gemini-2.0-flash",
    "gemini-3.1-flash-lite",
)

_gemini_lock = threading.Lock()
_active_gemini_model: str | None = None
_exhausted_gemini_models: set[str] = set()


@dataclass(frozen=True)
class LlmSentimentResult:
    label: SentimentLabel
    intensity: float
    confidence: float
    signed_sentiment: float
    raw_label: str
    reason: str
    model: str
    provider: str

    @property
    def score(self) -> float:
        """Ranking magnitude (intensity). Not classification certainty."""
        return self.intensity


def active_llm_provider() -> str:
    """Return gemini or openai depending on configured API keys."""
    if settings.llm_provider:
        return settings.llm_provider.lower()
    if settings.google_api_key:
        return "gemini"
    if settings.openai_api_key:
        return "openai"
    return ""


def active_llm_model() -> str:
    provider = active_llm_provider()
    if provider == "gemini":
        return _current_gemini_model_name()
    if provider == "openai":
        return settings.openai_model
    return ""


def _map_label(raw: str) -> SentimentLabel:
    normalized = raw.strip().lower()
    if normalized in {"pos", "positive"}:
        return SentimentLabel.POSITIVE
    if normalized in {"neg", "negative"}:
        return SentimentLabel.NEGATIVE
    return SentimentLabel.NEUTRAL


def _parse_json_payload(content: str) -> dict:
    text = (content or "").strip()
    if not text:
        raise ValueError("Empty LLM response")

    decoder = json.JSONDecoder()

    def _try_load(candidate: str) -> dict | None:
        candidate = candidate.strip()
        if not candidate:
            return None
        try:
            payload, _end = decoder.raw_decode(candidate)
            if isinstance(payload, dict):
                return payload
        except json.JSONDecodeError:
            pass
        # Truncated JSON from Flash models: close open braces/quotes if needed.
        repaired = candidate
        if repaired.count('"') % 2 == 1:
            repaired += '"'
        open_braces = repaired.count("{") - repaired.count("}")
        if open_braces > 0:
            repaired += "}" * open_braces
        try:
            payload = json.loads(repaired)
            if isinstance(payload, dict):
                return payload
        except json.JSONDecodeError:
            return None
        return None

    for starter in ("{",):
        idx = text.find(starter)
        if idx < 0:
            continue
        loaded = _try_load(text[idx:])
        if loaded is not None:
            return loaded

    match = re.search(r"\{.*", text, flags=re.DOTALL)
    if match:
        loaded = _try_load(match.group(0))
        if loaded is not None:
            return loaded

    raise ValueError(f"Could not parse JSON from LLM response: {text[:200]}")


def _build_prompt(*, snippet: str, aspect_label: str, company_name: str) -> str:
    return (
        "Classify sentiment in this health insurance review snippet for ONE aspect only.\n"
        "Return strict JSON with exactly these keys:\n"
        '  sentiment: "positive" | "negative" | "neutral"\n'
        "  intensity: number from 0.0 to 1.0\n"
        "  confidence: number from 0.0 to 1.0\n"
        "  reason: short phrase (max 20 words)\n\n"
        "Definitions:\n"
        "- sentiment: polarity toward the INSURER on the given aspect "
        "(not PolicyBazaar/portal).\n"
        "- intensity: how STRONGLY positive or negative the expressed sentiment is "
        "in the text. Mild praise/complaint -> low intensity (e.g. 0.2-0.4). "
        "Strong praise/complaint -> high intensity (e.g. 0.7-1.0). "
        "Neutral or no clear insurer sentiment -> intensity 0.0.\n"
        "- confidence: how CERTAIN you are that the sentiment label is correct. "
        "Do NOT use confidence as a proxy for intensity.\n\n"
        "Rules:\n"
        '- If sentiment is "neutral", intensity MUST be 0.0.\n'
        "- intensity measures emotional strength in the snippet, not your certainty.\n"
        "- Judge sentiment toward the TARGET INSURER named below, not PolicyBazaar, "
        "agents, or other third parties, unless the insurer is clearly praised or criticized.\n"
        "- If the snippet mainly praises/criticizes PolicyBazaar or a portal rather than "
        "the insurer, use neutral for insurer sentiment unless the insurer is clearly "
        "mentioned.\n"
        "- Purely factual statements that only describe coverage, availability, features, "
        "prices, network size, or policy terms without expressed approval, satisfaction, "
        "criticism, or dissatisfaction must be classified as neutral with intensity 0.0. "
        "Do not infer positive sentiment merely from the presence or availability of a "
        "feature.\n\n"
        "Examples (illustrative only):\n"
        '- "Service was slightly disappointing." -> negative, intensity ~0.3, confidence may be high\n'
        '- "Claim was rejected without reason, worst experience ever." -> negative, intensity ~0.9\n'
        '- "Customer service is available 24x7." -> positive or neutral depending on tone; '
        "mild if positive\n\n"
        f"Insurer: {company_name}\n"
        f"Aspect: {aspect_label}\n"
        f"Snippet:\n{snippet[:3000]}\n"
    )


def compute_signed_sentiment(label: SentimentLabel, intensity: float) -> float:
    """Ranking score: sign(label) × intensity. Confidence is never used."""
    clamped = max(0.0, min(1.0, intensity))
    if label == SentimentLabel.POSITIVE:
        return clamped
    if label == SentimentLabel.NEGATIVE:
        return -clamped
    return 0.0


def _result_from_payload(payload: dict, *, model: str, provider: str) -> LlmSentimentResult:
    raw_label = str(payload.get("sentiment", "neutral")).lower()
    if raw_label not in VALID_LABELS:
        raw_label = "neutral"
    label = _map_label(raw_label)
    intensity = float(payload.get("intensity", 0.0))
    confidence = float(payload.get("confidence", 0.0))
    intensity = max(0.0, min(1.0, intensity))
    confidence = max(0.0, min(1.0, confidence))
    if label == SentimentLabel.NEUTRAL:
        intensity = 0.0
    reason = str(payload.get("reason", "")).strip()
    signed = compute_signed_sentiment(label, intensity)
    return LlmSentimentResult(
        label=label,
        intensity=intensity,
        confidence=confidence,
        signed_sentiment=signed,
        raw_label=raw_label,
        reason=reason,
        model=model,
        provider=provider,
    )


GEMINI_MODEL_ALIASES: dict[str, str] = {
    "gemini 3.1 flash lite": "gemini-3.1-flash-lite",
    "gemini 2.0 flash": "gemini-2.0-flash",
    "gemini 2.0 flash lite": "gemini-2.0-flash-lite",
    "gemini 2.5 flash": "gemini-2.5-flash",
    "gemini flash latest": "gemini-flash-latest",
    "gemini flash lite latest": "gemini-flash-lite-latest",
}


def normalize_gemini_model(model_name: str) -> str:
    cleaned = (model_name or "").strip()
    if not cleaned:
        return settings.gemini_model
    if cleaned.startswith("models/"):
        cleaned = cleaned.removeprefix("models/")
    alias = GEMINI_MODEL_ALIASES.get(cleaned.lower())
    if alias:
        return alias
    if " " in cleaned:
        raise ValueError(
            f"Invalid GEMINI_MODEL '{model_name}'. Use an API model id like "
            "gemini-3.1-flash-lite, not the AI Studio display name."
        )
    return cleaned


def _gemini_model_chain() -> list[str]:
    primary = normalize_gemini_model(settings.gemini_model)
    if settings.gemini_no_failover:
        return [primary]
    ordered: list[str] = []
    for name in (primary, *GEMINI_FALLBACK_MODELS):
        cleaned = normalize_gemini_model(name)
        if cleaned not in ordered:
            ordered.append(cleaned)
    return ordered


def _current_gemini_model_name() -> str:
    with _gemini_lock:
        if _active_gemini_model:
            return _active_gemini_model
        for name in _gemini_model_chain():
            if name not in _exhausted_gemini_models:
                return name
        return normalize_gemini_model(settings.gemini_model)


def _mark_gemini_exhausted(model_name: str) -> str | None:
    """Mark model exhausted; return next candidate or None."""
    with _gemini_lock:
        global _active_gemini_model
        _exhausted_gemini_models.add(model_name)
        _active_gemini_model = None
        for name in _gemini_model_chain():
            if name not in _exhausted_gemini_models:
                _active_gemini_model = name
                return name
        return None


def _make_gemini_client(model_name: str):
    if not settings.google_api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is not set. Add your Google AI Studio key to .env."
        )
    import google.generativeai as genai

    genai.configure(api_key=settings.google_api_key)
    return genai.GenerativeModel(
        model_name=model_name,
        generation_config={
            "temperature": 0,
            "response_mime_type": "application/json",
        },
    )


@lru_cache(maxsize=1)
def _openai_client():
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Add it to .env.")
    from openai import OpenAI

    return OpenAI(api_key=settings.openai_api_key)


def _call_gemini(prompt: str) -> tuple[str, str]:
    """Return (response_text, model_name). Optional failover across models on daily 429."""
    global _active_gemini_model
    import time

    from google.api_core import exceptions as google_exceptions

    no_failover = settings.gemini_no_failover

    while True:
        model_name = _current_gemini_model_name()
        client = _make_gemini_client(model_name)
        for attempt in range(1, 4):
            try:
                response = client.generate_content(prompt)
                with _gemini_lock:
                    _active_gemini_model = model_name
                return response.text or "", model_name
            except google_exceptions.ResourceExhausted as exc:
                message = str(exc)
                is_daily = (
                    "GenerateRequestsPerDayPerProjectPerModel" in message
                    or "perday" in message.lower()
                    or "requests per day" in message.lower()
                )
                if no_failover and (is_daily or attempt >= 3):
                    raise RuntimeError(
                        f"Gemini quota exhausted for {model_name}. "
                        "GEMINI_NO_FAILOVER=true — stopping (not switching models). "
                        "Wait for daily reset or enable billing, then --resume."
                    ) from exc
                if is_daily or attempt >= 3:
                    nxt = _mark_gemini_exhausted(model_name)
                    print(f"    quota hit on {model_name}; switching to {nxt or 'NONE'}")
                    if not nxt:
                        raise
                    break
                delay = min(60.0, 5.0 * attempt)
                if "retry in" in message.lower():
                    match = re.search(r"retry in ([0-9.]+)s", message, flags=re.IGNORECASE)
                    if match:
                        delay = float(match.group(1)) + 1.0
                time.sleep(delay)

def _call_openai(prompt: str) -> str:
    response = _openai_client().chat.completions.create(
        model=settings.openai_model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You classify sentiment in health insurance review snippets. "
                    "Return strict JSON only."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content or ""


def analyze_aspect_snippet(
    *,
    snippet: str,
    aspect_label: str,
    company_name: str,
    insurer_context: str = "",
) -> LlmSentimentResult:
    """Classify one aspect snippet with Gemini (preferred) or OpenAI."""
    provider = active_llm_provider()
    if not provider:
        raise RuntimeError(
            "No LLM API key configured. Set GOOGLE_API_KEY or OPENAI_API_KEY in .env."
        )

    snippet = " ".join((snippet or "").split())
    if not snippet:
        return LlmSentimentResult(
            label=SentimentLabel.NEUTRAL,
            intensity=0.0,
            confidence=0.0,
            signed_sentiment=0.0,
            raw_label="empty",
            reason="empty snippet",
            model=active_llm_model(),
            provider=provider,
        )

    prompt = _build_prompt(
        snippet=snippet,
        aspect_label=aspect_label,
        company_name=company_name,
    )

    if provider == "gemini":
        last_error: Exception | None = None
        for _attempt in range(3):
            try:
                content, model = _call_gemini(prompt)
                payload = _parse_json_payload(content)
                return _result_from_payload(payload, model=model, provider=provider)
            except (ValueError, json.JSONDecodeError) as exc:
                last_error = exc
                continue
        raise ValueError(f"Gemini returned unparsable JSON after retries: {last_error}")

    model = settings.openai_model
    content = _call_openai(prompt)
    payload = _parse_json_payload(content)
    return _result_from_payload(payload, model=model, provider=provider)


def to_roberta_result(result: LlmSentimentResult) -> RobertaResult:
    return RobertaResult(
        label=result.label,
        score=result.intensity,
        raw_label=result.raw_label,
    )


def llm_signed_score(result: LlmSentimentResult) -> float:
    """Ranking signed score from intensity only (v2 schema)."""
    return result.signed_sentiment
