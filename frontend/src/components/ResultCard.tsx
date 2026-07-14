import { useMemo, useState } from "react";
import type { ReactNode } from "react";
import { formatInr } from "../lib/format";
import {
  formatReviewSource,
  humanizeRestoration,
  humanizeRoomRent,
  matchQualityLabel,
  sentimentEvidenceLabel,
  warningTone,
} from "../lib/labels";
import type { PolicyRecommendationView, RecommendationConfidence } from "../types/api";
import { IconInfo } from "./icons";
import { RecommendationConfidenceBadge } from "./ExplainabilityTimeline";

interface Props {
  item: PolicyRecommendationView;
  developer: boolean;
  confidence?: RecommendationConfidence | null;
}

function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "green" | "blue" | "neutral" }) {
  const styles =
    tone === "green"
      ? "feature-badge-green"
      : tone === "blue"
        ? "feature-badge-blue"
        : "feature-badge-neutral";
  return <span className={`rounded-full px-3 py-1 text-xs font-medium ${styles}`}>{children}</span>;
}

function MatchBadge({ label }: { label: string }) {
  const tone =
    label === "Excellent Match"
      ? "match-badge-excellent"
      : label === "Good Match"
        ? "match-badge-good"
        : "match-badge-fair";
  return <span className={`rounded-full px-3 py-1 text-xs font-semibold ${tone}`}>{label}</span>;
}

function cardStyle(rank: number) {
  if (rank === 1) return "result-card-top";
  if (rank === 2) return "result-card-second";
  return "result-card-third";
}

function sentimentBarClass(sentiment: string) {
  if (sentiment === "Positive") return "bg-brand-500";
  if (sentiment === "Negative") return "bg-slate-400";
  return "bg-amber-400";
}

function sentimentTextClass(sentiment: string) {
  if (sentiment === "Positive") return "text-brand-700";
  if (sentiment === "Negative") return "text-[var(--color-muted)]";
  return "text-[var(--color-warn-text)]";
}

const SNIPPET_PREVIEW_CHARS = 160;

function ReviewQuote({
  aspectLabel,
  sentiment,
  source,
  snippet,
}: {
  aspectLabel: string;
  sentiment: string;
  source: string;
  snippet: string;
}) {
  const [expanded, setExpanded] = useState(false);
  const needsTruncate = snippet.length > SNIPPET_PREVIEW_CHARS;
  const preview = needsTruncate && !expanded ? `${snippet.slice(0, SNIPPET_PREVIEW_CHARS).trim()}…` : snippet;

  return (
    <blockquote
      className={`rounded-xl px-4 py-3 ${
        sentiment === "Positive"
          ? "quote-positive"
          : sentiment === "Negative"
            ? "quote-negative"
            : "quote-mixed"
      }`}
    >
      <p className="text-xs text-[var(--color-muted)]">
        {aspectLabel} · {sentiment} · {formatReviewSource(source)}
      </p>
      <p className={`mt-2 text-sm leading-relaxed text-[var(--color-ink)] ${!expanded ? "line-clamp-3" : ""}`}>
        &ldquo;{preview}&rdquo;
      </p>
      {needsTruncate && (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="mt-2 text-xs font-medium text-brand-600 hover:text-brand-700"
        >
          {expanded ? "Show less" : "Read more"}
        </button>
      )}
    </blockquote>
  );
}

export function ResultCard({ item, developer, confidence }: Props) {
  const d = item.display;
  const matchLabel = matchQualityLabel(item.policy_fit, d?.policy_fit_label);

  const featureBadges = useMemo(() => {
    if (!d) return [];
    const brochure = d.brochure_benefits ?? [];
    return [
      { label: d.co_pay_label, tone: "green" as const },
      { label: formatInr(item.selected_cover) + " cover", tone: "blue" as const },
      { label: humanizeRestoration(item.policy.restoration_benefit), tone: "neutral" as const },
      ...brochure.slice(0, 3).map((label) => ({ label, tone: "neutral" as const })),
    ];
  }, [d, item.policy.restoration_benefit, item.selected_cover]);

  const reviewSnippets = useMemo(() => {
    if (!d) return [];
    const positive = d.review_snippets.find((s) => s.sentiment_label === "Positive");
    const negative = d.review_snippets.find((s) => s.sentiment_label === "Negative");
    return [positive, negative].filter(Boolean) as typeof d.review_snippets;
  }, [d]);

  const reasons = developer ? item.reasons : d?.demo_reasons ?? [];
  const warnings = developer ? item.warnings : d?.demo_warnings ?? [];

  return (
    <article className={`result-card rounded-2xl p-6 ${cardStyle(item.rank)}`}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-xl font-semibold tracking-tight text-[var(--color-ink)]">
            <span className="text-[var(--color-muted)]">#{item.rank}</span> {item.policy.policy_name}
          </h3>
          <p className="mt-1 text-sm text-[var(--color-muted)]">{item.policy.insurer}</p>
          {item.is_duplicate_profile && item.similar_brochure_to && (
            <p className="mt-2 text-xs text-[var(--color-muted)]">
              Similar brochure profile to {item.similar_brochure_to}
            </p>
          )}
          {!developer && item.rank > 1 && item.lost_because_label && (
            <p className="mt-2 text-xs leading-relaxed text-[var(--color-muted)]">
              {item.lost_because_label}
            </p>
          )}
          {developer && item.rank > 1 && item.lost_because && (
            <p className="mt-2 text-xs leading-relaxed text-[var(--color-muted)]">
              lost_because: {item.lost_because}
            </p>
          )}
        </div>
        {!developer && <MatchBadge label={matchLabel} />}
      </div>

      {!developer && item.rank === 1 && confidence && (
        <div className="mt-3">
          <RecommendationConfidenceBadge confidence={confidence} />
        </div>
      )}

      {developer ? (
        <div className="mt-4 flex flex-wrap gap-2">
          <Badge tone="green">policy_fit {item.policy_fit.toFixed(2)}</Badge>
          <Badge>completeness {Math.round(item.completeness * 100)}%</Badge>
          {item.experience_score != null && (
            <Badge>experience_score {item.experience_score.toFixed(3)}</Badge>
          )}
          <Badge>{humanizeRoomRent(item.policy.room_rent_limit)}</Badge>
        </div>
      ) : (
        <div className="mt-4 flex flex-wrap gap-2">
          {featureBadges.map((badge) => (
            <Badge key={badge.label} tone={badge.tone}>
              {badge.label}
            </Badge>
          ))}
        </div>
      )}

      <h4 className="section-label mt-6">
        {developer ? "Why this plan (technical)" : "Why we recommend it"}
      </h4>
      <ul className={`mt-3 space-y-2 text-sm leading-relaxed ${developer ? "list-disc pl-5" : ""}`}>
        {reasons.map((r) => (
          <li
            key={r}
            className={
              developer ? "" : "flex gap-2 before:font-semibold before:text-brand-600 before:content-['✓']"
            }
          >
            {r}
          </li>
        ))}
      </ul>

      {!developer && d && (
        <>
          <div className="mt-8">
            <div className="flex items-start gap-2">
              <h4 className="section-label">Customer Experience</h4>
              <span
                className="mt-0.5 text-[var(--color-muted)]"
                title="Reviews describe the insurer, not a specific policy."
              >
                <IconInfo className="h-4 w-4" />
              </span>
            </div>
            <p className="mt-1 text-sm text-[var(--color-muted)]">
              Based on insurer-level customer reviews
            </p>
            <div className="mt-4 space-y-4">
              {d.aspect_highlights.map((h) => (
                <div key={h.aspect}>
                  <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 text-sm">
                    <span className="font-medium text-[var(--color-ink)]">{h.aspect_label}</span>
                    <span className={`font-medium ${sentimentTextClass(h.sentiment_label)}`}>
                      {sentimentEvidenceLabel(h.sentiment_label, h.sparse)}
                    </span>
                  </div>
                  <div className="progress-track h-2 overflow-hidden rounded-full">
                    <div
                      className={`h-full rounded-full transition-all ${sentimentBarClass(h.sentiment_label)}`}
                      style={{ width: `${h.bar_percent}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {reviewSnippets.length > 0 && (
            <div className="mt-8">
              <h4 className="section-label">Customer quotes</h4>
              <div className="mt-3 space-y-3">
                {reviewSnippets.map((s, i) => (
                  <ReviewQuote
                    key={`${s.aspect}-${i}`}
                    aspectLabel={s.aspect_label}
                    sentiment={s.sentiment_label}
                    source={s.source}
                    snippet={s.snippet}
                  />
                ))}
              </div>
            </div>
          )}

          {d.source_url && (
            <a
              href={d.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-6 inline-flex text-sm font-medium text-brand-600 hover:text-brand-700"
            >
              {d.source_label}
            </a>
          )}
        </>
      )}

      {warnings.length > 0 && (
        <div className="mt-6 space-y-2">
          {warnings.map((w) => {
            const tone = warningTone(w);
            const classes =
              tone === "grey" ? "well-info rounded-xl px-4 py-3 text-sm" : "well-warn rounded-xl px-4 py-3 text-sm";
            return (
              <p key={w} className={`rounded-xl border px-4 py-3 text-sm ${classes}`}>
                {w}
              </p>
            );
          })}
        </div>
      )}

      {developer && (
        <div className="dev-panel mt-6 rounded-xl p-4 font-mono text-xs text-[var(--color-muted)]">
          <p>
            tie_break={String(item.tie_break_applied)} · confidence={item.ranking_confidence} ·
            restoration={humanizeRestoration(item.policy.restoration_benefit)}
          </p>
          {(item.policy.ncb_available || item.policy.opd_cover) && (
            <p className="mt-2">
              ncb={item.policy.ncb_available ?? "—"} · opd={item.policy.opd_cover ?? "—"} ·
              wellness={item.policy.wellness_benefit ?? "—"} · daycare=
              {item.policy.daycare_cover ?? "—"}
            </p>
          )}
          {item.feature_breakdown.length > 0 && (
            <ul className="mt-3 list-disc space-y-1 pl-4">
              {item.feature_breakdown.map((f) => (
                <li key={f.feature}>
                  {f.feature_label}: {f.known ? (f.score ?? "n/a") : "unknown"} (w={f.weight})
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </article>
  );
}
