import { useCallback, useEffect, useState } from "react";
import type { CompareRequest, PolicyComparisonView, PolicyRecommendationView } from "../types/api";
import { postCompare } from "../api/client";
import { CustomerSayPanel } from "./ExplainabilityTimeline";

interface Props {
  rankings: PolicyRecommendationView[];
  top: PolicyRecommendationView[];
  basePayload: Omit<CompareRequest, "policy_a_id" | "policy_b_id">;
}

function cellTone(value: string, other: string, winnerId: string | null, side: "a" | "b", policyId: string) {
  if (!winnerId || value === other) return "";
  return policyId === winnerId ? "compare-cell-winner" : "";
}

export function CompareSection({ rankings, top, basePayload }: Props) {
  const options = rankings.length > 0 ? rankings : top;
  const [policyA, setPolicyA] = useState(top[0]?.policy.policy_id ?? "");
  const [policyB, setPolicyB] = useState(top[1]?.policy.policy_id ?? "");
  const [result, setResult] = useState<PolicyComparisonView | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runCompare = useCallback(
    async (aId: string, bId: string) => {
      if (!aId || !bId || aId === bId) return;
      setLoading(true);
      setError(null);
      try {
        const data = await postCompare({
          ...basePayload,
          policy_a_id: aId,
          policy_b_id: bId,
        });
        setResult(data);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Compare failed");
        setResult(null);
      } finally {
        setLoading(false);
      }
    },
    [basePayload],
  );

  useEffect(() => {
    if (top.length >= 2) {
      const aId = top[0].policy.policy_id;
      const bId = top[1].policy.policy_id;
      setPolicyA(aId);
      setPolicyB(bId);
      void runCompare(aId, bId);
    }
  }, [top, runCompare]);

  if (options.length < 2) return null;

  return (
    <div className="panel mt-8 rounded-2xl p-6">
      <h3 className="text-base font-semibold text-[var(--color-ink)]">Compare policies</h3>
      <p className="mt-1 text-sm text-[var(--color-muted)]">
        Side-by-side brochure features and insurer-level customer experience.
      </p>

      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        <label className="block text-sm">
          <span className="mb-2 block font-medium text-[var(--color-ink)]">Policy A</span>
          <select
            className="input-field w-full rounded-xl px-3 py-2.5"
            value={policyA}
            onChange={(e) => setPolicyA(e.target.value)}
          >
            {options.map((t) => (
              <option key={t.policy.policy_id} value={t.policy.policy_id}>
                #{t.rank} {t.policy.policy_name}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          <span className="mb-2 block font-medium text-[var(--color-ink)]">Policy B</span>
          <select
            className="input-field w-full rounded-xl px-3 py-2.5"
            value={policyB}
            onChange={(e) => setPolicyB(e.target.value)}
          >
            {options.map((t) => (
              <option key={t.policy.policy_id} value={t.policy.policy_id}>
                #{t.rank} {t.policy.policy_name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <button
        type="button"
        onClick={() => runCompare(policyA, policyB)}
        disabled={loading || policyA === policyB}
        className="mt-4 rounded-xl bg-accent-600 px-5 py-2.5 text-sm font-medium text-white transition hover:opacity-90 disabled:opacity-50"
      >
        {loading ? "Comparing…" : "Update comparison"}
      </button>

      {error && <p className="well-error mt-3 rounded-xl px-4 py-3 text-sm">{error}</p>}

      {result && (
        <div className="mt-6 space-y-4">
          <div className="compare-verdict rounded-xl px-4 py-4">
            <p className="text-sm font-semibold text-[var(--color-ink)]">{result.recommendation_summary}</p>
            <p className="mt-1 text-sm text-[var(--color-muted)]">{result.verdict}</p>
          </div>

          <div className="overflow-x-auto rounded-xl border border-[var(--color-border)]">
            <table className="compare-table w-full min-w-[360px] border-collapse text-sm">
              <thead>
                <tr className="bg-[var(--color-surface-elevated)]">
                  <th className="border-b border-[var(--color-border-subtle)] p-3 text-left font-medium text-[var(--color-muted)]">
                    Feature
                  </th>
                  <th
                    className={`border-b border-[var(--color-border-subtle)] p-3 text-left font-medium ${
                      result.winner_policy_id === result.policy_a.policy.policy_id ? "compare-col-winner" : ""
                    }`}
                  >
                    {result.policy_a.policy.policy_name}
                  </th>
                  <th
                    className={`border-b border-[var(--color-border-subtle)] p-3 text-left font-medium ${
                      result.winner_policy_id === result.policy_b.policy.policy_id ? "compare-col-winner" : ""
                    }`}
                  >
                    {result.policy_b.policy.policy_name}
                  </th>
                </tr>
              </thead>
              <tbody>
                {result.rows.map((row) => (
                  <tr key={row.label} className="odd:bg-[var(--color-surface-muted)]">
                    <td className="border-b border-[var(--color-border-subtle)] p-3 font-medium text-[var(--color-muted)]">
                      {row.label}
                    </td>
                    <td
                      className={`border-b border-[var(--color-border-subtle)] p-3 ${cellTone(
                        row.a,
                        row.b,
                        result.winner_policy_id,
                        "a",
                        result.policy_a.policy.policy_id,
                      )}`}
                    >
                      {row.a}
                    </td>
                    <td
                      className={`border-b border-[var(--color-border-subtle)] p-3 ${cellTone(
                        row.b,
                        row.a,
                        result.winner_policy_id,
                        "b",
                        result.policy_b.policy.policy_id,
                      )}`}
                    >
                      {row.b}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <CustomerSayPanel display={result.display_a} policyName={result.policy_a.policy.policy_name} />
            <CustomerSayPanel display={result.display_b} policyName={result.policy_b.policy.policy_name} />
          </div>
        </div>
      )}
    </div>
  );
}
