from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .runner import Observation


@dataclass
class Counts:
    tp: int = 0
    fp: int = 0
    tn: int = 0
    fn: int = 0

    @property
    def total(self) -> int:
        return self.tp + self.fp + self.tn + self.fn

    def add(self, status: str) -> None:
        if status == "TP":
            self.tp += 1
        elif status == "FP":
            self.fp += 1
        elif status == "TN":
            self.tn += 1
        elif status == "FN":
            self.fn += 1
        else:
            raise ValueError(f"неизвестный статус: {status}")


@dataclass(frozen=True)
class Metrics:
    tp: int
    fp: int
    tn: int
    fn: int
    precision: float
    recall: float
    f1: float
    accuracy: float
    fpr: float
    fnr: float

    @property
    def total(self) -> int:
        return self.tp + self.fp + self.tn + self.fn


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def metrics_from_counts(counts: Counts) -> Metrics:
    true_positive = counts.tp
    false_positive = counts.fp
    true_negative = counts.tn
    false_negative = counts.fn
    precision = _ratio(true_positive, true_positive + false_positive)
    recall = _ratio(true_positive, true_positive + false_negative)
    f1 = _ratio(2 * precision * recall, precision + recall)
    accuracy = _ratio(true_positive + true_negative, counts.total)
    fpr = _ratio(false_positive, false_positive + true_negative)
    fnr = _ratio(false_negative, false_negative + true_positive)
    return Metrics(
        tp=true_positive,
        fp=false_positive,
        tn=true_negative,
        fn=false_negative,
        precision=precision,
        recall=recall,
        f1=f1,
        accuracy=accuracy,
        fpr=fpr,
        fnr=fnr,
    )


def count_by(
    observations: Iterable[Observation],
    key: Callable[[Observation], str],
) -> dict[str, Counts]:
    grouped: dict[str, Counts] = defaultdict(Counts)
    for observation in observations:
        grouped[key(observation)].add(observation.status)
    return dict(grouped)


def metrics_by_rule(observations: Iterable[Observation]) -> dict[str, Metrics]:
    counts = count_by(observations, lambda item: item.rule)
    return {rule: metrics_from_counts(value) for rule, value in counts.items()}


def metrics_by_category(observations: Iterable[Observation]) -> dict[str, Metrics]:
    counts = count_by(observations, lambda item: item.category)
    return {category: metrics_from_counts(value) for category, value in counts.items()}


def overall_metrics(observations: Iterable[Observation]) -> Metrics:
    counts = Counts()
    for observation in observations:
        counts.add(observation.status)
    return metrics_from_counts(counts)


def _row(scope: str, name: str, category: str, metrics: Metrics, threshold: float) -> dict[str, object]:
    passed = metrics.precision >= threshold and metrics.f1 >= threshold
    return {
        "scope": scope,
        "name": name,
        "category": category,
        "tp": metrics.tp,
        "fp": metrics.fp,
        "tn": metrics.tn,
        "fn": metrics.fn,
        "total": metrics.total,
        "precision": round(metrics.precision, 2),
        "recall": round(metrics.recall, 2),
        "f1": round(metrics.f1, 2),
        "accuracy": round(metrics.accuracy, 2),
        "fpr": round(metrics.fpr, 2),
        "fnr": round(metrics.fnr, 2),
        "passed": passed,
        "threshold": threshold,
    }


def _macro_row(per_rule: dict[str, Metrics], threshold: float) -> dict[str, object]:
    items = list(per_rule.values())
    if not items:
        average = Metrics(0, 0, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    else:
        average = Metrics(
            0,
            0,
            0,
            0,
            sum(item.precision for item in items) / len(items),
            sum(item.recall for item in items) / len(items),
            sum(item.f1 for item in items) / len(items),
            sum(item.accuracy for item in items) / len(items),
            sum(item.fpr for item in items) / len(items),
            sum(item.fnr for item in items) / len(items),
        )
    return {
        "scope": "macro",
        "name": "all",
        "category": "",
        "tp": "",
        "fp": "",
        "tn": "",
        "fn": "",
        "total": "",
        "precision": round(average.precision, 2),
        "recall": round(average.recall, 2),
        "f1": round(average.f1, 2),
        "accuracy": round(average.accuracy, 2),
        "fpr": round(average.fpr, 2),
        "fnr": round(average.fnr, 2),
        "passed": average.precision >= threshold and average.f1 >= threshold,
        "threshold": threshold,
    }


def build_metrics_rows(
    observations: Iterable[Observation],
    threshold: float = 0.85,
) -> list[dict[str, object]]:
    items = list(observations)
    rows: list[dict[str, object]] = []

    per_rule = metrics_by_rule(items)
    categories = {item.rule: item.rule_category for item in items}
    for rule in sorted(per_rule):
        rows.append(_row("rule", rule, categories.get(rule, ""), per_rule[rule], threshold))

    for category, metrics in sorted(metrics_by_category(items).items()):
        rows.append(_row("category", category, "", metrics, threshold))

    rows.append(_row("overall", "all", "", overall_metrics(items), threshold))
    rows.append(_macro_row(per_rule, threshold))
    return rows


def failed_rules(rows: Iterable[dict[str, object]]) -> list[dict[str, object]]:
    return [
        row
        for row in rows
        if row["scope"] == "rule" and row["passed"] is False
    ]
