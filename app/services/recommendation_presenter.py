"""
Human-facing presentation for recommendation API responses.

Demo mode hides internal scores (FIT_TIE_BAND, raw experience decimals).
Developer mode preserves technical fields on the base view.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

from app.constants.canonical_aspects import CanonicalAspect
from app.schemas.recommendation import (
    ExperienceDisplayView,
    HeadToHeadView,
    PolicyComparisonView,
    PolicyDisplayView,
    PolicyRecommendationView,
    PolicySummary,
    ReviewSnippetView,
)

from app.constants.sentiment_policy import PRIMARY_ASPECT_SENTIMENTS, processed_path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SNIPPETS_CSV = processed_path(PROJECT_ROOT, PRIMARY_ASPECT_SENTIMENTS)

ROOM_LABELS: dict[str, str] = {
    "ANY_ROOM": "Any room category",
    "ACTUALS": "Room rent at actuals",
    "ACTUALS_NO_SUBLIMIT": "No room-rent limit",
    "SINGLE_PRIVATE": "Single private A/C room",
    "SHARED": "Shared / twin room",
    "CAPPED": "Room rent capped (varies by cover)",
}

# Higher rank = stronger brochure benefit for head-to-head comparisons.
ROOM_RANK: dict[str, int] = {
    "CAPPED": 1,
    "SHARED": 2,
    "SINGLE_PRIVATE": 3,
    "ANY_ROOM": 4,
    "ACTUALS": 5,
    "ACTUALS_NO_SUBLIMIT": 6,
}

RESTORATION_LABELS: dict[str, str] = {
    "UNLIMITED_AUTOMATIC_RECHARGE": "Unlimited automatic recharge",
    "UNLIMITED_RESTORE": "Unlimited restoration per year",
    "UNLIMITED_RESTORE_100PCT": "Unlimited 100% restoration",
    "UNLIMITED_RESET": "Unlimited sum-insured reset",
    "REASSURE_PLUS_UNLIMITED": "Unlimited ReAssure+ restoration",
    "REASSURE_STYLE_RESTORE": "Restore / recharge benefit",
    "AUTOMATIC_RECHARGE": "Automatic recharge when SI exhausted",
    "RESTORE_ONCE_100PCT": "100% restoration once per year",
    "RESTORE_ONCE_OR_ADDON": "Restore benefit (once per year or add-on)",
    "RECHARGE": "Sum-insured recharge",
    "RESTORE_AVAILABLE": "Restoration benefit available",
}

RESTORATION_RANK: dict[str, int] = {
    "RECHARGE": 1,
    "RESTORE_AVAILABLE": 2,
    "RESTORE_ONCE_OR_ADDON": 3,
    "RESTORE_ONCE_100PCT": 4,
    "AUTOMATIC_RECHARGE": 5,
    "REASSURE_STYLE_RESTORE": 6,
    "UNLIMITED_RESET": 7,
    "UNLIMITED_RESTORE": 8,
    "UNLIMITED_RESTORE_100PCT": 9,
    "UNLIMITED_AUTOMATIC_RECHARGE": 10,
    "REASSURE_PLUS_UNLIMITED": 10,
}

EXCLUDED_LABELS: dict[str, str] = {
    "age_out_of_range": "Age not eligible for this plan",
    "insufficient_cover": "Cover amount not available on this plan",
    "over_budget": "Premium above your budget",
    "premium_unknown_strict": "Premium unknown (strict budget mode)",
    "specialized_product": "Specialized product (not in default core shortlist)",
}

TRUST_DISCLAIMER = (
    "This is a comparison helper, not purchase advice. "
    "Rankings use base-plan brochure features across a finite catalog "
    "(~51 policies). Premiums are indicative estimates for a reference profile "
    "(typically age 28, ₹10L), not live quotes. Optional riders are not scored."
)


def humanize_room_rent(code: str) -> str:
    key = code.strip().upper()
    return ROOM_LABELS.get(key, code.replace("_", " ").title())


def humanize_restoration(code: str) -> str:
    key = code.strip().upper()
    return RESTORATION_LABELS.get(key, code.replace("_", " ").title())


def format_cover_inr(amount: int) -> str:
    if amount >= 100_000 and amount % 100_000 == 0:
        lakhs = amount // 100_000
        return f"₹{lakhs}L" if lakhs < 100 else f"₹{amount:,}"
    return f"₹{amount:,}"


def _room_rank(code: str) -> int:
    return ROOM_RANK.get(code.strip().upper(), 0)


def _restoration_rank(code: str) -> int:
    return RESTORATION_RANK.get(code.strip().upper(), 0)


def experience_tone_label(score: float | None) -> str:
    if score is None:
        return "Insufficient data"
    return sentiment_label(score)


def sentiment_label(score: float) -> str:
    if score >= 0.15:
        return "Positive"
    if score <= -0.15:
        return "Negative"
    return "Mixed"


def sentiment_stars(score: float) -> str:
    """Map signed score to 5-star visual (demo only)."""
    # -1..1 -> 1..5 stars
    stars = round((score + 1) / 2 * 4) + 1
    stars = max(1, min(5, stars))
    return "★" * stars + "☆" * (5 - stars)


def policy_fit_label(fit: float) -> str:
    if fit >= 0.9:
        return "Excellent brochure match"
    if fit >= 0.8:
        return "Good brochure match"
    if fit >= 0.7:
        return "Fair brochure match"
    return "Basic brochure match"


def information_quality_label(completeness: float) -> str:
    if completeness >= 0.9:
        return "High"
    if completeness >= 0.6:
        return "Medium"
    return "Limited"


def co_pay_label(pct: int) -> str:
    return "No co-pay" if pct == 0 else f"{pct}% co-pay on claims"


def ped_label(years: int) -> str:
    return f"{years}-year wait for pre-existing diseases"


def humanize_ncb(tier: str) -> str | None:
    normalized = (tier or "UNKNOWN").strip().upper()
    if normalized == "YES":
        return "NCB / cumulative bonus"
    if normalized == "LIMITED":
        return "Limited NCB"
    if normalized == "NO":
        return "No NCB in base plan"
    return None


def humanize_opd(tier: str) -> str | None:
    normalized = (tier or "UNKNOWN").strip().upper()
    if normalized == "ENHANCED":
        return "Enhanced OPD cover"
    if normalized == "BASIC":
        return "OPD cover (basic)"
    if normalized == "NONE":
        return "No OPD in base plan"
    return None


def humanize_wellness(tier: str) -> str | None:
    normalized = (tier or "UNKNOWN").strip().upper()
    if normalized == "ENHANCED":
        return "Enhanced wellness benefits"
    if normalized == "BASIC":
        return "Wellness benefits"
    if normalized == "NONE":
        return "No wellness pack"
    return None


def humanize_daycare(tier: str) -> str | None:
    normalized = (tier or "UNKNOWN").strip().upper()
    if normalized == "YES":
        return "Daycare procedures covered"
    if normalized == "NO":
        return "No daycare cover"
    return None


def humanize_health_checkup(tier: str) -> str | None:
    normalized = (tier or "UNKNOWN").strip().upper()
    if normalized == "YES":
        return "Annual health checkup"
    if normalized == "NO":
        return "No health checkup benefit"
    return None


def humanize_consumables(tier: str) -> str | None:
    normalized = (tier or "UNKNOWN").strip().upper()
    if normalized == "YES":
        return "Consumables covered"
    if normalized == "NO":
        return "No consumables cover in base"
    return None


def humanize_global_cover(tier: str) -> str | None:
    normalized = (tier or "UNKNOWN").strip().upper()
    if normalized == "YES":
        return "Global / travel hospitalisation cover"
    if normalized == "NO":
        return "India-only hospital cover"
    return None


def build_brochure_benefit_labels(policy: PolicySummary) -> list[str]:
    labels: list[str] = []
    for label in (
        humanize_ncb(policy.ncb_available),
        humanize_opd(policy.opd_cover),
        humanize_daycare(policy.daycare_cover),
        humanize_wellness(policy.wellness_benefit),
        humanize_health_checkup(policy.health_checkup),
        humanize_consumables(policy.consumables_cover),
        humanize_global_cover(policy.global_cover),
    ):
        if label and label not in labels:
            labels.append(label)
    return labels


def experience_summary_label(score: float | None) -> str:
    if score is None:
        return "Insufficient review data"
    return experience_tone_label(score)


def _max_evidence_count(experience: list) -> int:
    counts = [e.evidence_count for e in experience if e.evidence_count > 0]
    return max(counts) if counts else 1


def build_experience_displays(
    experience: list,
    *,
    top_aspects: int = 4,
) -> list[ExperienceDisplayView]:
    max_n = _max_evidence_count(experience)
    ranked = sorted(experience, key=lambda e: e.evidence_count, reverse=True)
    out: list[ExperienceDisplayView] = []
    for item in ranked[:top_aspects]:
        bar = min(100.0, (item.evidence_count / max_n) * 100) if max_n else 0
        out.append(
            ExperienceDisplayView(
                aspect=item.aspect,
                aspect_label=item.aspect_label,
                sentiment_label=sentiment_label(item.score),
                stars=sentiment_stars(item.score),
                evidence_count=item.evidence_count,
                bar_percent=round(bar, 1),
                sparse=item.sparse,
                used_in_tiebreak=item.used_in_tiebreak,
            )
        )
    return out


def build_demo_reasons(item: PolicyRecommendationView) -> list[str]:
    p = item.policy
    reasons = [
        f"Meets your {format_cover_inr(item.selected_cover)} cover requirement",
        co_pay_label(p.co_pay_pct),
        humanize_room_rent(p.room_rent_limit),
        humanize_restoration(p.restoration_benefit),
    ]
    reasons.extend(build_brochure_benefit_labels(p))

    claims = next((e for e in item.experience if e.aspect == "claims"), None)
    if claims and claims.evidence_count > 0:
        reasons.append(
            f"{claims.aspect_label} experience: {sentiment_label(claims.score)}"
        )
    elif item.experience_score is not None:
        reasons.append(
            f"Insurer customer experience: {sentiment_label(item.experience_score)} "
            f"(all plans — not specific to {p.policy_name})"
        )
    else:
        reasons.append("Customer reviews too sparse to adjust ranking for this profile")

    return reasons


def build_demo_warnings(warnings: list[str]) -> list[str]:
    """Demo UI shows a single page-level insurer disclaimer — no per-card audit notes."""
    _ = warnings
    return []


@lru_cache(maxsize=1)
def _load_snippet_index() -> dict[tuple[str, str], list[dict[str, str]]]:
    index: dict[tuple[str, str], list[dict[str, str]]] = {}
    if not SNIPPETS_CSV.exists():
        return index
    with SNIPPETS_CSV.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row["company_name"], row["aspect"])
            index.setdefault(key, []).append(row)
    return index


def sample_review_snippets(
    insurer: str,
    *,
    aspects: tuple[str, ...] = ("claims", "customer_support"),
) -> list[ReviewSnippetView]:
    index = _load_snippet_index()
    snippets: list[ReviewSnippetView] = []
    for aspect in aspects:
        rows = index.get((insurer, aspect), [])
        if not rows:
            continue
        pos = next((r for r in rows if float(r["gemini_signed_score"]) > 0.2), None)
        neg = next((r for r in rows if float(r["gemini_signed_score"]) < -0.2), None)
        for row in (pos, neg):
            if row is None:
                continue
            score = float(row["gemini_signed_score"])
            snippets.append(
                ReviewSnippetView(
                    aspect=aspect,
                    aspect_label=row["aspect_label"],
                    sentiment_label=sentiment_label(score),
                    snippet=row["snippet_preview"][:220],
                    source=row["source"],
                )
            )
    return snippets[:4]


def build_policy_display(
    item: PolicyRecommendationView,
    *,
    source_url: str | None = None,
) -> PolicyDisplayView:
    return PolicyDisplayView(
        policy_fit_label=policy_fit_label(item.policy_fit),
        information_quality=information_quality_label(item.completeness),
        room_rent_label=humanize_room_rent(item.policy.room_rent_limit),
        co_pay_label=co_pay_label(item.policy.co_pay_pct),
        ped_label=ped_label(item.policy.ped_waiting_years),
        cover_label=f"Rs.{item.selected_cover:,}",
        experience_summary=experience_summary_label(item.experience_score),
        aspect_highlights=build_experience_displays(item.experience),
        demo_reasons=build_demo_reasons(item),
        demo_warnings=build_demo_warnings(item.warnings),
        brochure_benefits=build_brochure_benefit_labels(item.policy),
        source_url=source_url,
        source_label="Official brochure / policy page",
        review_snippets=sample_review_snippets(item.policy.insurer),
    )


def _compare_feature_line(
    label: str,
    winner_value: str,
    runner_value: str,
    *,
    winner_better: bool | None,
) -> str | None:
    if winner_value == runner_value:
        return f"Similar {label.lower()}"
    if winner_better is True:
        return f"Better {label.lower()} ({winner_value} vs {runner_value})"
    if winner_better is False:
        return f"Lower {label.lower()} ({winner_value} vs {runner_value})"
    return None


def build_head_to_head(
    winner: PolicyRecommendationView,
    runner_up: PolicyRecommendationView,
    *,
    experience_weights: dict[str, float] | None = None,
) -> HeadToHeadView:
    wp = winner.policy
    rp = runner_up.policy
    fit_delta = winner.policy_fit - runner_up.policy_fit
    lines: list[str] = []
    comparison_title = f"Compared with {runner_up.policy.policy_name}"

    if fit_delta > 0.001:
        lines.append(f"Better brochure match (+{fit_delta:.2f} fit score)")
    elif fit_delta < -0.001:
        lines.append(
            f"Lower brochure match ({fit_delta:+.2f}) — rank may reflect customer review tie-break"
        )
    else:
        lines.append("Similar brochure match — order decided by customer reviews")

    co_pay_line = _compare_feature_line(
        "co-pay",
        co_pay_label(wp.co_pay_pct),
        co_pay_label(rp.co_pay_pct),
        winner_better=wp.co_pay_pct < rp.co_pay_pct
        if wp.co_pay_pct != rp.co_pay_pct
        else None,
    )
    if co_pay_line:
        lines.append(co_pay_line)

    if wp.ped_waiting_years != rp.ped_waiting_years:
        if wp.ped_waiting_years < rp.ped_waiting_years:
            lines.append(
                f"Shorter pre-existing disease wait ({ped_label(wp.ped_waiting_years)} vs "
                f"{ped_label(rp.ped_waiting_years)})"
            )
        else:
            lines.append(
                f"Longer pre-existing disease wait ({ped_label(wp.ped_waiting_years)} vs "
                f"{ped_label(rp.ped_waiting_years)})"
            )

    room_w = _room_rank(wp.room_rent_limit)
    room_r = _room_rank(rp.room_rent_limit)
    if room_w > room_r:
        lines.append(
            f"Stronger room-rent benefit ({humanize_room_rent(wp.room_rent_limit)} vs "
            f"{humanize_room_rent(rp.room_rent_limit)})"
        )
    elif room_w < room_r:
        lines.append(
            f"Weaker room-rent benefit ({humanize_room_rent(wp.room_rent_limit)} vs "
            f"{humanize_room_rent(rp.room_rent_limit)})"
        )
    elif wp.room_rent_limit != rp.room_rent_limit:
        lines.append("Similar room-rent tier with different wording")

    rest_w = _restoration_rank(wp.restoration_benefit)
    rest_r = _restoration_rank(rp.restoration_benefit)
    if rest_w > rest_r:
        lines.append(
            f"Stronger restoration ({humanize_restoration(wp.restoration_benefit)} vs "
            f"{humanize_restoration(rp.restoration_benefit)})"
        )
    elif rest_w < rest_r:
        lines.append(
            f"Weaker restoration ({humanize_restoration(wp.restoration_benefit)} vs "
            f"{humanize_restoration(rp.restoration_benefit)})"
        )

    exp_a = {e.aspect: e for e in winner.experience}
    exp_b = {e.aspect: e for e in runner_up.experience}
    weights = experience_weights or {}
    for aspect_key in ("claims", "customer_support", "transparency", "pricing_value"):
        w = weights.get(aspect_key, 1.0)
        a = exp_a.get(aspect_key)
        b = exp_b.get(aspect_key)
        if a and b and wp.insurer != rp.insurer:
            delta = a.score - b.score
            if abs(delta) < 0.05:
                lines.append(f"Similar {a.aspect_label.lower()} sentiment")
            elif delta > 0:
                lines.append(f"Stronger {a.aspect_label.lower()} reviews")
            else:
                lines.append(f"Weaker {a.aspect_label.lower()} reviews")

    if winner.experience_score is not None and runner_up.experience_score is not None:
        exp_delta = winner.experience_score - runner_up.experience_score
        if abs(exp_delta) >= 0.01 and wp.insurer != rp.insurer:
            lines.append(
                f"Overall insurer experience: {sentiment_label(winner.experience_score)} vs "
                f"{sentiment_label(runner_up.experience_score)}"
            )

    if wp.insurer == rp.insurer:
        lines.append(
            "Same insurer reviews — plan order reflects brochure features "
            "(co-pay, room rent, restoration, waiting period)"
        )

    if abs(fit_delta) >= 0.001:
        lines.append(f"Overall: {fit_delta:+.2f} better brochure fit")

    summary = (
        f"{winner.policy.policy_name} ranks above {runner_up.policy.policy_name}"
        + (
            f" with {fit_delta:+.2f} stronger brochure fit"
            if fit_delta > 0.001
            else " on customer review tie-break"
            if fit_delta < -0.001
            else " with similar brochure fit"
        )
    )

    return HeadToHeadView(
        winner_policy_id=winner.policy.policy_id,
        runner_up_policy_id=runner_up.policy.policy_id,
        winner_name=winner.policy.policy_name,
        runner_up_name=runner_up.policy.policy_name,
        comparison_title=comparison_title,
        summary=summary,
        overall_fit_delta=round(fit_delta, 4) if abs(fit_delta) >= 0.0001 else 0.0,
        lines=lines,
    )


def _aspect_experience_label(item: PolicyRecommendationView, aspect_key: str) -> str:
    aspect = next((e for e in item.experience if e.aspect == aspect_key), None)
    if aspect is None or aspect.evidence_count == 0:
        return "Insufficient data"
    label = sentiment_label(aspect.score)
    if aspect.sparse:
        return f"{label} (limited reviews)"
    return f"{label} ({aspect.evidence_count} reviews)"


def build_policy_comparison(
    a: PolicyRecommendationView,
    b: PolicyRecommendationView,
    *,
    source_urls: dict[str, str | None] | None = None,
) -> PolicyComparisonView:
    urls = source_urls or {}
    rows: list[dict[str, str]] = []

    def row(label: str, va: str, vb: str) -> None:
        rows.append({"label": label, "a": va, "b": vb})

    row("Brochure match", policy_fit_label(a.policy_fit), policy_fit_label(b.policy_fit))
    row("Cover slab", f"Rs.{a.selected_cover:,}", f"Rs.{b.selected_cover:,}")
    row("Co-pay", co_pay_label(a.policy.co_pay_pct), co_pay_label(b.policy.co_pay_pct))
    row("PED waiting", ped_label(a.policy.ped_waiting_years), ped_label(b.policy.ped_waiting_years))
    row("Room rent", humanize_room_rent(a.policy.room_rent_limit), humanize_room_rent(b.policy.room_rent_limit))
    row(
        "Restoration",
        humanize_restoration(a.policy.restoration_benefit),
        humanize_restoration(b.policy.restoration_benefit),
    )
    row("Claims experience", _aspect_experience_label(a, "claims"), _aspect_experience_label(b, "claims"))
    row(
        "Customer support",
        _aspect_experience_label(a, "customer_support"),
        _aspect_experience_label(b, "customer_support"),
    )
    row(
        "Overall experience (insurer)",
        experience_summary_label(a.experience_score),
        experience_summary_label(b.experience_score),
    )

    winner_policy_id: str | None = None
    if a.policy_fit > b.policy_fit + 0.001:
        verdict = f"{a.policy.policy_name} has stronger brochure fit for your profile."
        winner_policy_id = a.policy.policy_id
        recommendation_summary = (
            f"Our recommendation: Choose {a.policy.policy_name} — stronger brochure match "
            f"({policy_fit_label(a.policy_fit)} vs {policy_fit_label(b.policy_fit)})."
        )
    elif b.policy_fit > a.policy_fit + 0.001:
        verdict = f"{b.policy.policy_name} has stronger brochure fit for your profile."
        winner_policy_id = b.policy.policy_id
        recommendation_summary = (
            f"Our recommendation: Choose {b.policy.policy_name} — stronger brochure match "
            f"({policy_fit_label(b.policy_fit)} vs {policy_fit_label(a.policy_fit)})."
        )
    elif (a.experience_score or 0) > (b.experience_score or 0) + 0.01:
        verdict = f"{a.policy.policy_name} wins on insurer customer experience (tie-break)."
        winner_policy_id = a.policy.policy_id
        recommendation_summary = (
            f"Our recommendation: Choose {a.policy.policy_name} — similar brochure fit, "
            f"but stronger customer reviews ({experience_summary_label(a.experience_score)})."
        )
    elif (b.experience_score or 0) > (a.experience_score or 0) + 0.01:
        verdict = f"{b.policy.policy_name} wins on insurer customer experience (tie-break)."
        winner_policy_id = b.policy.policy_id
        recommendation_summary = (
            f"Our recommendation: Choose {b.policy.policy_name} — similar brochure fit, "
            f"but stronger customer reviews ({experience_summary_label(b.experience_score)})."
        )
    elif a.equally_suitable and b.equally_suitable:
        verdict = (
            "These policies share the same brochure-fit score for your profile — "
            "choose based on brand preference or get a live quote."
        )
        recommendation_summary = (
            "Our recommendation: Either policy fits your profile equally well — "
            "compare brand preference, premiums, and network before deciding."
        )
    else:
        verdict = "Very close — choose based on brand preference or get a live quote."
        recommendation_summary = (
            "Our recommendation: Both policies are closely matched — "
            "use live quotes and insurer preference to decide."
        )

    return PolicyComparisonView(
        policy_a=a,
        policy_b=b,
        display_a=build_policy_display(a, source_url=urls.get(a.policy.policy_id)),
        display_b=build_policy_display(b, source_url=urls.get(b.policy.policy_id)),
        verdict=verdict,
        recommendation_summary=recommendation_summary,
        winner_policy_id=winner_policy_id,
        rows=rows,
    )


def humanize_profile_warnings(warnings: list[str]) -> list[str]:
    """Demo UI omits corpus-level sparse-evidence warnings."""
    _ = warnings
    return []


def humanize_excluded_reason(code: str) -> str:
    return EXCLUDED_LABELS.get(code, code.replace("_", " "))
