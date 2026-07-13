interface Props {
  mode: "demo" | "developer";
  onChange: (mode: "demo" | "developer") => void;
}

export function ViewModeToggle({ mode, onChange }: Props) {
  return (
    <div className="view-toggle">
      {(["demo", "developer"] as const).map((m) => (
        <button
          key={m}
          type="button"
          onClick={() => onChange(m)}
          className={`view-toggle-btn ${
            mode === m
              ? m === "demo"
                ? "view-toggle-btn-active-demo"
                : "view-toggle-btn-active-dev"
              : ""
          }`}
        >
          {m === "demo" ? "Demo" : "Developer"}
        </button>
      ))}
    </div>
  );
}
