import { useState } from "react";
import type { WhyNotEntryView } from "../types/api";

interface Props {
  entries: WhyNotEntryView[];
  developer: boolean;
  topN?: number;
}

export function WhyNotPanel({ entries, developer, topN = 3 }: Props) {
  const [openOthers, setOpenOthers] = useState(false);

  if (!entries.length) return null;

  const runners = entries.filter((e) => e.rank > 1 && e.rank <= topN);
  const others = entries.filter((e) => e.rank > topN);

  if (!runners.length && !others.length) return null;

  return (
    <div className="panel-accent mb-6 rounded-2xl p-5">
      <h3 className="text-base font-semibold text-[var(--color-ink)]">
        Why not the others?
      </h3>
      <p className="mt-1 text-sm text-[var(--color-muted)]">
        Brochure-based reasons vs the plan ranked directly above each one.
      </p>

      {runners.length > 0 && (
        <ul className="mt-4 space-y-3">
          {runners.map((entry) => (
            <li key={entry.policy_id} className="text-sm leading-relaxed">
              <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                <span className="font-medium text-[var(--color-ink)]">
                  #{entry.rank} {entry.policy_name}
                </span>
                {entry.is_duplicate_profile && (
                  <span className="rounded-full bg-[var(--color-surface-muted,rgba(255,255,255,0.08))] px-2 py-0.5 text-xs text-[var(--color-muted)]">
                    Similar brochure profile
                    {entry.similar_brochure_to ? ` to ${entry.similar_brochure_to}` : ""}
                  </span>
                )}
              </div>
              <p className="mt-1 text-[var(--color-muted)]">
                {developer ? entry.lost_because : entry.lost_because_label}
              </p>
            </li>
          ))}
        </ul>
      )}

      {others.length > 0 && (
        <div className="mt-4 border-t border-[var(--color-border,rgba(255,255,255,0.08))] pt-3">
          <button
            type="button"
            onClick={() => setOpenOthers((v) => !v)}
            className="text-sm font-medium text-brand-600 hover:underline"
          >
            {openOthers
              ? "Hide other eligible plans"
              : `Other eligible plans (${others.length})`}
          </button>
          {openOthers && (
            <ul className="mt-3 max-h-64 space-y-2 overflow-y-auto">
              {others.slice(0, 12).map((entry) => (
                <li key={entry.policy_id} className="text-sm">
                  <span className="font-medium text-[var(--color-ink)]">
                    #{entry.rank} {entry.policy_name}
                  </span>
                  <span className="mt-0.5 block text-[var(--color-muted)]">
                    {developer ? entry.lost_because : entry.lost_because_label}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
