# Sentiment outputs policy (frozen)

## Active files (MVP runtime)

| File | Rows | Role |
|------|-----:|------|
| `gemini_review_aspect_sentiments_v3_rescored.csv` | 875 | Review×aspect evidence (frozen) |
| `gemini_insurer_aspect_sentiment_v3_rescored.csv` | 30 | Insurer aggregate — loaded by `insurer_recommender.py` |
| `review_baseline_frozen.csv` | 30 | Immutable baseline copy |
| `insurer_aspect_evidence_audit.csv` | — | Sparse-cell audit (7/30 n≤5) |

Policy constants: `app/constants/sentiment_policy.py`  
Freeze doc: `docs/INSURER_ENGINE_FROZEN.md`

## Rules

- **Do not rerun** Gemini corpus jobs for recommendation demos.
- **No live LLM** at `POST /api/v1/recommend` request time.
- RoBERTa code remains in `app/services/roberta_sentiment.py` for reference; baseline CSVs were archived/removed in repo cleanup.

## Claim (use carefully)

Gemini was preferred on a v3 disagreement audit (more context-sensitive than RoBERTa).  
**Human-ground-truth accuracy is not established.**
