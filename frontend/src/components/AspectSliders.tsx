import { evidenceLabel, evidenceLevel } from "../lib/labels";
import type { AspectEvidenceOption, AspectOption, ExperienceWeights } from "../types/api";

/** Must match API `ExperienceWeightsInput` max (app/schemas/recommendation.py). */
export const EXPERIENCE_WEIGHT_MAX = 5;

interface Props {
  aspects: AspectOption[];
  aspectEvidence: AspectEvidenceOption[];
  weights: ExperienceWeights;
  developer: boolean;
  onChange: (key: keyof ExperienceWeights, value: number) => void;
}

function evidenceBadge(
  evidence: AspectEvidenceOption | undefined,
  developer: boolean,
) {
  if (!evidence) return null;

  const level = evidenceLevel(evidence);
  const label = evidenceLabel(level);
  const styles =
    level === "strong"
      ? "evidence-strong"
      : level === "moderate"
        ? "evidence-moderate"
        : "evidence-limited";

  const detail = developer
    ? ` · median n=${evidence.median_n}, max n=${evidence.max_n}`
    : "";

  return (
    <span
      className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${styles}`}
      title={`${evidence.evidence_note}${detail}`}
    >
      {label}
      {developer ? ` (n=${evidence.median_n})` : ""}
    </span>
  );
}

export function AspectSliders({ aspects, aspectEvidence, weights, developer, onChange }: Props) {
  const evidenceByKey = Object.fromEntries(aspectEvidence.map((e) => [e.key, e]));

  return (
    <div className="space-y-3">
      {aspects.map((a) => {
        const key = a.key as keyof ExperienceWeights;
        const val = weights[key] ?? 1;
        const evidence = evidenceByKey[a.key];
        const heavySparse = val >= 2 && evidence && !evidence.tiebreak_usable;

        return (
          <div key={a.key} className="slider-card rounded-lg px-3 py-3">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <span className="flex flex-wrap items-center gap-2 text-sm font-medium text-[var(--color-ink)]">
                {a.label}
                {developer && evidenceBadge(evidence, developer)}
              </span>
              <span className="text-sm font-semibold tabular-nums text-brand-700">{val}</span>
            </div>
            <input
              type="range"
              min={0}
              max={EXPERIENCE_WEIGHT_MAX}
              step={1}
              value={val}
              onChange={(e) => onChange(key, Number(e.target.value))}
              className="h-2 w-full cursor-pointer accent-brand-600"
              aria-label={`${a.label} priority`}
            />
            {developer && heavySparse && (
              <p className="mt-2 text-xs leading-relaxed text-[var(--color-muted)]">
                High weight on a sparse aspect — tie-break may not apply.
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
