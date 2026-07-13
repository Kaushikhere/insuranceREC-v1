import type { PolicyDisplayView, PolicyRecommendationView } from "../types/api";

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

interface Props {
  steps: PipelineStep[];
}

export function ExplainabilityTimeline({ steps }: Props) {
  if (!steps.length) return null;

  return (
    <div className="panel rounded-2xl p-5">
      <h3 className="text-base font-semibold text-[var(--color-ink)]">How we ranked your options</h3>
      <p className="mt-1 text-sm text-[var(--color-muted)]">
        Transparent steps from your profile to the final shortlist.
      </p>
      <ol className="timeline mt-5 space-y-0">
        {steps.map((step, index) => (
          <li key={step.key} className="timeline-step relative flex gap-4 pb-5 last:pb-0">
            {index < steps.length - 1 && <span className="timeline-line" aria-hidden />}
            <span className="timeline-dot mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold">
              {index + 1}
            </span>
            <div className="min-w-0 pt-0.5">
              <p className="text-sm font-medium text-[var(--color-ink)]">{step.label}</p>
              <p className="mt-0.5 text-sm leading-relaxed text-[var(--color-muted)]">{step.detail}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

interface ConfidenceProps {
  confidence: RecommendationConfidence;
  compact?: boolean;
}

export function confidenceTone(level: RecommendationConfidence["level"]) {
  if (level === "HIGH") return "confidence-high";
  if (level === "MEDIUM") return "confidence-medium";
  return "confidence-low";
}

export function RecommendationConfidenceBadge({ confidence, compact = false }: ConfidenceProps) {
  return (
    <div className={`confidence-badge ${confidenceTone(confidence.level)} ${compact ? "compact" : ""}`}>
      <span className="confidence-label">{confidence.label}</span>
      {!compact && <p className="confidence-reason">{confidence.reason}</p>}
    </div>
  );
}

export function CustomerSayPanel({ display, policyName }: { display: PolicyDisplayView; policyName: string }) {
  const praise = display.review_snippets.filter((s) => s.sentiment_label === "Positive");
  const complaints = display.review_snippets.filter((s) => s.sentiment_label === "Negative");

  if (!praise.length && !complaints.length) return null;

  return (
    <div className="customers-say mt-4 rounded-xl border border-[var(--color-border-subtle)] p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
        Customers say — {policyName}
      </p>
      {praise.length > 0 && (
        <div className="mt-3">
          <p className="text-xs font-medium text-brand-700">Appreciated</p>
          <ul className="mt-1 space-y-1 text-sm text-[var(--color-ink)]">
            {praise.slice(0, 2).map((s) => (
              <li key={`${s.aspect}-pos`} className="flex gap-2 before:text-brand-600 before:content-['✓']">
                <span>&ldquo;{s.snippet}&rdquo;</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {complaints.length > 0 && (
        <div className="mt-3">
          <p className="text-xs font-medium text-[var(--color-warn-text)]">Common complaints</p>
          <ul className="mt-1 space-y-1 text-sm text-[var(--color-ink)]">
            {complaints.slice(0, 2).map((s) => (
              <li key={`${s.aspect}-neg`} className="flex gap-2 before:content-['⚠']">
                <span>&ldquo;{s.snippet}&rdquo;</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export function policyOptionsFromRankings(rankings: PolicyRecommendationView[]) {
  return rankings.map((item) => ({
    id: item.policy.policy_id,
    name: item.policy.policy_name,
    insurer: item.policy.insurer,
    rank: item.rank,
  }));
}
