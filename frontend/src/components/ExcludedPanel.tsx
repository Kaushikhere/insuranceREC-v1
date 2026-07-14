import type { ExcludedPolicyViewModel } from "../types/api";

interface Props {
  excluded: ExcludedPolicyViewModel[];
}

export function ExcludedPanel({ excluded }: Props) {
  if (!excluded.length) return null;

  const byReason = new Map<string, ExcludedPolicyViewModel[]>();
  for (const item of excluded) {
    const key = item.excluded_reason_label ?? item.excluded_reason;
    const list = byReason.get(key) ?? [];
    list.push(item);
    byReason.set(key, list);
  }

  return (
    <div className="mt-6 rounded-2xl border border-[var(--color-border,rgba(255,255,255,0.08))] p-5">
      <h3 className="text-base font-semibold text-[var(--color-ink)]">
        Not eligible for this profile
      </h3>
      <p className="mt-1 text-sm text-[var(--color-muted)]">
        These plans were filtered out before ranking.
      </p>
      <ul className="mt-4 space-y-3">
        {[...byReason.entries()].map(([reason, items]) => (
          <li key={reason}>
            <p className="text-sm font-medium text-[var(--color-ink)]">{reason}</p>
            <p className="mt-1 text-sm text-[var(--color-muted)]">
              {items.map((i) => i.policy_name).join(", ")}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
