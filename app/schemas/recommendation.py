"""
Day 6 — API contract for hybrid policy recommendations.

RecommendRequest  = what the client sends
RecommendResponse = structured output from recommend_policies()
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.constants.canonical_aspects import CANONICAL_ASPECT_LABELS, CanonicalAspect

VALID_ASPECT_KEYS = frozenset(a.value for a in CanonicalAspect)
EXPERIENCE_WEIGHT_MAX = 5.0


class ExperienceWeightsInput(BaseModel):
    """Optional per-aspect weights for insurer experience tie-break."""

    claims: float = Field(default=1.0, ge=0.0, le=EXPERIENCE_WEIGHT_MAX)
    customer_support: float = Field(default=1.0, ge=0.0, le=EXPERIENCE_WEIGHT_MAX)
    transparency: float = Field(default=1.0, ge=0.0, le=EXPERIENCE_WEIGHT_MAX)
    hospital_network: float = Field(default=1.0, ge=0.0, le=EXPERIENCE_WEIGHT_MAX)
    app_experience: float = Field(default=1.0, ge=0.0, le=EXPERIENCE_WEIGHT_MAX)
    pricing_value: float = Field(default=1.0, ge=0.0, le=EXPERIENCE_WEIGHT_MAX)

    def to_canonical_dict(self) -> dict[CanonicalAspect, float]:
        return {
            CanonicalAspect.CLAIMS: self.claims,
            CanonicalAspect.CUSTOMER_SUPPORT: self.customer_support,
            CanonicalAspect.TRANSPARENCY: self.transparency,
            CanonicalAspect.HOSPITAL_NETWORK: self.hospital_network,
            CanonicalAspect.APP_EXPERIENCE: self.app_experience,
            CanonicalAspect.PRICING_VALUE: self.pricing_value,
        }


class RecommendRequest(BaseModel):
    age: int = Field(..., ge=0, le=125, examples=[28])
    cover_wanted: int = Field(..., gt=0, examples=[1_000_000])
    budget_annual: int | None = Field(default=None, ge=0, examples=[30_000])
    budget_strict: bool = False
    persona_name: str = Field(default="custom", max_length=64)
    top_n: int = Field(default=3, ge=1, le=15)
    experience_weights: ExperienceWeightsInput | None = None
    presentation_mode: Literal["demo", "developer"] = "demo"

    @field_validator("cover_wanted")
    @classmethod
    def cover_must_be_reasonable(cls, value: int) -> int:
        if value > 100_000_000:
            raise ValueError("cover_wanted exceeds maximum supported value (10 Cr)")
        return value


class PolicySummary(BaseModel):
    policy_id: str
    policy_name: str
    insurer: str
    co_pay_pct: int
    ped_waiting_years: int
    room_rent_limit: str
    restoration_benefit: str
    source_url: str | None = None
    ncb_available: str = "UNKNOWN"
    opd_cover: str = "UNKNOWN"
    daycare_cover: str = "UNKNOWN"
    wellness_benefit: str = "UNKNOWN"
    health_checkup: str = "UNKNOWN"
    consumables_cover: str = "UNKNOWN"
    global_cover: str = "UNKNOWN"


class FeatureScoreView(BaseModel):
    feature: str
    feature_label: str
    weight: float
    score: float | None
    known: bool


class ExperienceAspectViewModel(BaseModel):
    aspect: str
    aspect_label: str
    score: float
    evidence_count: int
    sparse: bool
    used_in_tiebreak: bool
    corpus_mismatch: bool = False


class ExperienceDisplayView(BaseModel):
    aspect: str
    aspect_label: str
    sentiment_label: str
    stars: str
    evidence_count: int
    bar_percent: float
    sparse: bool
    used_in_tiebreak: bool


class ReviewSnippetView(BaseModel):
    aspect: str
    aspect_label: str
    sentiment_label: str
    snippet: str
    source: str


class PolicyDisplayView(BaseModel):
    policy_fit_label: str
    information_quality: str
    room_rent_label: str
    co_pay_label: str
    ped_label: str
    cover_label: str
    experience_summary: str
    aspect_highlights: list[ExperienceDisplayView]
    demo_reasons: list[str]
    demo_warnings: list[str]
    source_url: str | None
    source_label: str
    review_snippets: list[ReviewSnippetView]
    rank_label: str | None = None
    brochure_benefits: list[str] = Field(default_factory=list)


class HeadToHeadView(BaseModel):
    winner_policy_id: str
    runner_up_policy_id: str
    winner_name: str
    runner_up_name: str
    comparison_title: str
    summary: str
    overall_fit_delta: float | None = None
    lines: list[str]


class PipelineStepView(BaseModel):
    key: str
    label: str
    detail: str
    status: Literal["done", "skipped", "warning"] = "done"


class RecommendationConfidenceView(BaseModel):
    level: Literal["HIGH", "MEDIUM", "LOW"]
    label: str
    reason: str


class PolicyComparisonView(BaseModel):
    policy_a: "PolicyRecommendationView"
    policy_b: "PolicyRecommendationView"
    display_a: PolicyDisplayView
    display_b: PolicyDisplayView
    verdict: str
    recommendation_summary: str
    winner_policy_id: str | None = None
    rows: list[dict[str, str]]


class PolicyRecommendationView(BaseModel):
    rank: int
    policy: PolicySummary
    selected_cover: int
    policy_fit: float
    completeness: float
    budget_status: Literal["WITHIN_BUDGET", "OVER_BUDGET", "UNKNOWN"]
    experience_score: float | None
    experience_scope: str
    experience: list[ExperienceAspectViewModel]
    feature_breakdown: list[FeatureScoreView]
    reasons: list[str]
    warnings: list[str]
    ranking_confidence: Literal["HIGH", "UNCERTAIN"]
    tie_break_applied: bool
    equally_suitable: bool = False
    fit_tier_peer_count: int = 1
    display: PolicyDisplayView | None = None
    lost_because: str | None = None
    lost_because_label: str | None = None
    similar_brochure_to: str | None = None
    is_duplicate_profile: bool = False


class ExcludedPolicyViewModel(BaseModel):
    policy_id: str
    policy_name: str
    insurer: str
    excluded_reason: str
    excluded_reason_label: str | None = None
    budget_status: Literal["WITHIN_BUDGET", "OVER_BUDGET", "UNKNOWN"]


class WhyNotEntryView(BaseModel):
    rank: int
    policy_id: str
    policy_name: str
    insurer: str
    policy_fit: float
    lost_because: str
    lost_because_label: str
    similar_brochure_to: str | None = None
    is_duplicate_profile: bool = False
    in_top: bool = False


class RecommendMeta(BaseModel):
    persona_name: str
    age: int
    cover_wanted: int
    budget_annual: int | None
    budget_strict: bool
    fit_tie_band: float | None = None  # hidden in demo responses
    eligible_count: int
    excluded_count: int
    experience_weights: dict[str, float] | None = None
    presentation_mode: Literal["demo", "developer"] = "demo"
    status_summary: str | None = None
    profile_warnings: list[str] = Field(default_factory=list)
    profile_ranking_confidence: Literal["HIGH", "UNCERTAIN"] = "HIGH"
    empty_guidance: str | None = None
    fit_tie_notice: str | None = None
    equally_suitable_count: int = 0
    explainability_pipeline: list[PipelineStepView] = Field(default_factory=list)
    recommendation_confidence: RecommendationConfidenceView | None = None
    regulator_facts: list["RegulatorFactView"] = Field(default_factory=list)
    regulator_disclaimer: str | None = None
    trust_disclaimer: str | None = None


class RecommendResponse(BaseModel):
    success: bool = True
    meta: RecommendMeta
    head_to_head: HeadToHeadView | None = None
    top: list[PolicyRecommendationView]
    rankings: list[PolicyRecommendationView]
    excluded: list[ExcludedPolicyViewModel]
    why_not: list[WhyNotEntryView] = Field(default_factory=list)


class CompareRequest(BaseModel):
    age: int = Field(..., ge=0, le=125)
    cover_wanted: int = Field(..., gt=0)
    budget_annual: int | None = Field(default=None, ge=0)
    budget_strict: bool = False
    policy_a_id: str
    policy_b_id: str
    experience_weights: ExperienceWeightsInput | None = None
    presentation_mode: Literal["demo", "developer"] = "demo"


class AspectOption(BaseModel):
    key: str
    label: str


class AspectEvidenceOption(BaseModel):
    key: str
    label: str
    min_n: int
    max_n: int
    median_n: float
    sparse_cell_count: int
    globally_sparse: bool
    tiebreak_usable: bool
    evidence_note: str


class RecommendOptionsResponse(BaseModel):
    aspects: list[AspectOption]
    aspect_evidence: list[AspectEvidenceOption]
    cover_options: list[int]
    default_top_n: int
    presentation_modes: list[str] = ["demo", "developer"]
    sparse_max_n: int = 5
    catalog_total: int = 0
    catalog_core: int = 0
    engine_version: str = "v2-phase1"
    regulator_facts: list["RegulatorFactView"] = Field(default_factory=list)
    regulator_disclaimer: str | None = None


class RegulatorFactView(BaseModel):
    project_insurer: str
    irdai_legal_name: str
    insurer_sector: str
    fiscal_year: str
    metric: str
    metric_label: str
    value: float
    unit: str
    display_value: str
    verification_status: str
    source_title: str
    source_url: str


def aspect_options() -> list[AspectOption]:
    return [
        AspectOption(key=aspect.value, label=CANONICAL_ASPECT_LABELS[aspect])
        for aspect in CanonicalAspect
    ]
