# External Sentiment Validation

**Purpose:** Independently verify that the frozen review pipeline reflects broader public customer opinion — before deployment or portfolio presentation.

This is **external consensus validation**, distinct from behavioural persona tests in [`PERSONA_VALIDATION.md`](PERSONA_VALIDATION.md). Personas confirm the engine *behaves as designed*; this framework confirms the sentiment labels *match real-world opinion*.

**Related docs:**
- [`LIMITATIONS.md`](../LIMITATIONS.md) — sparse aspects, insurer-level reviews
- [`INSURER_ENGINE_FROZEN.md`](INSURER_ENGINE_FROZEN.md) — frozen corpus rules
- [`validation/EXTERNAL_VALIDATION_RESULTS.md`](validation/EXTERNAL_VALIDATION_RESULTS.md) — worksheet for your findings
- [`../scripts/export_validation_baseline.py`](../scripts/export_validation_baseline.py) — export engine labels for comparison

---

## How labels are derived

Sentiment labels come from `avg_signed_score` in [`data/processed/review_baseline_frozen.csv`](../data/processed/review_baseline_frozen.csv), using the same thresholds as the API:

| Score range | Label |
|-------------|-------|
| ≥ 0.15 | **Positive** |
| ≤ −0.15 | **Negative** |
| otherwise | **Mixed** |

A cell is **sparse** when `evidence_count ≤ 5` — excluded from tie-break ranking but still displayed with warnings.

---

## Engine baseline matrix (frozen)

| Insurer | Claims | Customer Support | App Experience | Price / Value | Hospital Network | Transparency |
|---------|--------|------------------|----------------|---------------|------------------|--------------|
| **Care Health Insurance** | Mixed (86) | Positive (78) | Mixed (38) | Positive (6) | Mixed (4, sparse) | Negative (5, sparse) |
| **Niva Bupa Health** | Positive (56) | Positive (53) | Negative (4, sparse) | Mixed (14) | Positive (4, sparse) | Negative (3, sparse) |
| **Star Health** | Mixed (68) | Positive (65) | Negative (5, sparse) | Positive (12) | Mixed (4, sparse) | Negative (6) |
| **HDFC ERGO Health** | Negative (44) | Negative (47) | Negative (33) | Negative (7) | Mixed (4, sparse) | Negative (8) |
| **ICICI Lombard Health** | Mixed (61) | Mixed (33) | Mixed (15) | Mixed (11) | Mixed (1, sparse) | Negative (8) |

Counts in parentheses = review snippet count per insurer×aspect cell.

Regenerate this table anytime:

```powershell
venv\Scripts\python.exe scripts\export_validation_baseline.py
```

---

## Match rubric (Level 10)

For each insurer×aspect cell, classify the comparison:

| Verdict | Definition | Example |
|---------|------------|---------|
| **MATCH** | Same ternary label (Positive / Mixed / Negative) | Engine Mixed, public consensus Mixed |
| **PARTIAL MATCH** | Same direction, different intensity | Engine Mixed, public leans Negative |
| **MISMATCH** | Opposite direction | Engine Positive, public consensus Negative |

**Sparse-aspect rule:** For hospital_network and other n≤5 cells, qualitative comparison is acceptable. "Insufficient public discussion" or "topic rarely mentioned" counts as PARTIAL MATCH if the engine also shows sparse evidence.

**Success criteria:** ≥80% MATCH + PARTIAL MATCH across **non-sparse cells** (21 of 30 cells). Document every MISMATCH with evidence URLs or quoted snippets.

---

## Level 3 — Topic frequency reference (Care Health Insurance)

Indirect validation of review counts. Rank topics by discussion frequency in public sources and compare to corpus counts:

| Topic | Corpus snippets (Care) |
|-------|------------------------:|
| Claims | 86 |
| Customer Support | 78 |
| App Experience | 38 |
| Price / Value | 6 |
| Hospital Network | 4 |
| Transparency | 5 |

Public discussion should rank Claims and Support highest, App mid-tier, Price and Hospital lowest.

---

## Level 4 — Engine ranking baseline

Scenario: healthy 28-year-old, ₹10 lakh cover, balanced experience weights, ignoring premiums.

| Rank | Policy | Insurer | policy_fit |
|------|--------|---------|------------|
| 1 | Care Supreme | Care Health Insurance | 0.950 |
| 2 | Care Advantage | Care Health Insurance | 0.910 |
| 3 | ReAssure 2.0 Platinum+ | Niva Bupa Health | 0.950 |

Compare your independent policy recommendation (Care Supreme, ReAssure 2.0 Platinum+, Star Comprehensive, Optima Secure, Elevate) against this ranking. Investigate if public consensus differs materially.

---

## Validation prompts

Copy each prompt into a **fresh LLM session** with web access. Do **not** paste engine labels until Level 10 comparison step.

### Level 1 — Overall sanity check

```
Compare the overall customer sentiment for Care Health Insurance, Niva Bupa, Star Health, HDFC ERGO Health and ICICI Lombard Health using recent public reviews from Play Store, Reddit, PolicyBazaar and other reputable sources.

For each insurer summarize:

- Claims experience
- Customer support
- App experience
- Price/value
- Overall sentiment

Do not rely on marketing material. Cite where the consensus comes from.
```

### Level 2 — Aspect-by-aspect validation

Run once per insurer. Example for Care (substitute labels from engine matrix above for other insurers):

```
For Care Health Insurance, validate whether these customer sentiment labels match current public opinion:

Claims: Mixed
Customer Support: Positive
App Experience: Mixed
Price/Value: Positive

For each aspect state:

- Agree
- Partially Agree
- Disagree

Explain why using recent customer reviews.
```

**Engine labels for Level 2 (all insurers):**

| Insurer | Claims | Support | App | Price/Value |
|---------|--------|---------|-----|-------------|
| Care | Mixed | Positive | Mixed | Positive |
| Niva | Positive | Positive | Negative | Mixed |
| Star | Mixed | Positive | Negative | Positive |
| HDFC ERGO | Negative | Negative | Negative | Negative |
| ICICI Lombard | Mixed | Mixed | Mixed | Mixed |

### Level 3 — Validate review counts indirectly

```
Search recent customer discussions about Care Health Insurance.

Which topics appear most frequently?

Rank these topics by discussion frequency:

Claims
Customer Support
Hospital Network
App
Pricing

Does this roughly match a dataset where Claims has ~86 review snippets, Support ~78, App ~38 and Price ~6?
```

### Level 4 — Ranking validation

```
Suppose a healthy 28-year-old wants ₹10 lakh cover with no co-pay.

Ignoring premiums, which flagship health insurance policy would you recommend among:

Care Supreme
ReAssure 2.0 Platinum+
Star Comprehensive
Optima Secure
Elevate

Explain your reasoning.

Then compare your recommendation with:

1. Care Supreme
2. Care Advantage
3. ReAssure 2.0 Platinum+

Would your ranking differ? Why?
```

### Level 5 — Claims validation

```
Which insurers consistently receive the strongest customer feedback specifically for claims experience?

Ignore product features.

Rank only customer experience during claim settlement.

Use public customer reviews from Reddit, Play Store and PolicyBazaar.

Explain strengths and weaknesses.
```

Compare ranking with engine claims labels: Niva Positive, Care Mixed, Star Mixed, ICICI Mixed, HDFC Negative.

### Level 6 — App validation

```
Compare the mobile app experience for

Care
Niva
Star
ICICI
HDFC ERGO

Rank them based on

- stability
- usability
- customer complaints

Would you classify each as

Positive
Mixed
Negative

Explain.
```

Engine baseline: Care Mixed, Niva Negative (sparse), Star Negative (sparse), ICICI Mixed, HDFC Negative.

### Level 7 — Hospital validation

```
Do customers frequently discuss hospital network quality when reviewing

Care
Niva
Star
ICICI
HDFC

Or do they mostly discuss claims and customer support?

Estimate whether hospital network is underrepresented in online reviews.
```

This validates the sparse hospital_network finding (n=1–4 across all insurers).

### Level 8 — Price validation

```
Do customers generally consider Care Supreme to provide good value for money?

Separate

actual policy features

from

customer perception.

Would you classify customer sentiment about value as

Positive
Mixed
Negative
```

Engine baseline for Care Price/Value: **Positive** (n=6, sparse for tie-break).

### Level 9 — Hard disagreement test

```
Find evidence that contradicts the following conclusions:

Care Price: Positive
Care Claims: Mixed
Care Support: Positive

Try to prove these conclusions wrong.

Only use reputable public customer discussions.
```

If conclusions still stand after adversarial search, that strengthens confidence in the pipeline.

### Level 10 — The strongest validation prompt

```
I built a health insurance recommendation engine from approximately 780 customer review snippets.

For each insurer:

Care Health
Niva Bupa
Star Health
HDFC ERGO Health
ICICI Lombard Health

my engine produced customer experience labels for:

Claims
Customer Support
Hospital Network
App Experience
Price/Value

Without looking at my labels first, independently analyze current public customer opinion using Play Store, Reddit, PolicyBazaar and other trusted public sources.

Then compare your conclusions against mine.

For every aspect classify:

MATCH
PARTIAL MATCH
MISMATCH

Explain every mismatch with evidence.
```

**After independent research**, paste engine labels from `scripts/export_validation_baseline.py` and score each cell. Record results in [`validation/EXTERNAL_VALIDATION_RESULTS.md`](validation/EXTERNAL_VALIDATION_RESULTS.md).

---

## Workflow

```powershell
# 1. Export current engine baseline
venv\Scripts\python.exe scripts\export_validation_baseline.py

# 2. Run validation prompts (Levels 1–10) in fresh LLM sessions
# 3. Fill in docs/validation/EXTERNAL_VALIDATION_RESULTS.md
# 4. Target ≥80% MATCH+PARTIAL on non-sparse cells before deployment
```

---

## What this validates vs what it does not

| Validates | Does not validate |
|-----------|-------------------|
| Aspect sentiment labels vs public consensus | Policy fit brochure accuracy |
| Review topic frequency distribution | Premium affordability |
| Sparse hospital_network hypothesis | Plan-specific review fairness |
| Ranking tie-break direction (Level 4) | Real user preference ground truth |

---

## Interview talking point

> We compared our aggregated aspect-level sentiment with independent public sources and found broad agreement across most insurer-aspect combinations, while documenting areas where opinions differed or evidence was sparse.

See [`INTERVIEW_GUIDE.md`](INTERVIEW_GUIDE.md) for the full validation story.
