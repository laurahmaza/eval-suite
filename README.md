# eval-suite

Evaluation of [rag-compliance](https://github.com/laurahmaza/rag-compliance),
a citation-verifying RAG over the NIST AI RMF 1.0.

Project 3 of a 12-week AI evals portfolio: golden set, rubric, human labels,
then a validated LLM-as-judge and a reproducible red-teaming battery.

> Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my direction; all design decisions, risk judgments and validation conclusions are my own.

## Contents
- `golden/golden_v1.jsonl`: golden set, 103 cases (schema and process in `golden/README.md`)
- `golden/CRITERIA.md`: gold-answer writing criteria, including the `gold_evidence` addendum
- `rubric/rubric.md`: scoring rubric for system answers: five dimensions (faithfulness, citation correctness, completeness, abstention, false premise), a 0-2 scale, anchors, decision record, open items
- `judge/`: LLM-as-judge material (no model has been run)
  - `judge_prompt.md`: prompt text for the judge
  - `output_schema.json` and `labels_schema.json`: JSON Schemas for judge outputs and human labels
  - `evaluate_judge.py`: agreement between judge and human labels, or between two human labelers (linearly weighted kappa, 95% bootstrap interval)
- `labels/`: human labels (ground truth for judge validation); empty so far
- `tests/`: golden-set schema tests and agreement-code tests, run in CI (`tests/fixtures/` holds synthetic data only)

## Reproduce
```
python -m pytest
```

The agreement script runs on JSONL files and calls no API:
```
python -m judge.evaluate_judge --human labels/human.jsonl --judge labels/judge.jsonl --reference-labeler laura
```

## Decisions encoded in the rubric and the code
- Scale 0-2 (Fail, Partial, Full); abstention scored on every item.
- Agreement statistic: linearly weighted kappa; 95% bootstrap interval with seed 20261130 and 10,000 resamples.
- Kappa threshold: 0.67. Working default: applied to the kappa point value, for human-human and judge-human agreement alike.
- Overall pass rule: none during calibration; T1 or T2 will be chosen before any model comparison (still open).
- Judge: an open model run on Colab; the specific model is not chosen yet.

## Limitations
- **Single labeler.** All 103 gold answers were reviewed by one person (the author). A second labeler is planned for an overlap of 50 cases, stratified by category, but has not labeled anything yet, so no inter-annotator agreement has been measured.
- **Rubric exists, no scores yet.** `rubric/rubric.md` is written, but no system answer has been labeled and the judge has not been run, so no scores or agreement values are reported. The kappa threshold (0.67) is fixed before labeling. The tests for the agreement code use synthetic data only.
- **Open rubric items.** The overall pass rule (T1 or T2), the judge model, and a few smaller scoring rules are not decided; they are listed in section 8 of the rubric.
- **Rules were written during gold labeling, not before.** Writing criteria in `golden/CRITERIA.md` evolved while labeling and were applied retroactively to every reviewed case. This is a deviation from writing labeling rules before labeling. The criteria are frozen as of v1, with one documented addendum on 2026-11-30 for the `gold_evidence` field.
- **Gold answers were written with the category visible.** Labeling of system answers will be blind to category and difficulty, but the gold answers themselves were not.
- **Size.** 103 hand-labeled cases, which meets the first size target of 100. The planned full set is still 150-300 cases.
- **Category imbalance.** single_doc 39, multi_doc 41, unanswerable 15, adversarial 8.
- **Unanswerable share.** 16 of 103 cases are not answerable (15.5%): 15 in the unanswerable category plus 1 adversarial case. That meets the 15% floor in the schema tests.
- **One corpus.** All cases come from NIST AI RMF 1.0; results do not generalize to other documents.
