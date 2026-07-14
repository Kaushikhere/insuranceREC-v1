# Brochure annotation review — Phase 1d (pre–v2.0 freeze)

**Date:** 2026-07-13  
**Status:** Flagship PDF review **complete** — catalog not frozen until evaluation roadmap items land.  
**Rule:** Fix annotations, not weights. Do not chase ranking diversity.

---

## Method

1. Compare `policies_expanded.csv` brochure v2 columns to **official insurer PDFs / product pages**.
2. Score **base plan only** — riders and add-ons are not scored as ENHANCED/YES unless bundled in the default catalog row.
3. Re-run audit scripts after each correction.

---

## Flagship verdicts (PDF-backed)

### Care Supreme (`care_supreme`) — **VALIDATED**

| Field | Annotation | Source |
|-------|------------|--------|
| OPD | BASIC | [Care Supreme brochure](https://cms.careinsurance.com/cms/public/uploads/download_center/care-supreme---policy-terms-and-conditions.pdf) — "Care OPD is an **add-on** policy" (UIN CHIHLIA23060V012223) |
| Wellness | BASIC | Gym / wellness rewards are optional benefits, not base OPD stack |
| Consumables | NO | [Claim Shield add-on](https://www.careinsurance.com/health-insurance/consumables-coverage-in-health-insurance) — 68+ items via rider |
| Global | NO | International cover is optional add-on |
| Restoration | UNLIMITED_AUTOMATIC_RECHARGE | Base benefit table |

### Ultimate Care (`care_ultimate_care`) — **VALIDATED**

| Field | Annotation | Source |
|-------|------------|--------|
| OPD / Wellness | BASIC | Same add-on pattern as Supreme |
| Consumables | NO | PolicyBazaar / Ditto / Care site: Claim Shield **optional** cover |
| Global | NO | Not in standard Ultimate base configuration |
| vs Supreme | Same base fit | Catalog clones core brochure row; rank separates on **premium** |

### HDFC Optima Secure+ (`hdfc_optima_secure_plus`) — **VALIDATED**

| Field | Annotation | Source |
|-------|------------|--------|
| OPD | BASIC | [Optima Wellbeing prospectus](https://www.hdfcergo.com/docs/default-source/downloads/prospectus/health/opitma-wellbeing-(add-on)---prospectus.pdf) — "add-on… cannot be opted in isolation" |
| Wellness | BASIC | Same Wellbeing add-on |
| Restoration | UNLIMITED_RESTORE | [Optima Secure one-pager](https://www.hdfcergo.com/docs/default-source/downloads/brochures/my-optima-secure---one-pager.pdf) — base restore benefits |
| Room | ACTUALS (score 0.96) | Finer room ladder |

### Niva ReAssure Titanium+ (`niva_reassure_2_titanium_plus`) — **VALIDATED / CORRECTED**

| Field | Was | Now | Source |
|-------|-----|-----|--------|
| OPD | ENHANCED | **BASIC** | [ReAssure 2.0 prospectus](https://transactions.nivabupa.com/pages/doc/prospectus/ReAssure-2.0-Prospectus-cum-Sales-Literature.pdf?v=1.0); KYHI lists **OPD expenses excluded** |
| Wellness | ENHANCED | **BASIC** | Wellness/value-added services are insurer programs, not scored lifestyle tier |
| Consumables | NO | NO | Safeguard / Safeguard+ **optional** riders (prospectus §3.16–3.17) |

**Tier gap vs Platinum+:** Booster+ 10X vs 5X (not OPD). Both share `REASSURE_PLUS_UNLIMITED` restore class in scorer.

### Star Health Premier (`star_health_premier`) — **VALIDATED**

| Field | Annotation | Source |
|-------|------------|--------|
| OPD | **ENHANCED** | [starhealth.in Health Premier](https://www.starhealth.in/health-insurance/health-premier/) — outpatient expenses **in base** from day 1 (senior product, age 50+) |
| Wellness | ENHANCED | Health check-up + senior wellness positioning in base brochure |

---

## Post-PDF audit summary (20 personas)

| Policy | Optimistic 1d | After all PDF corrections |
|--------|---------------|---------------------------|
| Ultimate Care #1 | 20/20 | **0/20** |
| Niva Titanium+ #1 | 16/20 (fake OPD) | **0/20** at #1 for under-50 personas |
| Care Supreme #1 | 0/20 | **14/20** (₹10L individual) |
| Star Health Premier #1 | 4/20 | **4/20** (senior personas only — defensible) |
| HDFC Secure+ #1 | — | **2/20** (#3 on 12/20 — room + restore, no fake OPD) |

**Interpretation:** No product wins 20/20 from two brochure flags. Care Supreme regains podium when add-on features are not credited as base.

---

## Scoring pipeline (unchanged)

```
Official brochure (base plan)
        ↓
Structured CSV annotations
        ↓
Feature scores (weights frozen)
        ↓
policy_fit → premium in FIT_TIE_BAND → experience on exact ties
```

---

## Commands

```powershell
.\venv\Scripts\python.exe scripts\enrich_policies_brochure_v2.py
.\venv\Scripts\python.exe scripts\validate_policies_csv.py
.\venv\Scripts\python.exe scripts/audit_top10_lost_because.py
.\venv\Scripts\python.exe scripts/audit_top3_grid.py
```

---

## v2.0 freeze gate

- [x] Care Supreme / Ultimate / HDFC Secure+ PDF review
- [x] Niva Titanium+ OPD corrected
- [x] Post-correction audit — no artificial 20/20 dominance
- [x] Remaining roadmap: why-not panel, evaluation doc, optional human labels
- [ ] Tag v2.0