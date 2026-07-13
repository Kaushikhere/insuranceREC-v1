import { warningTone } from "../lib/labels";

interface Props {
  warnings: string[];
  confidence: string;
  guidance?: string | null;
  developer?: boolean;
}

function toneClasses(tone: "amber" | "grey" | "error") {
  if (tone === "grey") return "well-info rounded-xl px-4 py-3 text-sm";
  if (tone === "error") return "well-error rounded-xl px-4 py-3 text-sm";
  return "well-warn rounded-xl px-4 py-3 text-sm";
}

export function ProfileWarningBanner({ warnings, confidence, guidance, developer = false }: Props) {
  if (!warnings.length && (confidence !== "UNCERTAIN" || !developer) && !guidance) {
    return null;
  }

  return (
    <div className="mt-4 space-y-3">
      {developer && confidence === "UNCERTAIN" && (
        <p className={toneClasses("grey")}>
          Review-based ranking confidence is uncertain for your current priorities.
        </p>
      )}
      {warnings.map((w) => (
        <p key={w} className={toneClasses(warningTone(w))}>
          {w}
        </p>
      ))}
      {guidance && <p className={toneClasses("grey")}>{guidance}</p>}
    </div>
  );
}
