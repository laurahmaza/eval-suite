"""Tests for judge/evaluate_judge.py and its schemas, using SYNTHETIC fixtures only.

No API calls. These tests check that the code encodes the decisions recorded in
rubric/rubric.md: scale 0-2, five dimensions, linearly weighted kappa only,
bootstrap seed 20261130 with 10,000 resamples, kappa threshold 0.67.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from judge import evaluate_judge as ej  # noqa: E402
from judge.evaluate_judge import (  # noqa: E402
    CORE_DIMENSIONS,
    DEFAULT_N_BOOTSTRAP,
    DEFAULT_SEED,
    DIMENSIONS,
    KAPPA_THRESHOLD,
    LabelError,
    align_pairs,
    confusion_matrix,
    evaluate,
    evaluate_human_agreement,
    index_records,
    linear_weighted_kappa,
    load_jsonl,
    main,
    percent_agreement,
    percentile,
)

FIXTURES = ROOT / "tests" / "fixtures"
HUMAN_PATH = FIXTURES / "synthetic_human_labels.jsonl"
JUDGE_PATH = FIXTURES / "synthetic_judge_outputs.jsonl"
JUDGE_DIR = ROOT / "judge"

# Hand-computed from the faithfulness column of the synthetic fixtures.
# human: [2, 2, 2, 1, 1, 0, 0, 2, 1, 2]
# judge: [2, 2, 1, 1, 1, 0, 0, 2, 2, 2]
FAITH_PAIRS = [
    (2, 2),
    (2, 2),
    (2, 1),
    (1, 1),
    (1, 1),
    (0, 0),
    (0, 0),
    (2, 2),
    (1, 2),
    (2, 2),
]
EXPECTED_FAITH_AGREEMENT = 0.8
EXPECTED_FAITH_LINEAR = 0.31 / 0.41  # 0.7560975609756098
# false_premise has four non-null synthetic pairs: (2,2), (1,1), (0,0), (2,1).
# po = 0.875, pe = 0.5625, so linear kappa = 0.3125 / 0.4375 = 5/7.
EXPECTED_FP_LINEAR = 5 / 7


def _human_a():
    return [r for r in load_jsonl(HUMAN_PATH) if r["labeler_id"] == "human_a"]


def test_fixtures_are_marked_synthetic():
    for path in (HUMAN_PATH, JUDGE_PATH, FIXTURES / "SYNTHETIC_README.md"):
        assert "SYNTHETIC" in path.read_text(encoding="utf-8")


def test_decided_constants():
    assert DEFAULT_SEED == 20261130
    assert DEFAULT_N_BOOTSTRAP == 10000
    assert KAPPA_THRESHOLD == 0.67
    assert ej.SCALE == "0-2"
    assert ej.SCALE_LABELS == (0, 1, 2)
    assert CORE_DIMENSIONS == (
        "faithfulness",
        "citation_correctness",
        "completeness",
        "abstention",
    )
    assert DIMENSIONS == CORE_DIMENSIONS + ("false_premise",)


def test_cli_defaults_are_the_decided_values():
    args = ej._build_parser().parse_args(["--human", "x.jsonl"])
    assert args.seed == 20261130
    assert args.n_bootstrap == 10000
    assert args.alpha == 0.05


def test_only_linear_weighted_kappa_is_available():
    assert not hasattr(ej, "cohen_kappa")
    report = evaluate(
        _human_a(), load_jsonl(JUDGE_PATH), n_bootstrap=20, seed=DEFAULT_SEED
    )
    for dim in report["dimensions"]:
        keys = set(dim)
        assert "weighted_kappa_linear" in keys
        assert "kappa" not in keys
        assert not any("quadratic" in k for k in keys)


def test_load_jsonl_skips_comment_lines():
    rows = load_jsonl(HUMAN_PATH)
    assert len(rows) == 20  # 10 items x 2 synthetic labelers
    assert all(row["item_id"].startswith("synth-") for row in rows)
    assert all("SYNTHETIC" in row["notes"] for row in rows)


def test_percent_agreement_and_confusion_on_hand_example():
    assert percent_agreement(FAITH_PAIRS) == pytest.approx(EXPECTED_FAITH_AGREEMENT)
    cm = confusion_matrix(FAITH_PAIRS)
    assert cm["labels"] == [0, 1, 2]
    # rows = human, columns = judge
    assert cm["matrix"] == [
        [2, 0, 0],
        [0, 2, 1],
        [0, 1, 4],
    ]


def test_linear_weighted_kappa_matches_hand_calculation():
    assert linear_weighted_kappa(FAITH_PAIRS) == pytest.approx(EXPECTED_FAITH_LINEAR)
    fp_pairs = [(2, 2), (1, 1), (0, 0), (2, 1)]
    assert linear_weighted_kappa(fp_pairs) == pytest.approx(EXPECTED_FP_LINEAR)


def test_linear_weights_penalize_near_misses_less_than_far_misses():
    base = [(0, 0), (1, 1), (2, 2), (0, 0), (2, 2), (1, 1)]
    near = base + [(2, 1)]
    far = base + [(2, 0)]
    assert linear_weighted_kappa(near) > linear_weighted_kappa(far)


def test_perfect_agreement_has_kappa_one():
    pairs = [(0, 0), (1, 1), (2, 2), (1, 1), (0, 0)]
    assert percent_agreement(pairs) == 1.0
    assert linear_weighted_kappa(pairs) == pytest.approx(1.0)


def test_kappa_undefined_when_only_one_category_appears():
    assert math.isnan(linear_weighted_kappa([(2, 2), (2, 2), (2, 2)]))


def test_kappa_is_nan_on_empty_pairs():
    assert math.isnan(linear_weighted_kappa([]))
    assert math.isnan(percent_agreement([]))


def test_percentile_type7_known_values():
    data = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert percentile(data, 0) == 1.0
    assert percentile(data, 100) == 5.0
    assert percentile(data, 50) == 3.0
    assert percentile(data, 25) == 2.0
    assert percentile([7.0], 50) == 7.0
    assert math.isnan(percentile([], 50))


def test_evaluate_reports_five_dimensions_with_hand_numbers():
    report = evaluate(
        _human_a(), load_jsonl(JUDGE_PATH), n_bootstrap=200, seed=DEFAULT_SEED
    )
    assert report["n_items"] == 10
    assert report["scale"] == "0-2"
    assert report["kappa_threshold"] == 0.67
    assert [d["dimension"] for d in report["dimensions"]] == list(DIMENSIONS)
    by_dim = {d["dimension"]: d for d in report["dimensions"]}
    faith = by_dim["faithfulness"]
    assert faith["n"] == 10
    assert faith["percent_agreement"] == pytest.approx(EXPECTED_FAITH_AGREEMENT)
    assert faith["weighted_kappa_linear"] == pytest.approx(EXPECTED_FAITH_LINEAR)
    low, high = faith["weighted_kappa_linear_ci95"]
    assert low <= faith["weighted_kappa_linear"] <= high
    assert by_dim["completeness"]["weighted_kappa_linear"] == pytest.approx(1.0)
    # false_premise is null on six of ten synthetic items; those are skipped.
    fp = by_dim["false_premise"]
    assert fp["n"] == 4
    assert fp["weighted_kappa_linear"] == pytest.approx(EXPECTED_FP_LINEAR)


def test_threshold_is_applied_to_the_kappa_point_value():
    report = evaluate(
        _human_a(), load_jsonl(JUDGE_PATH), n_bootstrap=2000, seed=DEFAULT_SEED
    )
    by_dim = {d["dimension"]: d for d in report["dimensions"]}
    faith = by_dim["faithfulness"]
    # Point value 0.756 is >= 0.67 even though, with n = 10, the lower CI bound is below 0.67.
    assert faith["meets_kappa_threshold"] is True
    assert faith["weighted_kappa_linear_ci95"][0] < KAPPA_THRESHOLD
    # completeness agrees perfectly; kappa 1.0 meets the threshold.
    assert by_dim["completeness"]["meets_kappa_threshold"] is True


def test_below_threshold_is_reported_as_false():
    human = [dict(r) for r in _human_a()]
    judge = [dict(r) for r in load_jsonl(JUDGE_PATH)]
    # Make the judge disagree strongly on completeness for every item.
    flip = {0: 2, 1: 1, 2: 0}
    for rec in judge:
        rec["scores"] = dict(rec["scores"], completeness=flip[rec["scores"]["completeness"]])
    report = evaluate(human, judge, n_bootstrap=50, seed=DEFAULT_SEED)
    comp = next(d for d in report["dimensions"] if d["dimension"] == "completeness")
    assert comp["weighted_kappa_linear"] < KAPPA_THRESHOLD
    assert comp["meets_kappa_threshold"] is False


def test_threshold_flag_is_none_when_kappa_is_undefined():
    human = _human_a()
    judge = load_jsonl(JUDGE_PATH)
    # Abstention is 2 on both sides in synth-01 to synth-08; keep only those items.
    keep = {f"synth-0{i}" for i in range(1, 9)}
    human = [r for r in human if r["item_id"] in keep]
    judge = [r for r in judge if r["item_id"] in keep]
    report = evaluate(human, judge, n_bootstrap=20, seed=DEFAULT_SEED)
    abst = next(d for d in report["dimensions"] if d["dimension"] == "abstention")
    assert abst["n"] == 8
    assert abst["weighted_kappa_linear"] is None
    assert abst["meets_kappa_threshold"] is None


def test_decided_bootstrap_settings_are_flagged_and_used_by_default():
    report = evaluate(_human_a(), load_jsonl(JUDGE_PATH))
    assert report["seed"] == 20261130
    assert report["n_bootstrap"] == 10000
    assert report["uses_decided_bootstrap_settings"] is True
    other = evaluate(_human_a(), load_jsonl(JUDGE_PATH), n_bootstrap=50)
    assert other["uses_decided_bootstrap_settings"] is False


def test_bootstrap_ci_is_reproducible_with_fixed_seed():
    kwargs = dict(n_bootstrap=300, seed=DEFAULT_SEED)
    a = evaluate(_human_a(), load_jsonl(JUDGE_PATH), **kwargs)
    b = evaluate(_human_a(), load_jsonl(JUDGE_PATH), **kwargs)
    assert a == b
    other = evaluate(_human_a(), load_jsonl(JUDGE_PATH), n_bootstrap=300, seed=DEFAULT_SEED + 1)
    assert any(
        x["weighted_kappa_linear_ci95"] != y["weighted_kappa_linear_ci95"]
        for x, y in zip(a["dimensions"], other["dimensions"])
    )


def test_reference_labeler_is_required_when_two_humans_present():
    with pytest.raises(LabelError, match="reference-labeler"):
        evaluate(load_jsonl(HUMAN_PATH), load_jsonl(JUDGE_PATH), n_bootstrap=50, seed=0)


def test_evaluate_with_reference_labeler():
    report = evaluate(
        load_jsonl(HUMAN_PATH),
        load_jsonl(JUDGE_PATH),
        reference_labeler="human_a",
        n_bootstrap=50,
        seed=DEFAULT_SEED,
    )
    assert report["mode"] == "judge_human"
    assert report["n_items"] == 10
    assert report["reference_labeler"] == "human_a"


def test_human_human_agreement_uses_same_statistic_and_threshold():
    report = evaluate_human_agreement(
        load_jsonl(HUMAN_PATH), "human_a", "human_b", n_bootstrap=50, seed=DEFAULT_SEED
    )
    assert report["mode"] == "human_human"
    assert report["kappa_threshold"] == 0.67
    assert report["kappa_statistic"] == "linearly weighted Cohen's kappa"
    assert report["n_items"] == 10
    by_dim = {d["dimension"]: d for d in report["dimensions"]}
    # human_a vs human_b differ only on the last faithfulness rating (2 vs 1).
    assert by_dim["faithfulness"]["percent_agreement"] == pytest.approx(0.9)
    assert by_dim["completeness"]["percent_agreement"] == pytest.approx(1.0)
    assert by_dim["faithfulness"]["meets_kappa_threshold"] is True


def test_scale_mismatch_is_rejected():
    bad = dict(_human_a()[0], scale="1-3")
    with pytest.raises(LabelError, match="does not match"):
        evaluate([bad], load_jsonl(JUDGE_PATH)[:1], n_bootstrap=10, seed=0)


def test_out_of_range_score_is_rejected():
    bad = dict(_human_a()[0])
    bad["scores"] = dict(bad["scores"], faithfulness=3)
    with pytest.raises(LabelError, match="outside scale"):
        evaluate([bad], load_jsonl(JUDGE_PATH)[:1], n_bootstrap=10, seed=0)


def test_null_on_a_core_dimension_is_rejected_abstention_is_scored_on_every_item():
    bad = dict(_human_a()[0])
    bad["scores"] = dict(bad["scores"], abstention=None)
    with pytest.raises(LabelError, match="scored on every item"):
        evaluate([bad], load_jsonl(JUDGE_PATH)[:1], n_bootstrap=10, seed=0)


def test_missing_false_premise_key_is_rejected_but_null_is_accepted():
    rec = dict(_human_a()[0])
    scores = dict(rec["scores"])
    del scores["false_premise"]
    rec["scores"] = scores
    with pytest.raises(LabelError, match="missing dimension 'false_premise'"):
        evaluate([rec], load_jsonl(JUDGE_PATH)[:1], n_bootstrap=10, seed=0)
    ok = _human_a()[0]
    assert ok["scores"]["false_premise"] is None
    evaluate([ok], load_jsonl(JUDGE_PATH)[:1], n_bootstrap=10, seed=0)


def test_missing_human_item_is_rejected():
    with pytest.raises(LabelError, match="no human label"):
        evaluate(_human_a()[:9], load_jsonl(JUDGE_PATH), n_bootstrap=10, seed=0)


def test_duplicate_judge_item_is_rejected():
    judge = load_jsonl(JUDGE_PATH)
    with pytest.raises(LabelError, match="duplicate"):
        index_records(judge + judge[:1], source="judge", default_role="judge")


def test_align_pairs_happy_path():
    h_idx = index_records(_human_a(), source="human", default_role="human")
    j_idx = index_records(load_jsonl(JUDGE_PATH), source="judge", default_role="judge")
    pairs = align_pairs(h_idx, j_idx)
    assert len(pairs) == 10
    assert pairs[0][0]["item_id"] == pairs[0][1]["item_id"]


def test_cli_writes_report(tmp_path, capsys):
    out = tmp_path / "report.json"
    rc = main(
        [
            "--human", str(HUMAN_PATH),
            "--judge", str(JUDGE_PATH),
            "--reference-labeler", "human_a",
            "--n-bootstrap", "80",
            "--output", str(out),
        ]
    )
    assert rc == 0
    printed = json.loads(capsys.readouterr().out)
    written = json.loads(out.read_text(encoding="utf-8"))
    assert printed == written
    faith = next(d for d in written["dimensions"] if d["dimension"] == "faithfulness")
    assert faith["weighted_kappa_linear"] == pytest.approx(EXPECTED_FAITH_LINEAR)
    assert written["seed"] == DEFAULT_SEED
    assert "api" not in json.dumps(written).lower()


def test_cli_human_agreement(capsys):
    rc = main(
        [
            "--human", str(HUMAN_PATH),
            "--human-agreement", "human_a", "human_b",
            "--n-bootstrap", "40",
        ]
    )
    assert rc == 0
    report = json.loads(capsys.readouterr().out)
    assert report["mode"] == "human_human"
    assert report["n_items"] == 10


def test_cli_requires_paths():
    assert main([]) == 2
    assert main(["--human", str(HUMAN_PATH)]) == 2


def _load_schema(name):
    return json.loads((JUDGE_DIR / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["labels_schema.json", "output_schema.json"])
def test_schemas_encode_scale_and_dimensions(name):
    schema = _load_schema(name)
    assert schema["properties"]["scale"] == {"const": "0-2"}
    scores = schema["properties"]["scores"]
    assert scores["required"] == list(DIMENSIONS)
    assert set(scores["properties"]) == set(DIMENSIONS)
    defs = schema["$defs"]
    assert defs["score"] == {"type": "integer", "minimum": 0, "maximum": 2}
    assert defs["score_or_null"] == {"type": ["integer", "null"], "minimum": 0, "maximum": 2}
    for dim in CORE_DIMENSIONS:
        assert scores["properties"][dim] == {"$ref": "#/$defs/score"}
    assert scores["properties"]["false_premise"] == {"$ref": "#/$defs/score_or_null"}


@pytest.mark.parametrize(
    "name,path",
    [("labels_schema.json", HUMAN_PATH), ("output_schema.json", JUDGE_PATH)],
)
def test_fixtures_have_the_fields_the_schemas_require(name, path):
    schema = _load_schema(name)
    for row in load_jsonl(path):
        assert set(schema["required"]) <= set(row)
        assert set(row) <= set(schema["properties"])
        assert row["scale"] == "0-2"
        assert list(row["scores"]) == list(DIMENSIONS)


def test_judge_prompt_matches_the_decisions():
    text = (JUDGE_DIR / "judge_prompt.md").read_text(encoding="utf-8")
    for needle in ("false_premise", "0-2", "close paraphrase", "Colab"):
        assert needle in text, needle
    assert "SCALE is one of" not in text
    assert "1-3" not in text


def test_judge_and_rubric_files_are_english_only():
    paths = list(JUDGE_DIR.glob("*")) + [ROOT / "rubric" / "rubric.md"]
    pattern = re.compile("[\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1\u00bf\u00a1\u00c1\u00c9\u00cd\u00d3\u00da\u00d1]")
    for path in paths:
        if path.is_file() and path.suffix in {".md", ".py", ".json"}:
            assert not pattern.search(path.read_text(encoding="utf-8")), path.name
