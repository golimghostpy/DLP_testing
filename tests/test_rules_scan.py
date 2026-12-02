from __future__ import annotations

import re

import pytest

from src.analyzer import Analyzer
from src.dlp import DLP
from src.validator import Validator
from tests.test_rules.config import DEFAULT_SEED, PRIMARY_CATEGORIES, Record
from tests.test_rules.dataset import build_records

# Один экземпляр конвейера используется всеми параметризованными тестами.
dlp = DLP()
analyzer = dlp.analyzer
validator = dlp.validator
records = build_records(DEFAULT_SEED)

# Запрещённые конструкции: обходные проверки мешают требуемой оптимизации правил.
LOOKAROUNDS = ("(?=", "(?!", "(?<=", "(?<!")

# Негативные сценарии, которые всё же проходят RegEx и отсеиваются только валидатором.
PATTERN_NEGATIVE_SCENARIOS = {
    ("passport", "forbidden_series"),
    ("snils", "checksum_invalid"),
    ("snils", "boundary"),
    ("inn", "checksum_invalid"),
    ("oms", "checksum_invalid"),
    ("phone", "wrong_prefix"),
    ("card", "checksum_invalid"),
    ("api_key", "whitespace"),
}

# id параметра сохраняет категорию и сценарий в отчёте pytest.
POSITIVE_RECORDS = [
    pytest.param(record, id=f"{category}-{record.entity}-{index}-{record.scenario}")
    for category in PRIMARY_CATEGORIES
    for index, record in enumerate(records[(category, "positive")])
]
# Для негативных кейсов храним и ожидание паттерна, и данные для полного конвейера.
NEGATIVE_CASES = [
    (
        record,
        (record.entity, record.scenario) in PATTERN_NEGATIVE_SCENARIOS,
        f"{category}-{record.entity}-{index}-{record.scenario}",
    )
    for category in PRIMARY_CATEGORIES
    for index, record in enumerate(records[(category, "negative")])
]
NEGATIVE_RECORDS = [pytest.param(record, id=test_id) for record, _, test_id in NEGATIVE_CASES]
NEGATIVE_PATTERN_CASES = [
    pytest.param(record, expected, id=test_id) for record, expected, test_id in NEGATIVE_CASES
]


@pytest.mark.parametrize("record", POSITIVE_RECORDS)
def test_positive_cases_are_detected_by_pipeline(record: Record) -> None:
    # 1. Полный конвейер: позитивный кейс должен быть распознан.
    detected = {item.rule for item in dlp.inspect(record.context)}
    assert record.entity in detected, (record.entity, record.scenario, record.value)


@pytest.mark.parametrize("record", NEGATIVE_RECORDS)
def test_negative_cases_are_rejected_by_pipeline(record: Record) -> None:
    # 2. Полный конвейер: негативный кейс не должен дать находку.
    detected = {item.rule for item in dlp.inspect(record.context)}
    assert record.entity not in detected, (record.entity, record.scenario, record.value)


@pytest.mark.parametrize("record", POSITIVE_RECORDS)
def test_analyzer_finds_patterns_in_positive_cases(record: Record) -> None:
    # 3. Только анализатор: проверяем свойства правил и наличие кандидата.
    assert isinstance(analyzer, Analyzer)
    assert isinstance(validator, Validator)
    assert analyzer.GLOBAL_FLAGS == re.IGNORECASE
    assert analyzer.rules and len(analyzer.rules) == len(analyzer.compiled)
    for rule, regex in analyzer.compiled:
        assert rule.pattern == rule.pattern.lower(), (rule.name, rule.pattern)
        assert not any(token in rule.pattern for token in LOOKAROUNDS), rule.name
        assert regex.flags & re.IGNORECASE, rule.name
    detected = {item.rule.name for item in analyzer.scan(record.context)}
    assert record.entity in detected, (record.entity, record.scenario, record.value)


@pytest.mark.parametrize(("record", "expected"), NEGATIVE_PATTERN_CASES)
def test_analyzer_finds_patterns_in_negative_cases(record: Record, expected: bool) -> None:
    # 4. Только анализатор: паттерн либо не срабатывает, либо даёт кандидата на отсев.
    detected = {
        item.rule.name
        for item in analyzer.scan(record.context)
        if item.rule.name == record.entity
    }
    assert bool(detected) is expected, (record.entity, record.scenario, record.value)
