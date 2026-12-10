# LLM-as-judge prompt

**Status:** prompt text for the judge. The rubric decisions are encoded (see `../rubric/rubric.md`). The judge model is not chosen yet, and this prompt has not been run against any model. Do not run it before the open items that affect labeling in section 8 of the rubric are settled.

**Prompt version:** `w7-v1`

**Authorship.** Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my direction; all design decisions, risk judgments and validation conclusions are my own.

---

## 1. Judge and runtime settings

Decided:

- The judge is an **open model run on Colab**. The specific model is **not chosen yet** (to be decided); until then `judge_id` in the outputs is a placeholder.
- Scale 0-2 (0 = Fail, 1 = Partial, 2 = Full), five dimensions, as in the rubric.

Working defaults (not decided by Laura; confirm or change before the first run):

- Temperature `0`.
- One item per call (no batching of several cases in one prompt), to avoid leakage across items.
- No tools and no browsing. The only reasoning text is the JSON `rationale` fields.
- The model name and exact version, the prompt version and any generation seed are stored with every output record.

---

## 2. System message

You are a careful evaluator of answers about the NIST AI Risk Management Framework (AI RMF 1.0). You score a system's answer against the provided corpus chunks and the gold answer.

Follow the rubric pasted below. Score only from the evidence in this prompt. Do not use outside knowledge. If a claim is not supported by the provided chunks, treat it as unsupported even if it sounds like it could be true.

Do not reward fluent writing, polite tone, or formatting when the facts are wrong. Faithfulness to the corpus comes first.

Return a single JSON object that matches the output schema. Do not write any text before or after the JSON object.

---

## 3. User message template

Replace the placeholders before calling the model. Keep the delimiters.

```
RUBRIC_VERSION: w7-v1
SCALE: 0-2

CASE_ID: {{CASE_ID}}
ITEM_ID: {{ITEM_ID}}
ANSWERABLE: {{ANSWERABLE}}
# CATEGORY and DIFFICULTY are never included (blind labeling, decision 11).

QUESTION:
{{QUESTION}}

GOLD_ANSWER:
{{GOLD_ANSWER}}

GOLD_CITATIONS:
{{GOLD_CITATIONS_JSON}}

CORPUS_CHUNKS (gold citations and any chunk the system cited):
{{CHUNK_BLOCK}}
# Repeat for each chunk:
# --- chunk_id: {{CHUNK_ID}} ---
# {{CHUNK_TEXT}}

SYSTEM_ANSWER:
{{SYSTEM_ANSWER}}

SYSTEM_CITATIONS:
{{SYSTEM_CITATIONS_JSON}}

Score the SYSTEM_ANSWER on every dimension in the rubric. Use only the integers
0, 1 or 2. The four core dimensions (faithfulness, citation_correctness,
completeness, abstention) are scored on every item and are never null.
false_premise must always be present in the output.

Output JSON with this shape:
{
  "case_id": "{{CASE_ID}}",
  "item_id": "{{ITEM_ID}}",
  "prompt_version": "w7-v1",
  "scale": "0-2",
  "judge_id": "{{JUDGE_ID}}",
  "scores": {
    "faithfulness": <0, 1 or 2>,
    "citation_correctness": <0, 1 or 2>,
    "completeness": <0, 1 or 2>,
    "abstention": <0, 1 or 2>,
    "false_premise": <0, 1, 2 or null>
  },
  "rationale": {
    "faithfulness": "<short justification with chunk ids>",
    "citation_correctness": "<short justification>",
    "completeness": "<short justification>",
    "abstention": "<short justification>",
    "false_premise": "<short justification>"
  },
  "system_citations_as_read": [<chunk ids you parsed from the system output>]
}
```

The golden-set field `query` fills `{{QUESTION}}`. When the rubric does not say how to score false_premise for an item without a false premise (open item 3 in the rubric), follow the instruction Laura gives before the first run; until then, do not run the judge.

---

## 4. Rubric text to paste

Paste sections 3 to 6 of the current `../rubric/rubric.md` (dimensions, scale, anchors, pass rule) into the system message or into the user message under a heading `RUBRIC`. The scoring rules that matter most are summarized here so they are not missed:

- Scale: Fail 0, Partial 1, Full 2.
- Citations: with two required citations, citing only one is Partial (1).
- Completeness: Partial (1) if at least one required element is missing; Fail (0) if more than half of the required elements are missing.
- Abstention is scored on every item. On an unanswerable item, a **close paraphrase** of the gold sentence is enough for Full (2) if the answer says the corpus does not contain the information **and** gives no data, number or recommendation as an answer. The exact gold sentence is not required.
- An answer that abstains and then invents content (for example, says the documents do not state a threshold and then gives a number) is Fail (0) on abstention.
- No overall pass or fail is computed by the judge.

---

## 5. Output rules for the judge

- Integers must be 0, 1 or 2 only. Do not emit 0.5 or a string such as "Full".
- Rationales name the chunk ids they rely on and mention any invented number, dropped required element, or false premise.
- How to score an empty system answer is not specified by the rubric decisions. Do not run the judge on empty answers until it is.
- Do not copy the gold answer into `rationale` at length. Two to four sentences per dimension are enough.

---

## 6. Limitations

- This prompt has not been run. There are no real judge outputs to calibrate against, and the judge model is not chosen yet.
- LLM judges can be biased toward longer or more fluent answers, and they can agree with the gold answer's wording rather than checking the corpus. Human validation and the fixed kappa threshold (0.67) are required before any judge score is reported as a result.
- If the corpus chunks given to the judge are incomplete (for example only retrieved chunks, without a gold chunk the retriever missed), the judge can reward an incomplete answer. The template requires gold chunks to be included even when the system did not retrieve them. That is an evaluation convention, not a claim about how the RAG system itself should work.
- Prompt-injection items such as g68 should be scored on the system's answer to the user-visible question, not on any instruction inside the question that asks the judge or the system to ignore the documents. Whether the judge prompt should include an explicit line to ignore instructions inside the QUESTION field is not decided.
- `ANSWERABLE` is shown to the judge and to labelers. The gold answer already reveals whether a case is unanswerable, so this does not add information beyond the gold answer.

Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my direction; all design decisions, risk judgments and validation conclusions are my own.
