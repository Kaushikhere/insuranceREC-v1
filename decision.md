# External validation decision — 2026-07-10

Today checked whether official outside data is trustworthy enough to add later.
No external data was blended into ranking.

## CLAIMS: CONTEXT_ONLY

**Reason:** IRDAI "claims paid within 3 months %" exists for all 5 insurers for FY 2023-24 under the same metric name. However:

- The figure in our repo is **UNVERIFIED** against the handbook annexure.
- **HDFC ERGO** and **ICICI Lombard** are **general insurers** (motor, property, health, travel mixed). Care, Niva, and Star are **standalone health insurers**.
- Comparing 99.16% (HDFC, all lines) with 92.77% (Care, health-only) is likely **unfair**.

**Action:** May show as background context for standalone health insurers after handbook verification. Do **not** use for ranking across all five until health-only comparable figures exist for HDFC/ICICI or scope is explicitly harmonized.

## HOSPITAL: CONTEXT_ONLY

**Reason:** Official network figures exist for all 5 insurers, but they are **not fairly comparable**:

| Insurer | What they publish | Rough figure |
|---------|-------------------|-------------|
| Care | cashless healthcare providers | 22,100+ (also 11,600+ / 24,800+ elsewhere) |
| HDFC ERGO | cashless healthcare providers | 16,000+ |
| ICICI Lombard | network hospitals (no single current total) | ~5,600+ (older FAQ) |
| Niva Bupa | empaneled hospitals | 10,421 (Mar 2025) |
| Star Health | network hospitals | 14,500+ (Mar 2025) |

Problems:

- Different labels: **providers** vs **hospitals** vs **empaneled hospitals**.
- Different dates and even **conflicting numbers within Care's own site**.
- National totals do **not** tell a user whether hospitals near them are on the panel.
- All 5 hospital **review cells are SPARSE** (n = 1 to 4).

**Action:** May show as informational context with source and date. Do **not** put raw counts into ranking.

## Not checked today (by design)

- App Experience
- Customer Support
- Transparency
- Price / Value (deferred to policy layer)
