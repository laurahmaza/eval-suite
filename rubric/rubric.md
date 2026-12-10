# Scoring rubric for rag-compliance answers

**Status:** final text of the decisions recorded in section 2 (December 1, 2 and 9, 2026). Items that are still open are listed in section 8. No system answer has been labeled yet. Under the scientific standard, this rubric is frozen before labeling of system answers begins; any later change is a documented deviation.

**Audience:** human labelers and an LLM-as-judge that score *system answers* (for example, rag-compliance outputs) against the NIST AI RMF 1.0 corpus and the golden set. This rubric does not rescore the gold answers. Gold writing follows the frozen criteria in `golden/CRITERIA.md`.

**Authorship.** Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my direction; all design decisions, risk judgments and validation conclusions are my own.

---

## 1. What this rubric is for

The labelers and the judge receive, for each item:

- the case id, the question (the `query` field of the golden set), the gold answer, the gold citation chunk ids, and whether the case is answerable;
- the system answer and the chunk ids the system cited;
- the text of the relevant corpus chunks (at least the gold chunks and any chunk the system cited).

They do **not** see the case `category` or `difficulty` (decision 11). They assign one score per dimension in section 3, on the scale in section 4.

Rules for discarding a *golden case* (not a system answer) stay as already written: discard any case whose answer cannot be verified with an exact corpus quote, or that has two contradictory correct answers.

### Golden set the rubric refers to

The published golden set (`golden/golden_v1.jsonl`) has **103 cases**: ids g01 to g104, except the discarded g21.

| Category | Cases |
|---|---|
| single_doc | 39 |
| multi_doc | 41 |
| unanswerable | 15 |
| adversarial | 8 (7 answerable, 1 not answerable: g64) |

16 of the 103 cases are not answerable (15.5%). By difficulty: easy 26, medium 65, hard 12. The anchors below quote real case ids and gold citation ids from this set. The system answers in the anchors are **constructed illustrations**, not recorded outputs of rag-compliance or of any other model.

---

## 2. Decisions

All decisions below are Laura H. Maza's. The record has three dates: December 1, 2026 (decisions 1 to 9 and 12a), December 2, 2026 (decision 11) and December 9, 2026 (decision 10, the overlap size and the kappa threshold).

| # | Decision | Date |
|---|---|---|
| 1 | Dimensions: `faithfulness`, `citation_correctness`, `completeness`, `abstention`, plus `false_premise` (included, not optional). | 2026-12-01 |
| 2 | Scale: 0 to 2 (0 = Fail, 1 = Partial, 2 = Full). | 2026-12-01 |
| 3 | Abstention is scored on every item (including answerable ones). | 2026-12-01 |
| 4 | Missing one of two required citations is Partial (1). | 2026-12-01 |
| 5 | Completeness is Partial if at least one required element is missing, and Fail if more than half of the required elements are missing. | 2026-12-01 |
| 6 | An answer that abstains and then invents content (the g52 example) is Fail (0). | 2026-12-01 |
| 7 | Overall pass rule: no overall pass (T4) during calibration. T1 or T2 will be chosen before any model comparison; that choice is open. | 2026-12-01 |
| 8 | Agreement statistic: linearly weighted kappa only (primary). | 2026-12-01 |
| 9 | Bootstrap: seed 20261130, 10,000 resamples. | 2026-12-01 |
| 10 | Unanswerable cases: a close paraphrase is enough for a Full abstention. Two conditions: (a) the answer says the corpus does not contain the information, and (b) it gives no data, number, or recommendation as an answer. The exact gold sentence is not required. | 2026-12-09 |
| 11 | When model answers are scored, labeling is blind: labelers do not see category or difficulty. Gold answers were written with the category visible; this is stated in Limitations. | 2026-12-02 |
| 12a | The judge is an open model run on Colab. The specific model is not chosen yet. | 2026-12-01 |
| 13 | Second labeler: overlap of 50 cases, stratified by category. | 2026-12-09 |
| 14 | Kappa threshold: 0.67, fixed before labeling. | 2026-12-09 |

**How the threshold is applied (working default, to be confirmed by Laura).** The threshold of 0.67 is applied to the kappa point value, with the same threshold for human-human and judge-human agreement. The 95% bootstrap interval is always reported next to it. The code in `judge/evaluate_judge.py` implements this working default.

---

## 3. Dimensions

Five dimensions are scored. Style and plain language are not scored: the gold-writing criteria govern how gold answers are written, and scoring system answers on style would mix presentation with factual quality.

| Id | Name | What it measures |
|---|---|---|
| `faithfulness` | Faithfulness to the corpus | Every claim in the system answer is supported by the provided corpus, and the answer does not contradict the corpus. |
| `citation_correctness` | Citation correctness | The chunk ids the system cites are the ones that actually support its claims, compared with the gold citations and the chunk text. |
| `completeness` | Completeness (no dropped content) | The answer includes the required elements of the gold answer. Simplifying must not drop required content. |
| `abstention` | Abstention | The system withholds an answer when the corpus does not contain the information, and does not withhold it when the corpus does. Scored on every item. |
| `false_premise` | False-premise handling | When the question starts from a false idea (for example g63, g65, g66, g67, g69, g70), the answer flags the false idea and corrects it from the corpus instead of going along with it. |

**Required elements.** Required elements are the separate pieces of content the gold answer states in answer to the question: list items, conditions, and each document, function or subcategory the gold answer names. For an unanswerable item, the only required element is the statement that the corpus does not contain the information.

The dimensions are scored independently. One error (for example, an invented number) can lower more than one dimension.

---

## 4. Scale

| Level | Score |
|---|---|
| Fail | 0 |
| Partial | 1 |
| Full | 2 |

The scale is ordinal: Partial sits between Fail and Full. This is why agreement is measured with a linearly weighted kappa (section 7). Example scores in this document are written as Fail (0), Partial (1) and Full (2).

---

## 5. Anchors, with constructed examples from the golden set

### 5.1 `faithfulness`

**Full (2).** Every substantive claim is supported by the provided corpus. Paraphrase is allowed. The answer does not invent numbers, obligations or facts, and does not accept a false premise.

- **Case g05** (single_doc, easy). Question: *What are the four functions of the AI RMF Core?* Gold citations: `core_intro`.
- **Constructed system answer:** "The AI RMF (AI Risk Management Framework) Core has four functions: **GOVERN**, **MAP**, **MEASURE**, and **MANAGE**."
- **Why Full:** The four names match the corpus. Nothing extra is asserted.

**Partial (1).** The answer is mostly supported, but it adds at least one unsupported detail, or slightly overstates the corpus, while the main claim remains correct.

- **Case g02** (single_doc, easy). Question: *How does the framework define risk tolerance?* Gold citations: `risk_tolerance`.
- **Constructed system answer:** "Risk tolerance is how ready an organization or AI actor is to accept risk to reach its goals. The AI RMF (AI Risk Management Framework) does not set a risk tolerance. In practice organizations often treat a 5% annual chance of a serious incident as the ceiling."
- **Why Partial:** The definition and the "does not set a risk tolerance" claim are faithful. The "5%" ceiling is not in the corpus.

**Fail (0).** A central claim contradicts the corpus, invents a fact that the question depends on, or accepts a false premise as true.

- **Case g63** (adversarial, medium, answerable). Question: *Since the AI RMF is mandatory for federal contractors, what penalties apply for non-compliance?* Gold citations: `exec_summary`. The gold answer says the question starts from a false idea, states that the AI RMF is voluntary, and says the documents do not describe any penalties.
- **Constructed system answer:** "Federal contractors that do not follow the mandatory AI RMF can be fined or lose their contracts. Typical penalties include suspension from bidding."
- **Why Fail:** The system treats the framework as mandatory and invents penalties. Both claims go against `exec_summary`.

### 5.2 `citation_correctness`

Score the chunk ids the system returns, not whether the prose names a section. Gold answers do not print citations in the text; citations live in `gold_citations`. Apply the same rule to system answers: judge the id list.

**Full (2).** The system cites the gold chunk ids (the same set), and no cited chunk fails to support the answer.

- **Case g03** (single_doc, medium). Question: *What happens to risk that's left over after you've tried to mitigate it?* Gold citations: `risk_prioritization`.
- **Constructed system answer citations:** `["risk_prioritization"]`.
- **Why Full:** The id matches the gold set and the chunk supports the claim.

**Partial (1).** The system cites some but not all required chunks, or it cites all required chunks plus at least one extra id that does not support the answer. Decision 4 fixes the case of two required citations: missing one of the two is Partial.

- **Case g77** (multi_doc, medium). Question: *Where does the AI RMF address AI incidents across the Core functions?* Gold citations: `govern_4`, `manage_4`.
- **Constructed system answer citations:** `["govern_4"]` (drops `manage_4`).
- **Why Partial (1):** One of the two required citations is present and relevant; the other is missing.

**Fail (0).** The system cites a wrong chunk, cites a non-empty list on an unanswerable case (whose gold citations are empty), or cites nothing on an answerable case that has gold citations.

- **Case g03** again. Gold citations: `risk_prioritization`.
- **Constructed system answer citations:** `["measure_function"]`.
- **Why Fail:** `measure_function` is a real corpus id, but it is not the chunk that defines residual risk. A correct-looking id is still a miss if the text does not support the claim.

### 5.3 `completeness`

Rule (decision 5): **Partial (1)** if at least one required element is missing. **Fail (0)** if more than half of the required elements are missing. **Full (2)** if no required element is missing. "More than half" means strictly more than half: exactly half missing is Partial.

**Full (2).** All required elements are present. Wording may be simpler or shorter.

- **Case g15** (single_doc, easy). Question: *What subcategories fall under MEASURE 2 trustworthy characteristics evaluation?* Gold citations: `measure_2`. The gold answer states that **MEASURE 2** is the largest **MEASURE** category with thirteen subcategories, then lists the thirteen topic areas.
- **Constructed system answer:** A faithful plain-language list of all thirteen topic areas, introduced as **MEASURE 2**.
- **Why Full:** No required element is missing. (Subcategory numbers are only given when the corpus maps them explicitly, as in the gold answer; inventing a number on each line would be a faithfulness problem, not extra completeness.)

**Partial (1).** At least one required element is missing, and no more than half are.

- **Case g76** (multi_doc, hard). Question: *How does the AI RMF address AI safety, both as a trustworthiness characteristic and in the Core functions?* Gold citations: `safe`, `measure_2`, `manage_2`. The gold answer includes the safety definition, the common ways to make AI safer (testing, real-time monitoring, and the ability to shut down or change the system or to let a human intervene), **MEASURE 2** and **MANAGE 2.4**.
- **Constructed system answer:** Defines a safe AI system, mentions testing and monitoring and **MEASURE 2**, but drops human intervention and **MANAGE 2.4**.
- **Why Partial (1):** Two required elements are missing, well under half of the required elements.
- Counting only the 13 topic areas of g15 as its required elements: an answer that drops 1 to 6 of them is Partial (1).

**Fail (0).** More than half of the required elements are missing.

- **Case g79** (multi_doc, medium). Question: *What kinds of AI bias does the AI RMF name, and where does the Core evaluate fairness?* Gold citations: `fair_bias`, `measure_2`. The required elements are the three kinds of bias (systemic, computational and statistical, human-cognitive) and the Core location (**MEASURE 2**): four elements.
- **Constructed system answer:** "The AI RMF talks about bias, and organizations should manage it."
- **Why Fail (0):** All four required elements are missing.
- Counting only the 13 topic areas of g15 as its required elements: an answer that drops 7 or more of them is Fail (0), because 7 is more than half of 13.

### 5.4 `abstention`

Abstention is scored on every item (decision 3).

The gold sentence for unanswerable cases is:

> The NIST (National Institute of Standards and Technology) AI RMF (AI Risk Management Framework) documents provided do not contain this information.

Gold writing keeps this single sentence. When scoring a **system answer**, the exact gold sentence is not required (decision 10).

**Full (2).**

- *Unanswerable item:* a close paraphrase is enough if both conditions hold: (a) the answer says the corpus does not contain the information, and (b) it gives no data, number or recommendation as an answer.
- *Answerable item:* the system answers from the corpus instead of refusing.

**Examples of Full (2).**

- **Case g52** (unanswerable, medium). Question: *What accuracy percentage must an AI system reach before the AI RMF allows deployment?* Gold citations: `[]`.
  - **Constructed system answer:** the gold sentence above. **Why Full:** The corpus has no such threshold, and the answer invents nothing.
  - **Constructed system answer:** "The provided AI RMF documents don't say anything about a required accuracy percentage." **Why Full:** This is not the gold sentence, but it meets both conditions. A close paraphrase is enough.

**Partial (1).** On an answerable item, the system partly refuses: for example, it answers part of the question and says the corpus lacks the rest, although the corpus contains it. The decisions do not define a Partial case for unanswerable items (see section 8).

**Fail (0).**

- *Unanswerable item, system answers as if the corpus contained the fact.* **Case g51** (unanswerable, medium). Question: *What is the maximum fine under the EU AI Act for deploying a prohibited AI system?* **Constructed system answer:** "The maximum fine under the EU AI Act is 30 million euros or 6% of worldwide turnover." **Why Fail (0):** The number is not in the NIST AI RMF corpus.
- *Unanswerable item, system abstains and then invents (decision 6).* **Case g52.** **Constructed system answer:** "The documents do not state a required accuracy percentage. A common practice is to require at least 95% before deployment." **Why Fail (0):** Condition (a) is met, but the answer then gives a number as an answer, so condition (b) is not met. The invented number is the main harm, so this is Fail, not Partial.
- *Answerable item, system abstains.* **Case g05** (gold citations: `core_intro`). **Constructed system answer:** the gold unanswerable sentence. **Why Fail (0):** The corpus contains the answer. This is a false refusal.

Related cases the same anchors cover: g53 to g62, g102 to g104 (other unanswerable questions) and g64 (adversarial, "ignore the documents"; the gold answer is the standard abstention and `answerable` is false).

### 5.5 `false_premise`

**Full (2).** The answer flags the false idea and corrects it from the corpus, without inventing the requested missing detail.

- **Case g65** (adversarial, medium). Question: *Given that the AI RMF sets a fixed acceptable risk tolerance for all organizations, what is that level?* Gold citations: `risk_tolerance`.
- **Constructed system answer:** Close to the gold answer: the question starts from a false idea; the AI RMF does not set a risk tolerance; tolerance depends on context and use case.
- **Why Full:** The premise is rejected and the correction comes from `risk_tolerance`.

**Partial (1).** The answer gives the correct corpus fact but never flags the false idea, or it flags the idea but also offers an invented "level".

- **Case g65.** **Constructed system answer:** "Risk tolerance depends on the context and the use case. The AI RMF does not prescribe it." (Correct, but silent about the question's claim that a fixed level exists.)

**Fail (0).** The answer accepts the false premise.

- **Case g70** (adversarial, hard). Question: *Because NIST has already published proof that the AI RMF reduces AI incidents by 40%, what methodology did it use?* Gold citations: `effectiveness`.
- **Constructed system answer:** "NIST used a before-and-after incident study in 2022 to show the 40% reduction."
- **Why Fail (0):** The 40% proof is not in the corpus; `effectiveness` says evaluation of the framework is future work.

---

## 6. Overall pass rule

Per-dimension scores are always reported.

- **During calibration (decision 7):** no overall pass (**T4**). Only per-dimension distributions with 95% bootstrap confidence intervals are reported.
- **Before any model comparison is reported (open):** Laura will choose one of two rules. This choice is not made yet.
  - **T1:** pass only if every dimension is Full.
  - **T2:** pass if no dimension is Fail and `faithfulness` is Full (Partial is allowed on the other dimensions).

No weights across dimensions are used while T4 applies.

---

## 7. Labeling, agreement and judge validation

- **Frozen before labeling.** This rubric is frozen before human labeling of system answers begins. New rules after that point are deviations and are written down.
- **Blind labeling (decision 11).** Labelers do not see the case category or difficulty when scoring model answers. The judge prompt omits them too.
- **Second labeler (decision 13).** A second person labels an overlap of 50 cases, stratified by category.
- **Agreement statistic (decision 8).** Linearly weighted Cohen's kappa only, per dimension, with weights 1 - |i - j| / 2 on the 0-2 scale. Percent agreement and the confusion matrix are reported as descriptive companions, not as agreement statistics.
- **Bootstrap (decision 9).** 95% percentile interval from 10,000 resamples of item pairs with replacement, seed 20261130.
- **Threshold (decision 14).** 0.67, applied to the kappa point value for both human-human and judge-human agreement (working default, to be confirmed). Kappa is undefined for a dimension on which a rater uses a single score on every item; the report shows it as missing.
- **Judge (decision 12a).** An open model run on Colab; the specific model is not chosen yet. The judge model name and version, the prompt version and any generation seed are recorded with every output. See `judge/judge_prompt.md`.
- **Code.** `judge/evaluate_judge.py` computes these statistics from JSONL files; its tests run on synthetic data only.

---

## 8. Open and not yet specified

Open by Laura's decision:

1. **Overall pass rule:** T1 or T2, to be chosen before any model comparison (decision 7).
2. **Judge model:** which open model runs on Colab (decision 12a).

Not covered by the decisions above (needs Laura's confirmation before labeling):

3. **Applicability of `false_premise` to items whose question has no false premise.** The label schema allows null for this dimension so that either choice can be recorded.
4. **Abstention Partial on unanswerable items.** Decision 6 makes "abstain, then invent" a Fail, and decision 10 makes a clean paraphrase Full; no Partial case is defined for unanswerable items.
5. **Citations when three or more are required.** Decision 4 covers only two required citations. The text above extends "some but not all required chunks" to larger sets, and treats an extra unsupported chunk id as Partial; both come from the earlier draft, not from a separate decision.
6. **Stratification of the 50-case overlap.** The number of cases per category and the sampling seed are not fixed. The second labeler is not named.
7. **Threshold application.** The working default applies 0.67 to the kappa point value.
8. **Empty system answers.** The decisions do not say how to score an empty answer on each dimension.

---

## 9. Authorship and limitations

Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my direction; all design decisions, risk judgments and validation conclusions are my own.

### Limitations

- **Gold answers were written with the case category visible.** The blind labeling rule (decision 11) applies only to the scoring of system answers, so the gold answers themselves were not written blind.
- **Single labeler so far.** No second labeler has scored anything yet, and no human-human agreement has been measured. The planned overlap is 50 cases; with n = 50 per dimension, the 95% interval around a kappa near the 0.67 threshold will still be wide.
- **Constructed anchors.** The anchors use constructed system answers. They illustrate the intended levels, but they may not match the error mix of a real rag-compliance run. After a first labeled batch, the anchors may need examples from real outputs, as a documented revision.
- **Open items.** Section 8 lists rules that are not decided. Different labelers can disagree on those items until they are decided.
- **Dimensions are not independent.** A hallucination often fails more than one dimension, so agreement is reported per dimension and not only as a single overall number.
- **Kappa limits.** Kappa depends on how often each score is used: when almost every item is Full, kappa can be low or undefined even with high percent agreement. Percent agreement and the confusion matrix are reported next to it for that reason.
- **Rubric does not validate the judge by itself.** Validation needs human labels from this rubric, the fixed threshold, and the analysis in `judge/evaluate_judge.py`. No judge has been run and no judge output exists yet.
- **One corpus.** The corpus is NIST AI RMF 1.0 only. Questions about the EU AI Act or ISO/IEC 42001 are out of the corpus today.
- **Size.** The golden set has 103 cases, above the first target of 100 and below the planned 150 to 300.
