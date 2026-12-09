# Golden set: construction and process

Status: v1, 103 cases.

- Source corpus: NIST AI RMF 1.0 chunks from rag-compliance (`corpus/nist_ai_rmf.yaml`, 50 chunks).
- Schema: id, query, gold_answer, gold_citations, gold_evidence, answerable, category, difficulty, source, notes.
- Categories (v1 counts): single_doc 39, multi_doc 41, unanswerable 15, adversarial 8.
- Discard rule: drop any example whose answer cannot be verified with an exact corpus
  citation, or that has two contradictory correct answers.

## Labeling process
- First batch: 70 answers were drafted, then reviewed one at a time by the author with a yes/no verdict against the supporting corpus text. Results: 18 kept as drafted, 51 rewritten, 1 discarded (g21). 69 cases remained.
- Second batch: 34 further cases (g71–g104) were drafted and reviewed the same way; all 34 were kept.
- Total: 103 cases (ids g01–g104, except discarded g21).
- Writing criteria: `golden/CRITERIA.md`.
- On 2026-11-30, a `gold_evidence` field was added to every case: a list of `{chunk_id, quote}` objects with verbatim corpus sentences, kept separate from `gold_answer`.

## Deviations
- The writing criteria were created during labeling, not before it. Each new rule was applied retroactively to all cases already reviewed. The criteria are frozen for v1 and all later cases, with one documented addendum on 2026-11-30 for `gold_evidence`.

## Known gaps
- One labeler; agreement with a second independent labeler not yet measured.
- The first hand-labeled target of 100 cases has been met (103 cases). The planned full set is still 150-300 cases.
- Unanswerable share is 16/103 (15.5%), which meets the 15% floor in the schema tests.
- All 50 corpus chunks are cited by at least one case.
