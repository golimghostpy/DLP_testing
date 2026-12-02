from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path


def _load_pyplot():
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return None
    return plt


def _save(plt, figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return path


def _label_bars(axis, bars) -> None:
    for bar in bars:
        height = bar.get_height()
        axis.annotate(
            f"{height:.2f}" if height <= 1.05 else f"{height:.0f}",
            (bar.get_x() + bar.get_width() / 2, height),
            textcoords="offset points",
            xytext=(0, 3),
            ha="center",
            fontsize=7,
        )


def _overall_chart(plt, prefix: Path, overall: dict[str, object]) -> Path:
    labels = ["Precision", "Recall", "F1", "Accuracy", "FPR", "FNR"]
    keys = ["precision", "recall", "f1", "accuracy", "fpr", "fnr"]
    before = [float(overall[f"{key}_before"]) for key in keys]
    after = [float(overall[f"{key}_after"]) for key in keys]

    figure, axis = plt.subplots(figsize=(10, 5))
    positions = list(range(len(labels)))
    width = 0.38
    first = axis.bar(
        [value - width / 2 for value in positions],
        before,
        width,
        label="Before validation",
        color="#d9534f",
    )
    second = axis.bar(
        [value + width / 2 for value in positions],
        after,
        width,
        label="After validation",
        color="#5cb85c",
    )
    axis.set_xticks(positions)
    axis.set_xticklabels(labels)
    axis.set_ylim(0, 1.05)
    axis.set_ylabel("Value")
    axis.set_title("Overall metrics: before vs after validation")
    axis.legend()
    axis.grid(axis="y", alpha=0.3)
    _label_bars(axis, first)
    _label_bars(axis, second)
    return _save(plt, figure, Path(f"{prefix}_overall.png"))


def _f1_by_rule_chart(plt, prefix: Path, rules: list[dict[str, object]]) -> Path:
    ordered = sorted(rules, key=lambda row: float(row["f1_after"]))
    labels = [str(row["name"]) for row in ordered]
    before = [float(row["f1_before"]) for row in ordered]
    after = [float(row["f1_after"]) for row in ordered]

    figure, axis = plt.subplots(figsize=(11, 5))
    positions = list(range(len(labels)))
    width = 0.38
    first = axis.bar(
        [value - width / 2 for value in positions],
        before,
        width,
        label="Before validation",
        color="#d9534f",
    )
    second = axis.bar(
        [value + width / 2 for value in positions],
        after,
        width,
        label="After validation",
        color="#5cb85c",
    )
    axis.set_xticks(positions)
    axis.set_xticklabels(labels, rotation=30, ha="right")
    axis.set_ylim(0, 1.05)
    axis.set_ylabel("F1")
    axis.set_title("F1 score by rule: before vs after validation")
    axis.legend()
    axis.grid(axis="y", alpha=0.3)
    _label_bars(axis, first)
    _label_bars(axis, second)
    return _save(plt, figure, Path(f"{prefix}_f1_by_rule.png"))


def _fp_by_rule_chart(plt, prefix: Path, rules: list[dict[str, object]]) -> Path:
    ordered = sorted(rules, key=lambda row: int(float(row["fp_before"])), reverse=True)
    labels = [str(row["name"]) for row in ordered]
    before = [int(float(row["fp_before"])) for row in ordered]
    after = [int(float(row["fp_after"])) for row in ordered]

    figure, axis = plt.subplots(figsize=(11, 5))
    positions = list(range(len(labels)))
    width = 0.38
    first = axis.bar(
        [value - width / 2 for value in positions],
        before,
        width,
        label="Before validation",
        color="#d9534f",
    )
    second = axis.bar(
        [value + width / 2 for value in positions],
        after,
        width,
        label="After validation",
        color="#5cb85c",
    )
    axis.set_xticks(positions)
    axis.set_xticklabels(labels, rotation=30, ha="right")
    axis.set_ylabel("False positives")
    axis.set_title("False positives by rule: before vs after validation")
    axis.legend()
    axis.grid(axis="y", alpha=0.3)
    _label_bars(axis, first)
    _label_bars(axis, second)
    return _save(plt, figure, Path(f"{prefix}_fp_by_rule.png"))


def write_comparison_charts(prefix: Path | str, rows: Iterable[dict[str, object]]) -> list[Path]:
    plt = _load_pyplot()
    if plt is None:
        return []
    items = list(rows)
    overall = next((row for row in items if row["scope"] == "overall"), None)
    rules = [row for row in items if row["scope"] == "rule"]
    if overall is None or not rules:
        return []
    base = Path(prefix)
    return [
        _overall_chart(plt, base, overall),
        _f1_by_rule_chart(plt, base, rules),
        _fp_by_rule_chart(plt, base, rules),
    ]
