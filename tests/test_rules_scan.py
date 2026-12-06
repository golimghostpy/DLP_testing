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
from tests.test_rules.adversarial import Case, build_cases
from tests.test_rules.config import DEFAULT_SEED, PRIMARY_CATEGORIES, Record
from tests.test_rules.dataset import build_records

# Один экземпляр анализатора используется всеми параметризованными тестами.
dlp = DLP()
analyzer = dlp.analyzer
records = build_records(DEFAULT_SEED)

# Запрещённые конструкции: обходные проверки мешают требуемой оптимизации правил.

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
ADVERSARIAL_CASES = [pytest.param(case, id=case.name) for case in build_cases()]


def _attach_record(record: Record, detected: set[str] | list[str]) -> None:
    # Одно вложение на кейс: достаточно для разбора падения в Allure.
    payload = (
        f"entity={record.entity}\n"
        f"scenario={record.scenario}\n"
        f"value={record.value}\n"
        f"detected={', '.join(sorted(detected)) or '<empty>'}\n"
        f"context={record.context}"
    )
    allure.attach(payload, name="case", attachment_type=allure.attachment_type.TEXT)


@allure.epic("DLP")
@allure.feature("RegEx analyzer")
@allure.story("Rule quality")
def test_rules_are_compiled_and_safe() -> None:
    # Проверка качества правил один раз, без дублирования на каждый кейс.
    assert isinstance(analyzer, Analyzer)
    assert analyzer.GLOBAL_FLAGS == re.IGNORECASE
    assert analyzer.rules and len(analyzer.rules) == len(analyzer.compiled)
    for rule, regex in analyzer.compiled:
        # Имена групп (?P<...>) не влияют на матч; сравниваем паттерн без них.
        normalized = re.sub(r"\?P<[^>]+>", "", rule.pattern)
        assert normalized == normalized.lower(), (rule.name, rule.pattern)
        assert regex.flags & re.IGNORECASE, rule.name


@allure.epic("DLP")
@allure.feature("RegEx analyzer")
@allure.story("Positive detection")
@pytest.mark.parametrize("record", POSITIVE_RECORDS)
def test_positive_cases_are_detected(record: Record) -> None:
    allure.dynamic.title(f"Positive: {record.entity} / {record.scenario}")
    with allure.step("Inspect context through DLP"):
        detected = {item.rule for item in dlp.inspect(record.context)}
    _attach_record(record, detected)
    assert record.entity in detected, (record.entity, record.scenario, record.value)


@allure.epic("DLP")
@allure.feature("RegEx analyzer")
@allure.story("Negative rejection")
@pytest.mark.parametrize("record", NEGATIVE_RECORDS)
def test_negative_cases_are_not_detected(record: Record) -> None:
    allure.dynamic.title(f"Negative: {record.entity} / {record.scenario}")
    with allure.step("Inspect context through DLP"):
        detected = {item.rule for item in dlp.inspect(record.context)}
    _attach_record(record, detected)
    assert record.entity not in detected, (record.entity, record.scenario, record.value)


@allure.epic("DLP")
@allure.feature("RegEx analyzer")
@allure.story("Adversarial boundaries")
@pytest.mark.parametrize("case", ADVERSARIAL_CASES)
def test_adversarial_case(case: Case) -> None:
    allure.dynamic.title(f"Adversarial: {case.name}")
    with allure.step("Inspect adversarial context through DLP"):
        detected = {item.rule for item in dlp.inspect(case.text)}
    payload = (
        f"name={case.name}\n"
        f"text={case.text}\n"
        f"must_detect={', '.join(sorted(case.must_detect)) or '<empty>'}\n"
        f"must_not_detect={', '.join(sorted(case.must_not_detect)) or '<empty>'}\n"
        f"detected={', '.join(sorted(detected)) or '<empty>'}"
    )
    allure.attach(payload, name="case", attachment_type=allure.attachment_type.TEXT)
    missing = case.must_detect - detected
    unexpected = case.must_not_detect & detected
    assert not missing, (case.name, "missing", missing, case.text)
    assert not unexpected, (case.name, "unexpected", unexpected, case.text)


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
