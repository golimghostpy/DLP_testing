from __future__ import annotations

import argparse
import json
import signal
import sys
import threading
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path
from typing import TextIO

# При прямом запуске `python3 main.py` пакетный контекст отсутствует.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.analyzer import Finding
from src.dlp import DLP


def _terminate(signum: int, frame: object) -> None:
    # SIGTERM завершает процесс так же, как Ctrl+C.
    raise KeyboardInterrupt


def iter_messages(stream: TextIO) -> Iterator[tuple[int, str]]:
    # Источник сообщений: данные непрерывно поступают из stdin, пустые строки пропускаются.
    print("DLP инспекция: ожидается начало ввода...")
    index = 0
    while True:
        raw = stream.readline()
        if not raw:
            return
        message = raw.strip()
        if not message:
            continue
        index += 1
        yield index, message


def emit(index: int, findings: list[Finding], json_mode: bool, output: TextIO) -> None:
    # Вывод результата для одного сообщения в текстовом или потоковом JSON-виде.
    if json_mode:
        payload = {"message": index, "findings": [asdict(item) for item in findings]}
        print(json.dumps(payload, ensure_ascii=False), file=output)
    elif findings:
        for item in findings:
            print(
                f"[{index}] {item.entity} ({item.rule}): {item.value!r} "
                f"[{item.start}:{item.end}]",
                file=output,
            )
    else:
        print(f"[{index}] сущности не обнаружены", file=output)
    output.flush()


def main(argv: list[str] | None = None) -> int:
    # Точка входа: инспекция работает с потоком сообщений, а не с одним файлом.
    parser = argparse.ArgumentParser(description="Непрерывная потоковая инспекция контента DLP")
    parser.add_argument("--json", action="store_true", help="выводить JSON по каждому сообщению")
    parser.add_argument(
        "--stop-on-eof",
        action="store_true",
        help="завершиться при закрытии потока вместо ожидания сигнала",
    )
    arguments = parser.parse_args(argv)

    # Ctrl+C обрабатывается KeyboardInterrupt по умолчанию, SIGTERM — явно.
    signal.signal(signal.SIGTERM, _terminate)
    dlp = DLP()

    try:
        for index, message in iter_messages(sys.stdin):
            emit(index, dlp.inspect(message), arguments.json, sys.stdout)
        if not arguments.stop_on_eof:
            # После закрытия потока процесс остаётся живым до принудительного завершения.
            print("Поток закрыт; ожидание сигнала завершения", file=sys.stderr, flush=True)
            threading.Event().wait()
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    # Код возврата используется оболочкой при завершении процесса.
    raise SystemExit(main())
