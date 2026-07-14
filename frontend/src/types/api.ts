export type PresentationMode = "demo" | "developer";

export interface AspectOption {
  key: string;
  label: string;
}

export interface AspectEvidenceOption {
  key: string;
  label: string;
  min_n: number;
  max_n: number;
  median_n: number;
  sparse_cell_count: number;
  globally_sparse: boolean;
  tiebreak_usable: boolean;
  evidence_note: string;
}

export interface RegulatorFactView {
  project_insurer: string;
  irdai_legal_name: string;
  insurer_sector: string;
  fiscal_year: string;
  metric: string;
  metric_label: string;
  value: number;
  unit: string;
  display_value: string;
  verification_status: string;
  source_title: string;
  source_url: string;
}

export interface RecommendOptionsResponse {
  aspects: AspectOption[];
  aspect_evidence: AspectEvidenceOption[];
  cover_options: number[];
  default_top_n: number;
  presentation_modes: string[];
  sparse_max_n: number;
  catalog_total: number;
  catalog_core: number;
  engine_version: string;
  regulator_facts: RegulatorFactView[];
  regulator_disclaimer: string | null;
}

export interface ExperienceWeights {
  claims: number;
  customer_support: number;
  transparency: number;
  hospital_network: number;
  app_experience: number;
  pricing_value: number;
}

export interface RecommendRequest {
  age: number;
  cover_wanted: number;
  budget_annual?: number;
  budget_strict: boolean;
  persona_name: string;
  top_n?: number;
  experience_weights: ExperienceWeights;
  presentation_mode: PresentationMode;
}

export interface PolicySummary {
  policy_id: string;
  policy_name: string;
  insurer: string;
  co_pay_pct: number;
  ped_waiting_years: number;
  room_rent_limit: string;
  restoration_benefit: string;
  source_url: string | null;
  ncb_available?: string;
  opd_cover?: string;
  daycare_cover?: string;
  wellness_benefit?: string;
  health_checkup?: string;
}

export interface ExperienceDisplayView {
  aspect: string;
  aspect_label: string;
  sentiment_label: string;
  stars: string;
  evidence_count: number;
  bar_percent: number;
  sparse: boolean;
  used_in_tiebreak: boolean;
  corpus_mismatch?: boolean;
}

export interface ReviewSnippetView {
  aspect: string;
  aspect_label: string;
  sentiment_label: string;
  snippet: string;
  source: string;
}

export interface PolicyDisplayView {
  policy_fit_label: string;
  information_quality: string;
  room_rent_label: string;
  co_pay_label: string;
  ped_label: string;
  cover_label: string;
  experience_summary: string;
  aspect_highlights: ExperienceDisplayView[];
  demo_reasons: string[];
  demo_warnings: string[];
  source_url: string | null;
  source_label: string;
  review_snippets: ReviewSnippetView[];
  rank_label: string | null;
  brochure_benefits?: string[];
}

export interface FeatureScoreView {
  feature: string;
  feature_label: string;
  weight: number;
  score: number | null;
  known: boolean;
}

export interface PolicyRecommendationView {
  rank: number;
  policy: PolicySummary;
  selected_cover: number;
  policy_fit: number;
  completeness: number;
  budget_status: string;
  experience_score: number | null;
  experience_scope: string;
  experience: unknown[];
  feature_breakdown: FeatureScoreView[];
  reasons: string[];
  warnings: string[];
  ranking_confidence: string;
  tie_break_applied: boolean;
  equally_suitable: boolean;
  fit_tier_peer_count: number;
  display: PolicyDisplayView | null;
  lost_because?: string | null;
  lost_because_label?: string | null;
  similar_brochure_to?: string | null;
  is_duplicate_profile?: boolean;
}

export interface HeadToHeadView {
  winner_policy_id: string;
  runner_up_policy_id: string;
  winner_name: string;
  runner_up_name: string;
  comparison_title: string;
  summary: string;
  overall_fit_delta: number | null;
  lines: string[];
}

export interface ExcludedPolicyViewModel {
  policy_id: string;
  policy_name: string;
  insurer: string;
  excluded_reason: string;
  excluded_reason_label: string | null;
}

export interface WhyNotEntryView {
  rank: number;
  policy_id: string;
  policy_name: string;
  insurer: string;
  policy_fit: number;
  lost_because: string;
  lost_because_label: string;
  similar_brochure_to: string | null;
  is_duplicate_profile: boolean;
  in_top: boolean;
}

export interface RecommendMeta {
  status_summary: string | null;
  eligible_count: number;
  excluded_count: number;
  fit_tie_band: number | null;
  fit_tie_notice: string | null;
  equally_suitable_count: number;
  profile_warnings: string[];
  profile_ranking_confidence: string;
  empty_guidance: string | null;
  explainability_pipeline?: PipelineStep[];
  recommendation_confidence?: RecommendationConfidence | null;
  regulator_facts: RegulatorFactView[];
  regulator_disclaimer: string | null;
  trust_disclaimer?: string | null;
}

export interface PipelineStep {
  key: string;
  label: string;
  detail: string;
  status: "done" | "skipped" | "warning";
}

export interface RecommendationConfidence {
  level: "HIGH" | "MEDIUM" | "LOW";
  label: string;
  reason: string;
}

export interface RecommendResponse {
  success: boolean;
  meta: RecommendMeta;
  head_to_head: HeadToHeadView | null;
  top: PolicyRecommendationView[];
  rankings: PolicyRecommendationView[];
  excluded: ExcludedPolicyViewModel[];
  why_not?: WhyNotEntryView[];
}

export interface PolicyComparisonView {
  verdict: string;
  recommendation_summary: string;
  winner_policy_id: string | null;
  policy_a: PolicyRecommendationView;
  policy_b: PolicyRecommendationView;
  display_a: PolicyDisplayView;
  display_b: PolicyDisplayView;
  rows: { label: string; a: string; b: string }[];
}

export interface CompareRequest extends RecommendRequest {
  policy_a_id: string;
  policy_b_id: string;
}
