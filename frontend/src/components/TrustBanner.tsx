interface Props {
  text: string | null | undefined;
}

export function TrustBanner({ text }: Props) {
  if (!text) return null;

  return (
    <div className="well-warn mt-4 rounded-xl px-4 py-3 text-sm leading-relaxed">
      <p className="font-medium text-[var(--color-ink)]">Before you rely on these results</p>
      <p className="mt-1 text-[var(--color-muted)]">{text}</p>
    </div>
  );
}
