import type { DemoPersona } from "../lib/demoPersonas";

interface Props {
  personas: DemoPersona[];
  activeId: string | null;
  onSelect: (persona: DemoPersona) => void;
}

export function DemoPersonaPicker({ personas, activeId, onSelect }: Props) {
  return (
    <div className="mt-4">
      <p className="text-xs font-medium uppercase tracking-wide text-[var(--color-muted)]">
        Demo scenarios
      </p>
      <p className="mt-1 text-xs text-[var(--color-muted)]">
        One-click age groups — cover and priorities adjust with each profile.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        {personas.map((persona) => {
          const active = persona.id === activeId;
          return (
            <button
              key={persona.id}
              type="button"
              onClick={() => onSelect(persona)}
              title={persona.hint}
              className={`rounded-full border px-3 py-1.5 text-left text-xs transition-colors ${
                active
                  ? "border-brand-500 bg-brand-50 text-brand-800 dark:bg-brand-950/40 dark:text-brand-200"
                  : "border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-ink)] hover:border-brand-400"
              }`}
            >
              <span className="font-semibold">{persona.label}</span>
              <span className="mt-0.5 block text-[var(--color-muted)]">{persona.hint}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
