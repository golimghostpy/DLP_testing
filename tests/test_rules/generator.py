from __future__ import annotations

import argparse
from pathlib import Path

from .config import CATEGORIES, DEFAULT_REPEAT, DEFAULT_SEED, POLARITIES, ROOT
from .dataset import build_records
from .writers import metadata, write_csv, write_docx, write_json, write_txt

# сборка набора
def generate(
    output: Path = ROOT / "testdata",
    seed: int = DEFAULT_SEED,
    repeat: int = DEFAULT_REPEAT,
) -> dict[tuple[str, str], int]:
    records = build_records(seed, repeat)
    summary: dict[tuple[str, str], int] = {}
    for polarity in POLARITIES:
        directory = output / polarity
        directory.mkdir(parents=True, exist_ok=True)
        for category in CATEGORIES:
            items = records[(category, polarity)]
            stem = category if polarity == "positive" else f"{category}Neg"
            meta = metadata(items, seed)
            write_txt(directory / f"{stem}.txt", items, meta)
            write_csv(directory / f"{stem}.csv", items, meta)
            write_json(directory / f"{stem}.json", items, meta)
            write_docx(directory / f"{stem}.docx", items, meta)
            summary[(category, polarity)] = len(items)
    return summary


# запуск из командной строки
def main() -> None:
    parser = argparse.ArgumentParser(description="Генерация синтетических тестовых данных DLP")
    parser.add_argument("--output", type=Path, default=ROOT / "testdata")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--repeat",
        type=int,
        default=DEFAULT_REPEAT,
        help="сколько раз повторить каждый сценарий (множитель объема набора)",
    )
    arguments = parser.parse_args()
    summary = generate(arguments.output, arguments.seed, arguments.repeat)
    for (category, polarity), count in sorted(summary.items()):
        print(f"{polarity}/{category}: {count} records")


if __name__ == "__main__":
    main()
