import { FormEvent, useCallback, useEffect, useState } from "react";
import { fetchRecommendOptions, postRecommend } from "./api/client";
import { AspectSliders } from "./components/AspectSliders";
import { CompareSection } from "./components/CompareSection";
import { DemoPersonaPicker } from "./components/DemoPersonaPicker";
import { EmptyState } from "./components/EmptyState";
import {
  ExplainabilityTimeline,
} from "./components/ExplainabilityTimeline";
import { ExcludedPanel } from "./components/ExcludedPanel";
import { HeadToHeadPanel } from "./components/HeadToHeadPanel";
import { HowItWorks } from "./components/HowItWorks";
import { IconDocument, IconProfile, IconReview, IconShield } from "./components/icons";
import { ProfileWarningBanner } from "./components/ProfileWarningBanner";
import { ResultCard } from "./components/ResultCard";
import { ThemeToggle } from "./components/ThemeToggle";
import { TrustBanner } from "./components/TrustBanner";
import { ViewModeToggle } from "./components/ViewModeToggle";
import { WhyNotPanel } from "./components/WhyNotPanel";
import { formatInr } from "./lib/format";
import { DEMO_PERSONAS } from "./lib/demoPersonas";
import type { DemoPersona } from "./lib/demoPersonas";
import { useTheme } from "./hooks/useTheme";
import type {
  AspectEvidenceOption,
  AspectOption,
  ExperienceWeights,
  PresentationMode,
  RecommendRequest,
  RecommendResponse,
} from "./types/api";

const DEFAULT_WEIGHTS: ExperienceWeights = {
  claims: 1,
  customer_support: 1,
  transparency: 1,
  hospital_network: 1,
  app_experience: 1,
  pricing_value: 1,
};

export default function App() {
  const [aspects, setAspects] = useState<AspectOption[]>([]);
  const [aspectEvidence, setAspectEvidence] = useState<AspectEvidenceOption[]>([]);
  const [coverOptions, setCoverOptions] = useState<number[]>([]);
  const [age, setAge] = useState(28);
  const [coverWanted, setCoverWanted] = useState(1_000_000);
  const [budget, setBudget] = useState("");
  const [budgetStrict, setBudgetStrict] = useState(false);
  const [weights, setWeights] = useState<ExperienceWeights>(DEFAULT_WEIGHTS);
  const [mode, setMode] = useState<PresentationMode>("demo");
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [optionsError, setOptionsError] = useState<string | null>(null);
  const [response, setResponse] = useState<RecommendResponse | null>(null);
  const [lastPayload, setLastPayload] = useState<RecommendRequest | null>(null);
  const [activePersonaId, setActivePersonaId] = useState<string | null>(null);
  const [catalogTotal, setCatalogTotal] = useState(51);
  const [catalogCore, setCatalogCore] = useState(30);
  const { theme, setTheme } = useTheme();

  useEffect(() => {
    fetchRecommendOptions()
      .then((data) => {
        setAspects(data.aspects);
        setAspectEvidence(data.aspect_evidence ?? []);
        setCoverOptions(data.cover_options);
        if (data.catalog_total) setCatalogTotal(data.catalog_total);
        if (data.catalog_core) setCatalogCore(data.catalog_core);
        if (data.cover_options.includes(1_000_000)) {
          setCoverWanted(1_000_000);
        } else if (data.cover_options[0]) {
          setCoverWanted(data.cover_options[0]);
        }
      })
      .catch((e) => setOptionsError(e instanceof Error ? e.message : "Failed to load options"));
  }, []);

  const buildPayload = useCallback((): RecommendRequest => {
    const payload: RecommendRequest = {
      age,
      cover_wanted: coverWanted,
      budget_strict: budgetStrict,
      persona_name: "react_ui",
      experience_weights: weights,
      presentation_mode: mode,
    };
    const budgetTrim = budget.trim();
    if (budgetTrim) payload.budget_annual = Number(budgetTrim);
    return payload;
  }, [age, budget, budgetStrict, coverWanted, mode, weights]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setLoadError(null);
    const payload = buildPayload();
    setLastPayload(payload);
    try {
      const data = await postRecommend(payload);
      setResponse(data);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : "Request failed");
      setResponse(null);
    } finally {
      setLoading(false);
    }
  }

  function handleWeightChange(key: keyof ExperienceWeights, value: number) {
    setActivePersonaId(null);
    setWeights((prev) => ({ ...prev, [key]: value }));
  }

  function applyPersona(persona: DemoPersona) {
    setActivePersonaId(persona.id);
    setAge(persona.age);
    setCoverWanted(persona.coverWanted);
    setBudget(persona.budget);
    setBudgetStrict(persona.budgetStrict);
    setWeights(persona.weights);
  }

  function handleProfileChange<T>(setter: (value: T) => void, value: T) {
    setActivePersonaId(null);
    setter(value);
  }

  useEffect(() => {
    if (!lastPayload || !response) return;
    const payload = { ...buildPayload(), presentation_mode: mode };
    postRecommend(payload)
      .then(setResponse)
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

  const hasResults = Boolean(response?.top.length);

  return (
    <div className="app-shell mx-auto max-w-6xl px-4 py-6 lg:px-6">
      <header className="page-header">
        <div className="flex items-center gap-3">
          <span className="icon-well-brand flex h-10 w-10 shrink-0 items-center justify-center rounded-xl">
            <IconShield className="h-5 w-5" />
          </span>
          <div className="min-w-0">
            <h1 className="text-2xl font-semibold tracking-tight text-[var(--color-ink)]">
              Health Policy Recommender
            </h1>
            <p className="mt-0.5 text-sm text-[var(--color-muted)]">
              Brochure fit first, customer reviews as tie-break.
            </p>
          </div>
        </div>
        <div className="header-actions">
          <div className="flex flex-wrap gap-2">
            <span className="badge badge-green">{catalogTotal} policies · {catalogCore} core</span>
            <span className="badge badge-blue">Brochure v2 ranking</span>
          </div>
          <ThemeToggle theme={theme} onChange={setTheme} />
        </div>
      </header>

      {optionsError && (
        <div className="well-error mb-4 rounded-xl px-4 py-3 text-sm">
          {optionsError}. Start FastAPI on port 8000 first.
        </div>
      )}

      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1.35fr)]">
        <form className="panel space-y-6 rounded-2xl p-5 lg:sticky lg:top-5 lg:p-6" onSubmit={handleSubmit}>
          <section>
            <div className="flex items-center gap-2.5">
              <span className="icon-well-brand flex h-8 w-8 items-center justify-center rounded-lg">
                <IconProfile className="h-4 w-4" />
              </span>
              <h2 className="text-base font-semibold text-[var(--color-ink)]">Your Profile</h2>
            </div>

            <DemoPersonaPicker
              personas={DEMO_PERSONAS}
              activeId={activePersonaId}
              onSelect={applyPersona}
            />

            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <label className="block text-sm">
                <span className="mb-1.5 block font-medium text-[var(--color-ink)]">Age</span>
                <input
                  type="number"
                  min={0}
                  max={125}
                  required
                  value={age}
                  onChange={(e) => handleProfileChange(setAge, Number(e.target.value))}
                  className="input-field w-full rounded-lg px-3 py-2.5"
                />
              </label>
              <label className="block text-sm">
                <span className="mb-1.5 block font-medium text-[var(--color-ink)]">Cover wanted</span>
                <select
                  value={coverWanted}
                  onChange={(e) => handleProfileChange(setCoverWanted, Number(e.target.value))}
                  className="input-field w-full rounded-lg px-3 py-2.5"
                >
                  {coverOptions.map((v) => (
                    <option key={v} value={v}>
                      {formatInr(v)}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-sm">
                <span className="mb-1.5 block font-medium text-[var(--color-ink)]">
                  Annual budget (optional)
                </span>
                <input
                  type="number"
                  min={0}
                  placeholder="e.g. 30000"
                  value={budget}
                  onChange={(e) => handleProfileChange(setBudget, e.target.value)}
                  className="input-field w-full rounded-lg px-3 py-2.5"
                />
              </label>
              <label className="flex items-end gap-2.5 pb-2.5 text-sm">
                <input
                  type="checkbox"
                  checked={budgetStrict}
                  onChange={(e) => handleProfileChange(setBudgetStrict, e.target.checked)}
                  className="h-4 w-4 rounded accent-brand-600"
                />
                <span className="font-medium text-[var(--color-ink)]">Strict budget</span>
              </label>
            </div>
          </section>

          <div className="divider" />

          <section>
            <div className="flex items-center gap-2.5">
              <span className="icon-well-accent flex h-8 w-8 items-center justify-center rounded-lg">
                <IconReview className="h-4 w-4" />
              </span>
              <div>
                <h2 className="text-base font-semibold text-[var(--color-ink)]">What matters to you?</h2>
                <p className="mt-0.5 text-xs text-[var(--color-muted)]">
                  Higher priority increases review influence when brochure fit is similar.
                </p>
              </div>
            </div>

            <div className="mt-4">
              {aspects.length > 0 && (
                <AspectSliders
                  aspects={aspects}
                  aspectEvidence={aspectEvidence}
                  weights={weights}
                  developer={mode === "developer"}
                  onChange={handleWeightChange}
                />
              )}
            </div>
          </section>

          <button type="submit" disabled={loading} className="btn-primary w-full">
            {loading ? "Finding matches…" : "Get recommendations"}
          </button>

          {!hasResults && <HowItWorks />}
        </form>

        <section className="panel self-start rounded-2xl p-5 lg:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="icon-well-brand flex h-8 w-8 items-center justify-center rounded-lg">
                <IconDocument className="h-4 w-4" />
              </span>
              <h2 className="text-base font-semibold text-[var(--color-ink)]">Recommendations</h2>
            </div>
            <ViewModeToggle mode={mode} onChange={setMode} />
          </div>

          {!response && !loadError && <EmptyState />}

          {loadError && (
            <p className="well-error mt-4 rounded-xl px-4 py-3 text-sm">{loadError}</p>
          )}

          {response && (
            <>
              {response.meta.status_summary && (
                <p className="well-info mt-4 rounded-xl px-4 py-3 text-sm">
                  {response.meta.status_summary}
                </p>
              )}

              <TrustBanner text={response.meta.trust_disclaimer} />

              <ProfileWarningBanner
                warnings={response.meta.profile_warnings ?? []}
                confidence={response.meta.profile_ranking_confidence ?? "HIGH"}
                guidance={response.meta.empty_guidance}
                developer={mode === "developer"}
              />

              {mode === "demo" && response.meta.fit_tie_notice && (
                <p className="well-warn mt-3 rounded-xl px-4 py-3 text-sm">{response.meta.fit_tie_notice}</p>
              )}

              {mode === "demo" && response.meta.explainability_pipeline && (
                <div className="mt-5">
                  <ExplainabilityTimeline steps={response.meta.explainability_pipeline} />
                </div>
              )}

              <HeadToHeadPanel data={response.head_to_head} developer={mode === "developer"} />

              {response.top.length > 0 && (
                <WhyNotPanel
                  entries={response.why_not ?? []}
                  developer={mode === "developer"}
                  topN={response.top.length}
                />
              )}

              {response.top.length > 0 && mode === "demo" && (
                <p className="well-info mt-4 rounded-xl px-4 py-3 text-sm">
                  Customer reviews describe the insurer, not a specific policy.
                </p>
              )}

              {response.top.length === 0 ? (
                <p className="well-info mt-4 rounded-xl px-4 py-3 text-sm">
                  {response.meta.empty_guidance ?? "No eligible policies for this profile."}
                </p>
              ) : (
                <div className="mt-4 space-y-5">
                  {response.top.map((item) => (
                    <ResultCard
                      key={item.policy.policy_id}
                      item={item}
                      developer={mode === "developer"}
                      confidence={
                        item.rank === 1 ? response.meta.recommendation_confidence ?? null : null
                      }
                    />
                  ))}
                </div>
              )}

              <ExcludedPanel excluded={response.excluded} />

              {lastPayload && response.top.length >= 2 && (
                <CompareSection
                  top={response.top}
                  rankings={response.rankings ?? response.top}
                  basePayload={lastPayload}
                />
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
