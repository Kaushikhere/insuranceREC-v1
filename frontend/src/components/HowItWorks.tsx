import { IconDocument, IconProfile, IconReview, IconShield } from "./icons";

const steps = [
  { icon: IconProfile, text: "Enter your preferences" },
  { icon: IconShield, text: "Filter 51 policies to your eligible pool" },
  { icon: IconDocument, text: "Score cover, co-pay, restoration, NCB, OPD & wellness" },
  { icon: IconReview, text: "Break near-ties with premium, then reviews (rare)" },
  { icon: IconShield, text: "Show top plans plus why the others lost" },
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
