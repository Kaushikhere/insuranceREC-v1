export function EmptyState() {
  return (
    <div className="well-empty mt-4 rounded-xl px-4 py-5">
      <p className="text-sm font-medium text-[var(--color-ink)]">
        Your top 3 matches will appear here
      </p>
      <p className="mt-1 text-sm text-[var(--color-muted)]">
        Set your profile and priorities, then click Get recommendations.
      </p>
    </div>
  );
}
