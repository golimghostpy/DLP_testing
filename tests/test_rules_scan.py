from __future__ import annotations

import re
import sys
from pathlib import Path

import allure
import pytest

# Поддержка прямого запуска файла: python tests/test_rules_scan.py
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analyzer import Analyzer
from src.dlp import DLP
from tests.test_rules.config import DEFAULT_SEED, PRIMARY_CATEGORIES, Record
from tests.test_rules.dataset import build_records

# Один экземпляр анализатора используется всеми параметризованными тестами.
dlp = DLP()
analyzer = dlp.analyzer
records = build_records(DEFAULT_SEED)

# Запрещённые конструкции: обходные проверки мешают требуемой оптимизации правил.
LOOKAROUNDS = ("(?=", "(?!", "(?<=", "(?<!")

# id параметра сохраняет категорию и сценарий в отчёте pytest.
POSITIVE_RECORDS = [
    pytest.param(record, id=f"{category}-{record.entity}-{index}-{record.scenario}")
    for category in PRIMARY_CATEGORIES
    for index, record in enumerate(records[(category, "positive")])
]
NEGATIVE_RECORDS = [
    pytest.param(record, id=f"{category}-{record.entity}-{index}-{record.scenario}")
    for category in PRIMARY_CATEGORIES
    for index, record in enumerate(records[(category, "negative")])
]


def _attach_record(record: Record, detected: set[str] | list[str]) -> None:
    # Вложение в Allure упрощает разбор падений без повторного запуска.
    allure.attach(record.entity, name="entity", attachment_type=allure.attachment_type.TEXT)
    allure.attach(record.scenario, name="scenario", attachment_type=allure.attachment_type.TEXT)
    allure.attach(record.value, name="value", attachment_type=allure.attachment_type.TEXT)
    allure.attach(record.context, name="context", attachment_type=allure.attachment_type.TEXT)
    allure.attach(
        ", ".join(sorted(detected)) or "<empty>",
        name="detected",
        attachment_type=allure.attachment_type.TEXT,
    )


@allure.epic("DLP")
@allure.feature("RegEx analyzer")
@allure.story("Positive detection")
@pytest.mark.parametrize("record", POSITIVE_RECORDS)
def test_positive_cases_are_detected_by_analyzer(record: Record) -> None:
    allure.dynamic.title(f"Positive: {record.entity} / {record.scenario}")
    with allure.step("Inspect context through DLP"):
        detected = {item.rule for item in dlp.inspect(record.context)}
    _attach_record(record, detected)
    assert record.entity in detected, (record.entity, record.scenario, record.value)


@allure.epic("DLP")
@allure.feature("RegEx analyzer")
@allure.story("Negative rejection")
@pytest.mark.parametrize("record", NEGATIVE_RECORDS)
def test_negative_cases_are_not_detected_by_analyzer(record: Record) -> None:
    allure.dynamic.title(f"Negative: {record.entity} / {record.scenario}")
    with allure.step("Inspect context through DLP"):
        detected = {item.rule for item in dlp.inspect(record.context)}
    _attach_record(record, detected)
    assert record.entity not in detected, (record.entity, record.scenario, record.value)


@allure.epic("DLP")
@allure.feature("RegEx rules")
@allure.story("Positive pattern match")
@pytest.mark.parametrize("record", POSITIVE_RECORDS)
def test_positive_patterns_match(record: Record) -> None:
    allure.dynamic.title(f"Pattern+: {record.entity} / {record.scenario}")
    with allure.step("Validate rule compilation constraints"):
        assert isinstance(analyzer, Analyzer)
        assert analyzer.GLOBAL_FLAGS == re.IGNORECASE
        assert analyzer.rules and len(analyzer.rules) == len(analyzer.compiled)
        for rule, regex in analyzer.compiled:
            assert rule.pattern == rule.pattern.lower(), (rule.name, rule.pattern)
            assert not any(token in rule.pattern for token in LOOKAROUNDS), rule.name
            assert regex.flags & re.IGNORECASE, rule.name
    with allure.step("Scan context by Analyzer"):
        detected = {item.rule.name for item in analyzer.scan(record.context)}
    _attach_record(record, detected)
    assert record.entity in detected, (record.entity, record.scenario, record.value)


@allure.epic("DLP")
@allure.feature("RegEx rules")
@allure.story("Negative pattern rejection")
@pytest.mark.parametrize("record", NEGATIVE_RECORDS)
def test_negative_patterns_do_not_match(record: Record) -> None:
    allure.dynamic.title(f"Pattern-: {record.entity} / {record.scenario}")
    with allure.step("Scan context by Analyzer"):
        detected = {
            item.rule.name
            for item in analyzer.scan(record.context)
            if item.rule.name == record.entity
        }
    _attach_record(record, detected)
    assert not detected, (record.entity, record.scenario, record.value)


if __name__ == "__main__":
    # Позволяет запускать файл напрямую: pytest + allure-results + HTML-отчёт при наличии CLI.
    import shutil
    import subprocess
    import sys

    args = [__file__, "--alluredir=allure-results", "-v", *sys.argv[1:]]
    code = pytest.main(args)
    allure_cmd = shutil.which("allure")
    if allure_cmd:
        subprocess.run(
            [allure_cmd, "generate", "allure-results", "-o", "allure-report", "--clean"],
            check=False,
        )
    else:
        print("Allure CLI не найден: сгенерированы только allure-results.")
    raise SystemExit(code)
