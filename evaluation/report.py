from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from .analysis import cause_summary

RULE_TABLE = (
    "| Правило | TP | FP | TN | FN | Precision | Recall | F1 | Порог |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---|",
)


def _fmt(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _overall_table(row: dict[str, object]) -> list[str]:
    return [
        "| Показатель | Значение |",
        "|---|---:|",
        f"| TP | {row['tp']} |",
        f"| FP | {row['fp']} |",
        f"| TN | {row['tn']} |",
        f"| FN | {row['fn']} |",
        f"| Precision | {_fmt(row['precision'])} |",
        f"| Recall | {_fmt(row['recall'])} |",
        f"| F1 | {_fmt(row['f1'])} |",
        f"| Accuracy | {_fmt(row['accuracy'])} |",
        f"| FPR | {_fmt(row['fpr'])} |",
        f"| FNR | {_fmt(row['fnr'])} |",
    ]


def write_summary(
    path: Path,
    *,
    label: str,
    engine: str,
    threshold: float,
    sample_count: int,
    observation_count: int,
    metrics_rows: Iterable[dict[str, object]],
    registry_rows: Iterable[dict[str, object]],
) -> None:
    rows = list(metrics_rows)
    registry = list(registry_rows)
    overall = next(row for row in rows if row["scope"] == "overall")
    macro = next(row for row in rows if row["scope"] == "macro")
    rules = [row for row in rows if row["scope"] == "rule"]
    weak = [row for row in rules if row["passed"] is False]

    lines = [
        f"# Результаты тестирования: {label}",
        "",
        f"- Движок инспекции: `{engine}`",
        f"- Порог качества (Precision и F1): `{threshold}`",
        f"- Единиц наблюдения (текстовых фрагментов): `{sample_count}`",
        f"- Проверок (фрагмент × правило): `{observation_count}`",
        "",
        "## Сводные метрики",
        "",
        *_overall_table(overall),
        "",
        f"Macro-average: Precision `{_fmt(macro['precision'])}`, "
        f"Recall `{_fmt(macro['recall'])}`, F1 `{_fmt(macro['f1'])}`.",
        "",
        "## Метрики по правилам",
        "",
        *RULE_TABLE,
    ]

    for row in rules:
        lines.append(
            f"| {row['name']} | {row['tp']} | {row['fp']} | "
            f"{row['tn']} | {row['fn']} | {_fmt(row['precision'])} | "
            f"{_fmt(row['recall'])} | {_fmt(row['f1'])} | {'да' if row['passed'] else 'нет'} |"
        )

    lines.extend(["", "## Правила ниже порога", ""])
    if weak:
        for row in weak:
            lines.append(
                f"- `{row['name']}`: Precision `{_fmt(row['precision'])}`, "
                f"Recall `{_fmt(row['recall'])}`, F1 `{_fmt(row['f1'])}`, "
                f"FP `{row['fp']}`, FN `{row['fn']}`"
            )
    else:
        lines.append("- Нет: все правила прошли порог.")

    lines.extend(["", "## Причины ошибок", ""])
    summary = cause_summary(registry)
    if summary:
        lines.append("| Группа причин | Количество |")
        lines.append("|---|---:|")
        for cause, count in sorted(summary.items()):
            lines.append(f"| {cause} | {count} |")
    else:
        lines.append("Ошибок не зафиксировано.")

    lines.extend(["", "## Примеры ошибок", ""])
    examples = registry[:10]
    if examples:
        lines.append("| Правило | Статус | Причина | Фрагмент | Рекомендация |")
        lines.append("|---|---|---|---|---|")
        for row in examples:
            fragment = str(row["evidence"]).replace("|", "\\|")[:60]
            lines.append(
                f"| {row['rule']} | {row['status']} | {row['cause']} | "
                f"`{fragment}` | {row['recommendation']} |"
            )
    else:
        lines.append("Ошибок не зафиксировано.")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
