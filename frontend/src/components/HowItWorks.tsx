import { IconDocument, IconProfile, IconReview, IconShield } from "./icons";

const steps = [
  { icon: IconProfile, text: "Enter your preferences" },
  { icon: IconShield, text: "Identify eligible policies" },
  { icon: IconDocument, text: "Compare brochure benefits" },
  { icon: IconReview, text: "Apply customer experience as tie-break" },
  { icon: IconShield, text: "Recommend the best three" },
];

export function HowItWorks() {
  return (
    <div className="well-muted rounded-xl px-4 py-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
        How it works
      </p>
      <ol className="mt-3 space-y-3">
        {steps.map((step, index) => {
          const Icon = step.icon;
          return (
            <li key={step.text} className="flex items-center gap-3 text-sm leading-5">
              <span className="icon-well-chip flex h-5 w-5 shrink-0 items-center justify-center rounded-md">
                <Icon className="h-3.5 w-3.5 shrink-0" />
              </span>
              <span className="min-w-0 text-[var(--color-muted)]">
                <span className="font-medium text-[var(--color-ink)]">{index + 1}.</span> {step.text}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
