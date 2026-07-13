import type { HeadToHeadView } from "../types/api";

interface Props {
  data: HeadToHeadView | null;
  developer: boolean;
}

function differenceLines(lines: string[]): string[] {
  return lines.filter((line) => {
    const lower = line.toLowerCase();
    return !lower.startsWith("similar ") && !lower.includes("similar brochure match");
  });
}

export function HeadToHeadPanel({ data, developer }: Props) {
  if (!data || developer) return null;

  const lines = differenceLines(data.lines);
  if (!lines.length) return null;

  return (
    <div className="panel-accent mb-6 rounded-2xl p-5">
      <h3 className="text-base font-semibold text-[var(--color-ink)]">
        Why this ranks above the next best option
      </h3>
      <p className="mt-2 text-sm text-[var(--color-muted)]">
        <span className="font-medium text-[var(--color-ink)]">{data.winner_name}</span>
        <span className="mx-2 text-[var(--color-muted)]">vs</span>
        <span className="font-medium text-[var(--color-ink)]">{data.runner_up_name}</span>
      </p>
      <ul className="mt-4 space-y-2">
        {lines.map((line) => (
          <li
            key={line}
            className="flex gap-2 text-sm leading-relaxed before:font-semibold before:text-brand-600 before:content-['✓']"
          >
            <span>{line}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
