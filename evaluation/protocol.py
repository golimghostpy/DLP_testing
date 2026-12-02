from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from .runner import Observation

PROTOCOL_FIELDS = [
    "file",
    "format",
    "declared_entity",
    "rule",
    "fired",
    "status",
    "evidence",
]

METRICS_FIELDS = [
    "scope",
    "name",
    "tp",
    "fp",
    "tn",
    "fn",
    "precision",
    "recall",
    "f1",
    "accuracy",
    "fpr",
    "fnr",
    "passed",
    "threshold",
]

MATRIX_FIELDS = [
    "rule",
    "tp",
    "fp",
    "tn",
    "fn",
]

REGISTRY_FIELDS = [
    "rule",
    "status",
    "evidence",
    "snippet",
    "cause",
    "recommendation",
]


def _format_cell(value: object) -> object:
    if isinstance(value, float):
        return f"{value:.2f}"
    return value


def _write_csv(path: Path, fields: list[str], rows: Iterable[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: _format_cell(row.get(field, "")) for field in fields})


def write_protocol(path: Path, observations: Iterable[Observation]) -> None:
    rows = [observation.__dict__ for observation in observations]
    _write_csv(path, PROTOCOL_FIELDS, rows)


def write_metrics(path: Path, rows: Iterable[dict[str, object]]) -> None:
    _write_csv(path, METRICS_FIELDS, rows)


def write_matrix(path: Path, rows: Iterable[dict[str, object]]) -> None:
    matrix = [
        {
            "rule": row["name"],
            "category": row["category"],
            "tp": row["tp"],
            "fp": row["fp"],
            "tn": row["tn"],
            "fn": row["fn"],
            "total": row["total"],
            "precision": row["precision"],
            "recall": row["recall"],
            "f1": row["f1"],
            "passed": row["passed"],
        }
        for row in rows
        if row["scope"] == "rule"
    ]
    _write_csv(path, MATRIX_FIELDS, matrix)


def write_registry(path: Path, rows: Iterable[dict[str, object]]) -> None:
    _write_csv(path, REGISTRY_FIELDS, rows)


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))
