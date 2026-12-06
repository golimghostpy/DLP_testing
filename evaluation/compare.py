from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from .charts import write_comparison_charts
from .protocol import read_rows

COMPARISON_FIELDS = [
    "scope",
    "name",
    "metric",
    "before",
    "after",
    "delta",
]

COMPARISON_METRICS = [
    ("precision", "precision"),
    ("recall", "recall"),
    ("f1", "f1"),
    ("accuracy", "accuracy"),
    ("fpr", "fpr"),
    ("fnr", "fnr"),
    ("fp", "fp"),
    ("fn", "fn"),
]


def _number(row: dict[str, str], key: str) -> float:
    value = row.get(key, "")
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def _metric(row: dict[str, str], key: str) -> float:
    if row.get("tp", "") != "":
        tp = _number(row, "tp")
        fp = _number(row, "fp")
        tn = _number(row, "tn")
        fn = _number(row, "fn")
        if key == "precision":
            return _ratio(tp, tp + fp)
        if key == "recall":
            return _ratio(tp, tp + fn)
        if key == "f1":
            precision = _ratio(tp, tp + fp)
            recall = _ratio(tp, tp + fn)
            return _ratio(2 * precision * recall, precision + recall)
        if key == "accuracy":
            return _ratio(tp + tn, tp + fp + tn + fn)
        if key == "fpr":
            return _ratio(fp, fp + tn)
        if key == "fnr":
            return _ratio(fn, fn + tp)
    return _number(row, key)


def _key(row: dict[str, str]) -> tuple[str, str]:
    return row.get("scope", ""), row.get("name", "")


def _fmt(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _verdict(delta_f1: float, delta_fp: float, delta_fn: float) -> str:
    if delta_f1 > 1e-9:
        return "улучшение"
    if delta_f1 < -1e-9:
        return "ухудшение"
    if delta_fp < 0 or delta_fn < 0:
        return "улучшение"
    if delta_fp > 0 or delta_fn > 0:
        return "ухудшение"
    return "без изменений"


def compare_metrics(
    baseline_rows: Iterable[dict[str, str]],
    optimized_rows: Iterable[dict[str, str]],
    scopes: tuple[str, ...] = ("rule", "overall"),
) -> list[dict[str, object]]:
    before = {_key(row): row for row in baseline_rows if row.get("scope") in scopes}
    after = {_key(row): row for row in optimized_rows if row.get("scope") in scopes}

    result: list[dict[str, object]] = []
    for key in sorted(set(before) | set(after)):
        old = before.get(key, {})
        new = after.get(key, {})
        if not old and not new:
            continue

        precision_before = _metric(old, "precision")
        precision_after = _metric(new, "precision")
        recall_before = _metric(old, "recall")
        recall_after = _metric(new, "recall")
        f1_before = _metric(old, "f1")
        f1_after = _metric(new, "f1")
        accuracy_before = _metric(old, "accuracy")
        accuracy_after = _metric(new, "accuracy")
        fpr_before = _metric(old, "fpr")
        fpr_after = _metric(new, "fpr")
        fnr_before = _metric(old, "fnr")
        fnr_after = _metric(new, "fnr")
        fp_before = _number(old, "fp")
        fp_after = _number(new, "fp")
        fn_before = _number(old, "fn")
        fn_after = _number(new, "fn")

        delta_precision = precision_after - precision_before
        delta_recall = recall_after - recall_before
        delta_f1 = f1_after - f1_before
        delta_accuracy = accuracy_after - accuracy_before
        delta_fpr = fpr_after - fpr_before
        delta_fnr = fnr_after - fnr_before
        delta_fp = fp_after - fp_before
        delta_fn = fn_after - fn_before

        result.append(
            {
                "scope": key[0],
                "name": key[1],
                "category": new.get("category") or old.get("category", ""),
                "precision_before": round(precision_before, 2),
                "precision_after": round(precision_after, 2),
                "delta_precision": round(delta_precision, 2),
                "recall_before": round(recall_before, 2),
                "recall_after": round(recall_after, 2),
                "delta_recall": round(delta_recall, 2),
                "f1_before": round(f1_before, 2),
                "f1_after": round(f1_after, 2),
                "delta_f1": round(delta_f1, 2),
                "accuracy_before": round(accuracy_before, 2),
                "accuracy_after": round(accuracy_after, 2),
                "delta_accuracy": round(delta_accuracy, 2),
                "fpr_before": round(fpr_before, 2),
                "fpr_after": round(fpr_after, 2),
                "delta_fpr": round(delta_fpr, 2),
                "fnr_before": round(fnr_before, 2),
                "fnr_after": round(fnr_after, 2),
                "delta_fnr": round(delta_fnr, 2),
                "fp_before": int(fp_before),
                "fp_after": int(fp_after),
                "delta_fp": int(delta_fp),
                "fn_before": int(fn_before),
                "fn_after": int(fn_after),
                "delta_fn": int(delta_fn),
                "verdict": _verdict(delta_f1, delta_fp, delta_fn),
            }
        )
    return result


def write_comparison(path: Path, rows: Iterable[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COMPARISON_FIELDS)
        writer.writeheader()
        for row in rows:
            for key, metric in COMPARISON_METRICS:
                writer.writerow(
                    {
                        "scope": row.get("scope", ""),
                        "name": row.get("name", ""),
                        "metric": metric,
                        "before": _fmt(row.get(f"{key}_before", "")),
                        "after": _fmt(row.get(f"{key}_after", "")),
                        "delta": _fmt(row.get(f"delta_{key}", "")),
                    }
                )


def write_comparison_summary(path: Path, rows: Iterable[dict[str, object]]) -> None:
    items = list(rows)
    rules = [row for row in items if row["scope"] == "rule"]
    overall = next((row for row in items if row["scope"] == "overall"), None)
    improved = [row for row in rules if row["verdict"] == "улучшение"]
    regressed = [row for row in rules if row["verdict"] == "ухудшение"]

    lines = [
        "# Сравнение до и после оптимизации",
        "",
        f"- Правил улучшено: `{len(improved)}`",
        f"- Правил ухудшено: `{len(regressed)}`",
        "",
    ]

    if overall is not None:
        lines.extend(
            [
                "## Итоговые метрики",
                "",
                "| Показатель | До | После | Δ |",
                "|---|---:|---:|---:|",
                f"| Precision | {_fmt(overall['precision_before'])} | {_fmt(overall['precision_after'])} | {_fmt(overall['delta_precision'])} |",
                f"| Recall | {_fmt(overall['recall_before'])} | {_fmt(overall['recall_after'])} | {_fmt(overall['delta_recall'])} |",
                f"| F1 | {_fmt(overall['f1_before'])} | {_fmt(overall['f1_after'])} | {_fmt(overall['delta_f1'])} |",
                f"| Accuracy | {_fmt(overall['accuracy_before'])} | {_fmt(overall['accuracy_after'])} | {_fmt(overall['delta_accuracy'])} |",
                f"| FPR | {_fmt(overall['fpr_before'])} | {_fmt(overall['fpr_after'])} | {_fmt(overall['delta_fpr'])} |",
                f"| FNR | {_fmt(overall['fnr_before'])} | {_fmt(overall['fnr_after'])} | {_fmt(overall['delta_fnr'])} |",
                f"| FP | {overall['fp_before']} | {overall['fp_after']} | {overall['delta_fp']} |",
                f"| FN | {overall['fn_before']} | {overall['fn_after']} | {overall['delta_fn']} |",
                "",
            ]
        )

    lines.extend(
        [
            "## Изменения по правилам",
            "",
            "| Правило | Precision до | Precision после | F1 до | F1 после | ΔF1 | ΔFP | ΔFN | Вердикт |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in rules:
        lines.append(
            f"| {row['name']} | {_fmt(row['precision_before'])} | {_fmt(row['precision_after'])} | "
            f"{_fmt(row['f1_before'])} | {_fmt(row['f1_after'])} | {_fmt(row['delta_f1'])} | "
            f"{row['delta_fp']} | {row['delta_fn']} | {row['verdict']} |"
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def compare_files(baseline_path: Path, optimized_path: Path, output: Path) -> list[dict[str, object]]:
    rows = compare_metrics(read_rows(baseline_path), read_rows(optimized_path))
    write_comparison(output, rows)
    write_comparison_summary(output.with_suffix(".md"), rows)
    write_comparison_charts(output.with_suffix(""), rows)
    return rows
