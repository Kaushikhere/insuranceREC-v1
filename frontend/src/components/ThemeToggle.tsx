import { IconMoon, IconSun } from "./icons";
import type { Theme } from "../lib/theme";

interface Props {
  theme: Theme;
  onChange: (theme: Theme) => void;
}

export function ThemeToggle({ theme, onChange }: Props) {
  return (
    <div className="theme-toggle" role="group" aria-label="Color theme">
      {(["light", "dark"] as const).map((value) => {
        const active = theme === value;
        const Icon = value === "light" ? IconSun : IconMoon;
        return (
          <button
            key={value}
            type="button"
            onClick={() => onChange(value)}
            className={`theme-toggle-btn ${active ? "theme-toggle-btn-active" : ""}`}
            aria-pressed={active}
            aria-label={value === "light" ? "Light mode" : "Dark mode"}
          >
            <Icon className="h-4 w-4" />
            <span>{value === "light" ? "Light" : "Dark"}</span>
          </button>
        );
      })}
    </div>
  );
}
