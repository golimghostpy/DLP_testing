from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document

SUPPORTED_SUFFIXES = (".txt", ".csv", ".json", ".docx")
POLARITIES = ("positive", "negative")

TXT_RECORD_RE = re.compile(
    r"^#\s*record\s+(?P<id>\d+)\s+entity\s+(?P<entity>\S+)\s+scenario\s+(?P<scenario>\S+)\s*$"
)
DOCX_RECORD_RE = re.compile(
    r"^#\s*(?P<id>\d+)\s+(?P<entity>\S+)\s*/\s*(?P<scenario>\S+)\s*$"
)


@dataclass(frozen=True)
class RawRecord:
    record_id: str
    entity: str
    scenario: str
    value: str | None
    text: str


@dataclass(frozen=True)
class Sample:
    path: str
    fmt: str
    polarity: str
    category: str
    record_id: str
    entity: str
    scenario: str
    declared_value: str | None
    text: str
    labels: frozenset[str]


def _make_raw(header: dict[str, str], body: list[str]) -> RawRecord:
    return RawRecord(
        record_id=str(header["id"]),
        entity=header["entity"],
        scenario=header["scenario"],
        value=None,
        text=" ".join(body),
    )


def parse_txt(path: Path) -> list[RawRecord]:
    records: list[RawRecord] = []
    header: dict[str, str] | None = None
    body: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = TXT_RECORD_RE.match(line)
        if match:
            if header is not None:
                records.append(_make_raw(header, body))
            header = match.groupdict()
            body = []
        elif header is not None:
            stripped = line.strip()
            if stripped:
                body.append(stripped)
    if header is not None:
        records.append(_make_raw(header, body))
    return records


def parse_csv(path: Path) -> list[RawRecord]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return [
            RawRecord(
                record_id=str(row.get("id", "")),
                entity=row["entity"],
                scenario=row["scenario"],
                value=row.get("value"),
                text=row["context"],
            )
            for row in reader
        ]


def parse_json(path: Path) -> list[RawRecord]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [
        RawRecord(
            record_id=str(index),
            entity=record["entity"],
            scenario=record["scenario"],
            value=record.get("value"),
            text=record["context"],
        )
        for index, record in enumerate(payload.get("records", []), start=1)
    ]


def parse_docx(path: Path) -> list[RawRecord]:
    document = Document(str(path))
    records: list[RawRecord] = []
    header: dict[str, str] | None = None
    body: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        match = DOCX_RECORD_RE.match(text)
        if match:
            if header is not None:
                records.append(_make_raw(header, body))
            header = match.groupdict()
            body = []
        elif header is not None and text:
            body.append(text)
    if header is not None:
        records.append(_make_raw(header, body))
    return records


PARSERS = {
    ".txt": parse_txt,
    ".csv": parse_csv,
    ".json": parse_json,
    ".docx": parse_docx,
}


def parse_file(path: Path) -> list[RawRecord]:
    suffix = path.suffix.lower()
    if suffix not in PARSERS:
        raise ValueError(f"неподдерживаемый формат: {path}")
    return PARSERS[suffix](path)


def file_category(stem: str, polarity: str) -> str:
    if polarity == "negative" and stem.endswith("Neg"):
        return stem[:-3]
    return stem


def _labels(
    record: RawRecord,
    polarity: str,
    category: str,
    all_entities: frozenset[str],
) -> frozenset[str]:
    if polarity != "positive":
        return frozenset()
    if category == "mixed":
        return all_entities
    return frozenset({record.entity})


def load_samples(data_dir: Path | str, all_entities: list[str] | tuple[str, ...]) -> list[Sample]:
    root = Path(data_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"каталог тестовых данных не найден: {root}")

    entities = frozenset(all_entities)
    samples: list[Sample] = []

    for polarity in POLARITIES:
        directory = root / polarity
        if not directory.is_dir():
            continue
        seen_mixed: set[tuple[str, str]] = set()
        for path in sorted(directory.iterdir()):
            if path.suffix.lower() not in SUPPORTED_SUFFIXES:
                continue
            fmt = path.suffix.lower().lstrip(".")
            category = file_category(path.stem, polarity)
            for record in parse_file(path):
                if category == "mixed":
                    key = (str(path), record.text)
                    if key in seen_mixed:
                        continue
                    seen_mixed.add(key)
                samples.append(
                    Sample(
                        path=str(path),
                        fmt=fmt,
                        polarity=polarity,
                        category=category,
                        record_id=record.record_id,
                        entity=record.entity,
                        scenario=record.scenario,
                        declared_value=record.value,
                        text=record.text,
                        labels=_labels(record, polarity, category, entities),
                    )
                )
    return samples
