# Premium Methodology — Indicative Reference Profile

**Last updated:** 2026-07-12  
**Scope:** MVP indicative premiums for budget-aware ranking — **not live quotes**.

---

## Reference profile

| Field | Value |
|-------|-------|
| Age | 28 years |
| Sum insured | ₹10,00,000 (10L) |
| Location | Metro tier-1 (Delhi / Mumbai band) |
| Tenure | 1 year |
| Family type | Individual |

Premiums are stored in `data/policies/policies_expanded.csv` as `premium_indicative_annual`. The policy row `verified=true` refers to **brochure field normalization**; premiums remain **indicative** per `premium_basis` text.

---

## How values were estimated

1. **Public insurer quote pages** — Care, HDFC ERGO, ICICI Lombard, Niva Bupa, Star Health online calculators (where accessible without login).
2. **Aggregator ranges** — PolicyBazaar / Ditto published premium bands for comparable profiles (used as cross-check only).
3. **Relative positioning** — Flagship unlimited-restore plans priced above entry/restore variants within the same insurer.

Values are **rounded indicative annual premiums in INR**. They exist to:

- Enable `premium_fit` scoring when user supplies a budget
- Move `budget_status` off `UNKNOWN` for demo personas
- Differentiate policies with similar brochure features

They are **not** underwriting outcomes. Real premiums vary by zone, medical history, riders, and channel.

---

## Usage in ranking

- `premium_fit` weight defaults to **0** in `PolicyFitWeights` — premiums affect ranking only when explicitly enabled or when budget filtering applies.
- `budget_strict=True` excludes policies above budget or with unknown premium (if strict).
- API/UI warn: *"Affordability unverified (premium unknown or no budget given)"* when budget omitted.

---

## Refresh policy

| When | Action |
|------|--------|
| Portfolio demo | Use as-is with disclaimer |
| Production Phase 3 | Replace with live quote API or verified rate tables |
| Annual review | Re-quote reference profile and update CSV |

---

## Disclaimer

**Not financial advice.** Indicative premiums support comparative ranking within the 15-policy catalog only. Users must obtain official quotes before purchase.
