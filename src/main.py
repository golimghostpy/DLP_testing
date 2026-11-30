from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .analyzer import analyze, load_rules


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Инспекция контента по RegEx-правилам DLP")
    parser.add_argument("path", type=Path, help="файл для проверки")
    parser.add_argument("--json", action="store_true", help="вывести результат в JSON")
    arguments = parser.parse_args(argv)

    text = arguments.path.read_text(encoding="utf-8")
    findings = analyze(text, load_rules())

    if arguments.json:
        print(json.dumps([asdict(item) for item in findings], ensure_ascii=False, indent=2))
    elif not findings:
        print("Сущности не обнаружены")
    else:
        for item in findings:
            print(f"{item.entity} ({item.rule}): {item.value!r} [{item.start}:{item.end}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
