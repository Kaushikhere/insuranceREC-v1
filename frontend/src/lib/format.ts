export function formatInr(amount: number): string {
  if (amount >= 100_000 && amount % 100_000 === 0) {
    const lakhs = amount / 100_000;
    return lakhs < 100 ? `₹${lakhs}L` : `₹${amount.toLocaleString("en-IN")}`;
  }
  return `₹${amount.toLocaleString("en-IN")}`;
}
