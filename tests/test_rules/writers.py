from __future__ import annotations

import csv
import json
import zipfile
from dataclasses import asdict
from pathlib import Path

from docx import Document

from .config import Record

# метаданные набора
def metadata(records: list[Record], seed: int) -> dict[str, object]:
    return {
        "entities": sorted({record.entity for record in records}),
        "scenarios": sorted({record.scenario for record in records}),
        "count": len(records),
        "seed": seed,
        "synthetic": True,
    }


# запись файлов
def write_txt(path: Path, records: list[Record], meta: dict[str, object]) -> None:
    lines = [
        f"# file {path.stem} txt",
        f"# entities {' '.join(meta['entities'])}",
        f"# scenarios {' '.join(meta['scenarios'])}",
        f"# count {meta['count']} seed {meta['seed']} synthetic {str(meta['synthetic']).lower()}",
    ]
    for number, record in enumerate(records, start=1):
        lines.extend(
            [
                "",
                f"# record {number} entity {record.entity} scenario {record.scenario}",
                record.context,
            ]
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(path: Path, records: list[Record], meta: dict[str, object]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["id", "entity", "scenario", "value", "context", "seed", "synthetic"],
        )
        writer.writeheader()
        for number, record in enumerate(records, start=1):
            writer.writerow(
                {
                    "id": number,
                    "entity": record.entity,
                    "scenario": record.scenario,
                    "value": record.value,
                    "context": record.context,
                    "seed": meta["seed"],
                    "synthetic": meta["synthetic"],
                }
            )


def write_json(path: Path, records: list[Record], meta: dict[str, object]) -> None:
    payload = {"meta": meta, "records": [asdict(record) for record in records]}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize_docx_timestamps(path: Path) -> None:
    with zipfile.ZipFile(path) as source:
        entries = [(info, source.read(info.filename)) for info in source.infolist()]
    with zipfile.ZipFile(path, "w") as target:
        for info, data in entries:
            normalized = zipfile.ZipInfo(info.filename, date_time=(1980, 1, 1, 0, 0, 0))
            normalized.compress_type = info.compress_type
            normalized.external_attr = info.external_attr
            normalized.create_system = info.create_system
            target.writestr(normalized, data)


def write_docx(path: Path, records: list[Record], meta: dict[str, object]) -> None:
    document = Document()
    document.add_heading("Тестовые данные DLP", level=1)
    document.add_paragraph(
        f"entities: {', '.join(meta['entities'])} | scenarios: {', '.join(meta['scenarios'])} | "
        f"count: {meta['count']} | seed: {meta['seed']} | synthetic: {meta['synthetic']}"
    )
    for number, record in enumerate(records, start=1):
        document.add_paragraph(f"#{number} {record.entity} / {record.scenario}")
        document.add_paragraph(record.context)
        document.add_paragraph("")
    document.save(path)
    normalize_docx_timestamps(path)
