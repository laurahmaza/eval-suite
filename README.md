# eval-suite

Evaluation of [rag-compliance](https://github.com/laurahmaza/rag-compliance),
a citation-verifying RAG over the NIST AI RMF 1.0.

Project 3 of a 12-week AI evals portfolio: golden set, rubric, human labels,
then a validated LLM-as-judge and a reproducible red-teaming battery.

> Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my direction; all design decisions, risk judgments and validation conclusions are my own.

## Contents
- `golden/golden_v1.jsonl`: golden set, 103 cases (schema and process in `golden/README.md`)
- `golden/CRITERIA.md`: gold-answer writing criteria, including the `gold_evidence` addendum
- `rubric/rubric.md`: scoring rubric (not written yet)
- `labels/`: human labels (ground truth for judge validation)
- `tests/`: schema tests, run in CI

## Reproduce
```
python -m pytest
```

## Limitations
- **Single labeler.** All 103 gold answers were reviewed by one person (the author). No inter-annotator agreement (Cohen's kappa) has been measured yet.
- **Rules were written during labeling, not before.** Writing criteria in `golden/CRITERIA.md` evolved while labeling and were applied retroactively to every reviewed case. This is a deviation from writing labeling rules before labeling. The criteria are frozen as of v1, with one documented addendum on 2026-11-30 for the `gold_evidence` field.
- **Size.** 103 hand-labeled cases, which meets the first size target of 100. The planned full set is still 150-300 cases.
- **Category imbalance.** single_doc 39, multi_doc 41, unanswerable 15, adversarial 8.
- **Unanswerable share.** 16 of 103 cases are not answerable (15.5%): 15 in the unanswerable category plus 1 adversarial case. That meets the 15% floor in the schema tests.
- **One corpus.** All cases come from NIST AI RMF 1.0; results do not generalize to other documents.
- **No rubric yet**, so no scores are reported.
