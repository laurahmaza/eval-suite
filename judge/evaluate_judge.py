"""
Agreement between an LLM-as-judge and human labels, or between two human
labelers, for eval-suite. No model API is called.

Decisions encoded here (Laura H. Maza, December 1 and 9, 2026; see rubric/rubric.md):

* Scale: 0-2 only (0 = Fail, 1 = Partial, 2 = Full).
* Dimensions: faithfulness, citation_correctness, completeness, abstention and
  false_premise. The first four are scored on every item (no nulls, including
  abstention). false_premise must be present in every record; its value may be
  null because applicability to items without a false premise is not yet
  specified in the rubric.
* Agreement statistic: linearly weighted Cohen's kappa only. No unweighted or
  quadratically weighted kappa is computed.
* Bootstrap: seed 20261130, 10,000 resamples, 95% percentile interval.
* Pre-registered kappa threshold: 0.67. Working default (to be confirmed by
  Laura): it is applied to the kappa point value, with the same threshold for
  human-human and judge-human agreement. The confidence interval is reported
  next to it.

Built with AI-assisted tooling (Cursor, ChatGPT and an AI assistant) under my
direction; all design decisions, risk judgments and validation conclusions are
my own.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

# Decided values.
DEFAULT_SEED = 20261130
DEFAULT_N_BOOTSTRAP = 10000
DEFAULT_ALPHA = 0.05  # 95% interval
KAPPA_THRESHOLD = 0.67
SCALE = "0-2"
SCALE_LABELS = (0, 1, 2)  # Fail, Partial, Full
CORE_DIMENSIONS = (
    "faithfulness",
    "citation_correctness",
    "completeness",
    "abstention",
)
DIMENSIONS = CORE_DIMENSIONS + ("false_premise",)
NULLABLE_DIMENSIONS = ("false_premise",)


class LabelError(ValueError):
    """Raised when a labels or judge file cannot be used."""


@dataclass(frozen=True)
class Interval:
    low: float
    high: float

    def as_list(self) -> list[float | None]:
        return [_json_num(self.low), _json_num(self.high)]


@dataclass
class DimensionReport:
    dimension: str
    n: int
    percent_agreement: float | None
    weighted_kappa_linear: float | None
    weighted_kappa_linear_ci95: Interval | None
    bootstrap_undefined_resamples: int
    meets_kappa_threshold: bool | None
    confusion_matrix: dict[str, Any]
    labels: list[int]


def _json_num(value: float | None) -> float | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return float(value)


def load_jsonl(path: Path | str) -> list[dict[str, Any]]:
    path = Path(path)
    rows: list[dict[str, Any]] = []
    text = path.read_text(encoding="utf-8")
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise LabelError(f"{path}:{lineno}: invalid JSON ({exc})") from exc
        if not isinstance(obj, dict):
            raise LabelError(f"{path}:{lineno}: expected a JSON object")
        rows.append(obj)
    return rows


def _require(record: Mapping[str, Any], key: str, where: str) -> Any:
    if key not in record:
        raise LabelError(f"{where}: missing field {key!r}")
    return record[key]


def _score_map(record: Mapping[str, Any], where: str) -> dict[str, int | None]:
    scores = _require(record, "scores", where)
    if not isinstance(scores, dict):
        raise LabelError(f"{where}: scores must be an object")
    out: dict[str, int | None] = {}
    for name, raw in scores.items():
        if raw is None:
            out[name] = None
            continue
        if isinstance(raw, bool) or not isinstance(raw, int):
            raise LabelError(f"{where}: score {name!r} must be an integer or null")
        out[name] = raw
    return out


def index_records(
    records: Sequence[Mapping[str, Any]],
    *,
    source: str,
    default_role: str,
) -> dict[tuple[str, str, str], dict[str, Any]]:
    """Index by (item_id, labeler_id, role). item_id falls back to case_id."""
    indexed: dict[tuple[str, str, str], dict[str, Any]] = {}
    for i, rec in enumerate(records, start=1):
        where = f"{source} record {i}"
        case_id = str(_require(rec, "case_id", where))
        item_id = str(rec.get("item_id") or case_id)
        role = str(rec.get("labeler_role") or default_role)
        if default_role == "judge":
            labeler_id = str(rec.get("judge_id") or rec.get("labeler_id") or "judge")
        else:
            labeler_id = str(_require(rec, "labeler_id", where))
        key = (item_id, labeler_id, role)
        if key in indexed:
            raise LabelError(f"{where}: duplicate item for {key}")
        indexed[key] = {
            "case_id": case_id,
            "item_id": item_id,
            "labeler_id": labeler_id,
            "labeler_role": role,
            "scale": rec.get("scale"),
            "scores": _score_map(rec, where),
            "raw": rec,
        }
    return indexed


def validate_records(records: Sequence[Mapping[str, Any]]) -> None:
    """Check scale 0-2, the five dimensions, and the no-null rule.

    The four core dimensions (abstention included) must be present and
    non-null on every item. false_premise must be present; it may be null.
    """
    allowed = set(SCALE_LABELS)
    for rec in records:
        where = f"item {rec['item_id']!r} ({rec['labeler_id']})"
        rec_scale = rec.get("scale")
        if rec_scale is not None and rec_scale != SCALE:
            raise LabelError(
                f"{where}: record scale {rec_scale!r} does not match the decided scale {SCALE!r}"
            )
        for name in DIMENSIONS:
            if name not in rec["scores"]:
                raise LabelError(f"{where}: missing dimension {name!r}")
        for name in CORE_DIMENSIONS:
            if rec["scores"][name] is None:
                raise LabelError(
                    f"{where}: {name} is null; the four core dimensions are scored on every item"
                )
        for name, value in rec["scores"].items():
            if value is None:
                continue
            if value not in allowed:
                raise LabelError(
                    f"{where}: score {name}={value} is outside scale {SCALE} {sorted(allowed)}"
                )


def align_pairs(
    human_index: Mapping[tuple[str, str, str], dict[str, Any]],
    judge_index: Mapping[tuple[str, str, str], dict[str, Any]],
    *,
    reference_labeler: str | None = None,
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Pair each judge record with one human label on the same item_id."""
    humans = [v for k, v in human_index.items() if k[2] == "human"]
    if reference_labeler is not None:
        humans = [h for h in humans if h["labeler_id"] == reference_labeler]
        if not humans:
            raise LabelError(f"no human labels for reference_labeler={reference_labeler!r}")
    humans_by_item: dict[str, list[dict[str, Any]]] = {}
    for h in humans:
        humans_by_item.setdefault(h["item_id"], []).append(h)

    judges = [v for k, v in judge_index.items() if k[2] == "judge"] or list(judge_index.values())
    pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    missing: list[str] = []
    ambiguous: list[str] = []
    for j in judges:
        item_id = j["item_id"]
        matches = humans_by_item.get(item_id, [])
        if not matches:
            missing.append(item_id)
            continue
        if len(matches) > 1 and reference_labeler is None:
            ambiguous.append(item_id)
            continue
        pairs.append((matches[0], j))
    if missing:
        raise LabelError("no human label for item_id(s): " + ", ".join(sorted(set(missing))))
    if ambiguous:
        raise LabelError(
            "several human labelers scored item_id(s) "
            + ", ".join(sorted(set(ambiguous)))
            + "; pass --reference-labeler"
        )
    return pairs


def align_human_pair(
    human_index: Mapping[tuple[str, str, str], dict[str, Any]],
    labeler_a: str,
    labeler_b: str,
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    by_item_a = {r["item_id"]: r for r in human_index.values() if r["labeler_id"] == labeler_a}
    by_item_b = {r["item_id"]: r for r in human_index.values() if r["labeler_id"] == labeler_b}
    shared = sorted(set(by_item_a) & set(by_item_b))
    if not shared:
        raise LabelError(f"no overlapping items between {labeler_a!r} and {labeler_b!r}")
    return [(by_item_a[i], by_item_b[i]) for i in shared]


def paired_scores(
    pairs: Sequence[tuple[Mapping[str, Any], Mapping[str, Any]]],
    dimension: str,
) -> list[tuple[int, int]]:
    """Score pairs for one dimension. Items where either side is null are skipped."""
    out: list[tuple[int, int]] = []
    for left, right in pairs:
        a = left["scores"].get(dimension)
        b = right["scores"].get(dimension)
        if a is None or b is None:
            continue
        out.append((int(a), int(b)))
    return out


def percent_agreement(pairs: Sequence[tuple[int, int]]) -> float:
    if not pairs:
        return float("nan")
    return sum(1 for a, b in pairs if a == b) / len(pairs)


def confusion_matrix(
    pairs: Sequence[tuple[int, int]],
    labels: Sequence[int] = SCALE_LABELS,
) -> dict[str, Any]:
    labels = list(labels)
    index = {lab: i for i, lab in enumerate(labels)}
    matrix = [[0 for _ in labels] for _ in labels]
    for a, b in pairs:
        if a in index and b in index:
            matrix[index[a]][index[b]] += 1
    return {"labels": labels, "matrix": matrix, "row": "human_or_left", "column": "judge_or_right"}


def linear_weighted_kappa(
    pairs: Sequence[tuple[int, int]],
    labels: Sequence[int] = SCALE_LABELS,
) -> float:
    """Linearly weighted Cohen's kappa (the only kappa this module computes).

    Agreement weight for categories i and j is 1 - |i - j| / (k - 1).
    Returns NaN when it is undefined: no pairs, or chance agreement equal to 1
    (for example, both raters used a single category on every item).
    """
    labels = list(labels)
    k = len(labels)
    if k < 2:
        return float("nan")
    index = {lab: i for i, lab in enumerate(labels)}
    counts = [[0] * k for _ in range(k)]
    n = 0
    for a, b in pairs:
        if a in index and b in index:
            counts[index[a]][index[b]] += 1
            n += 1
    if n == 0:
        return float("nan")
    rows = [sum(counts[i]) for i in range(k)]
    cols = [sum(counts[i][j] for i in range(k)) for j in range(k)]
    po = 0.0
    pe = 0.0
    for i in range(k):
        for j in range(k):
            w = 1.0 - abs(i - j) / (k - 1)
            po += w * counts[i][j] / n
            pe += w * (rows[i] / n) * (cols[j] / n)
    if math.isclose(pe, 1.0):
        return float("nan")
    return (po - pe) / (1.0 - pe)


def percentile(values: Sequence[float], q: float) -> float:
    """Linear interpolation percentile, q in [0, 100] (Hyndman & Fan type 7)."""
    if not values:
        return float("nan")
    if q < 0 or q > 100:
        raise ValueError(f"percentile q must be in [0, 100], got {q}")
    data = sorted(values)
    if len(data) == 1:
        return float(data[0])
    pos = (len(data) - 1) * (q / 100.0)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(data[lo])
    weight = pos - lo
    return float(data[lo] * (1.0 - weight) + data[hi] * weight)


def bootstrap_kappa_ci(
    pairs: Sequence[tuple[int, int]],
    *,
    n_bootstrap: int = DEFAULT_N_BOOTSTRAP,
    seed: int = DEFAULT_SEED,
    alpha: float = DEFAULT_ALPHA,
) -> tuple[Interval, int]:
    """Percentile bootstrap CI of the linearly weighted kappa.

    Resamples item pairs with replacement using random.Random(seed). Returns
    the interval and the number of resamples where kappa was undefined (those
    resamples are left out of the percentiles).
    """
    if n_bootstrap < 1:
        raise LabelError("n_bootstrap must be >= 1")
    rng = random.Random(seed)
    n = len(pairs)
    stats: list[float] = []
    for _ in range(n_bootstrap):
        if n == 0:
            stats.append(float("nan"))
            continue
        sample = [pairs[rng.randrange(n)] for _ in range(n)]
        stats.append(linear_weighted_kappa(sample))
    finite = [s for s in stats if not math.isnan(s)]
    undefined = len(stats) - len(finite)
    if not finite:
        return Interval(float("nan"), float("nan")), undefined
    low_q = 100.0 * (alpha / 2.0)
    high_q = 100.0 * (1.0 - alpha / 2.0)
    return Interval(percentile(finite, low_q), percentile(finite, high_q)), undefined


def report_dimension(
    pairs: Sequence[tuple[int, int]],
    dimension: str,
    *,
    n_bootstrap: int,
    seed: int,
    alpha: float,
) -> DimensionReport:
    kappa = linear_weighted_kappa(pairs)
    ci, undefined = bootstrap_kappa_ci(pairs, n_bootstrap=n_bootstrap, seed=seed, alpha=alpha)
    meets = None if math.isnan(kappa) else bool(kappa >= KAPPA_THRESHOLD)
    return DimensionReport(
        dimension=dimension,
        n=len(pairs),
        percent_agreement=_json_num(percent_agreement(pairs)),
        weighted_kappa_linear=_json_num(kappa),
        weighted_kappa_linear_ci95=ci,
        bootstrap_undefined_resamples=undefined,
        meets_kappa_threshold=meets,
        confusion_matrix=confusion_matrix(pairs),
        labels=list(SCALE_LABELS),
    )


def _dimension_to_dict(report: DimensionReport) -> dict[str, Any]:
    data = asdict(report)
    ci = report.weighted_kappa_linear_ci95
    data["weighted_kappa_linear_ci95"] = ci.as_list() if ci is not None else None
    return data


def _report_header(
    mode: str, seed: int, n_bootstrap: int, alpha: float, n_items: int
) -> dict[str, Any]:
    return {
        "mode": mode,
        "scale": SCALE,
        "kappa_statistic": "linearly weighted Cohen's kappa",
        "kappa_threshold": KAPPA_THRESHOLD,
        "kappa_threshold_applied_to": "point_value (working default, not yet confirmed)",
        "seed": seed,
        "n_bootstrap": n_bootstrap,
        "alpha": alpha,
        "uses_decided_bootstrap_settings": bool(
            seed == DEFAULT_SEED and n_bootstrap == DEFAULT_N_BOOTSTRAP
        ),
        "n_items": n_items,
    }


def _dimension_reports(
    pairs: Sequence[tuple[Mapping[str, Any], Mapping[str, Any]]],
    *,
    n_bootstrap: int,
    seed: int,
    alpha: float,
) -> list[dict[str, Any]]:
    return [
        _dimension_to_dict(
            report_dimension(
                paired_scores(pairs, dim), dim, n_bootstrap=n_bootstrap, seed=seed, alpha=alpha
            )
        )
        for dim in DIMENSIONS
    ]


def evaluate(
    human_records: Sequence[Mapping[str, Any]],
    judge_records: Sequence[Mapping[str, Any]],
    *,
    reference_labeler: str | None = None,
    n_bootstrap: int = DEFAULT_N_BOOTSTRAP,
    seed: int = DEFAULT_SEED,
    alpha: float = DEFAULT_ALPHA,
) -> dict[str, Any]:
    """Judge-vs-human agreement, one linearly weighted kappa per dimension."""
    human_index = index_records(human_records, source="human", default_role="human")
    judge_index = index_records(judge_records, source="judge", default_role="judge")
    validate_records(list(human_index.values()))
    validate_records(list(judge_index.values()))
    pairs = align_pairs(human_index, judge_index, reference_labeler=reference_labeler)
    report = _report_header("judge_human", seed, n_bootstrap, alpha, len(pairs))
    report["reference_labeler"] = reference_labeler
    report["dimensions"] = _dimension_reports(pairs, n_bootstrap=n_bootstrap, seed=seed, alpha=alpha)
    return report


def evaluate_human_agreement(
    human_records: Sequence[Mapping[str, Any]],
    labeler_a: str,
    labeler_b: str,
    *,
    n_bootstrap: int = DEFAULT_N_BOOTSTRAP,
    seed: int = DEFAULT_SEED,
    alpha: float = DEFAULT_ALPHA,
) -> dict[str, Any]:
    """Human-vs-human agreement on the overlap set (same statistic, same threshold)."""
    human_index = index_records(human_records, source="human", default_role="human")
    validate_records(list(human_index.values()))
    pairs = align_human_pair(human_index, labeler_a, labeler_b)
    report = _report_header("human_human", seed, n_bootstrap, alpha, len(pairs))
    report["labeler_a"] = labeler_a
    report["labeler_b"] = labeler_b
    report["dimensions"] = _dimension_reports(pairs, n_bootstrap=n_bootstrap, seed=seed, alpha=alpha)
    return report


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Agreement (linearly weighted kappa, 0-2 scale) between judge outputs and "
            "human labels, or between two human labelers. No API calls."
        )
    )
    p.add_argument("--judge", type=Path, help="JSONL of judge outputs.")
    p.add_argument("--human", type=Path, help="JSONL of human labels.")
    p.add_argument(
        "--reference-labeler",
        default=None,
        help="labeler_id to treat as the human reference when several labelers are present.",
    )
    p.add_argument(
        "--human-agreement",
        nargs=2,
        metavar=("LABELER_A", "LABELER_B"),
        help="Instead of judge vs human, compute agreement between two human labelers.",
    )
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--n-bootstrap", type=int, default=DEFAULT_N_BOOTSTRAP)
    p.add_argument("--alpha", type=float, default=DEFAULT_ALPHA)
    p.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write the JSON report to this path as well as stdout.",
    )
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.human is None:
        print("error: --human is required", file=sys.stderr)
        return 2
    human = load_jsonl(args.human)
    if args.human_agreement:
        report = evaluate_human_agreement(
            human,
            args.human_agreement[0],
            args.human_agreement[1],
            n_bootstrap=args.n_bootstrap,
            seed=args.seed,
            alpha=args.alpha,
        )
    else:
        if args.judge is None:
            print("error: --judge is required unless --human-agreement is set", file=sys.stderr)
            return 2
        judge = load_jsonl(args.judge)
        report = evaluate(
            human,
            judge,
            reference_labeler=args.reference_labeler,
            n_bootstrap=args.n_bootstrap,
            seed=args.seed,
            alpha=args.alpha,
        )
    text = json.dumps(report, indent=2, sort_keys=False)
    print(text)
    if args.output is not None:
        args.output.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
