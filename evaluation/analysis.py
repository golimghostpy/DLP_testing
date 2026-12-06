from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable

from src.analyzer import Rule
from src.validator import Validator
from .runner import Observation

CHECKSUM_RULES = {
    "card": ("validate_card", "алгоритм Луна"),
    "snils": ("validate_snils", "контрольное число СНИЛС (mod 101)"),
    "inn": ("validate_inn", "контрольные цифры ИНН (mod 11)"),
    "oms": ("validate_oms", "контрольное число полиса ОМС (mod 10)"),
}
CONTEXT_RULES = {"cvv", "password", "api_key"}
BOUNDARY_RULES = {"email", "phone", "passport"}


def _first_value(observation: Observation) -> str:
    for value in observation.matched_values.split(" | "):
        if value:
            return value
    return ""


def classify_false_positive(observation: Observation, validator: Validator) -> tuple[str, str]:
    rule = observation.rule
    value = _first_value(observation)

    if rule in CHECKSUM_RULES:
        method, label = CHECKSUM_RULES[rule]
        if value and not getattr(validator, method)(value):
            return (
                "Структурные",
                f"Добавить структурную проверку ({label}): недопустимое значение отсекается до инцидента",
            )
        return (
            "Контекстные",
            "Значение проходит структурную проверку, но не относится к целевой сущности: уточнить контекст",
        )

    if observation.category == "mixed":
        return (
            "Контекстные",
            "Добавить контекстные или негативные проверки для исключения cross-entity совпадений",
        )

    if rule in CONTEXT_RULES:
        return ("Контекстные", "Усилить обязательный контекстный маркер срабатывания")

    if rule in BOUNDARY_RULES:
        return ("Синтаксические", "Уточнить границы слова и допустимые разделители в шаблоне")

    return ("Контекстные", "Уточнить контекстные условия срабатывания правила")


def classify_false_negative(
    observation: Observation,
    rules: dict[str, Rule],
    validator: Validator,
) -> tuple[str, str]:
    declared = observation.declared_value or observation.evidence

    if declared and observation.rule in CHECKSUM_RULES:
        method, label = CHECKSUM_RULES[observation.rule]
        if not getattr(validator, method)(declared):
            return (
                "Структурные",
                f"Ослабить структурную проверку ({label}): эталонное значение ошибочно отвергается",
            )

    rule = rules.get(observation.rule)
    if declared and rule is not None:
        if re.search(rule.pattern, declared, re.IGNORECASE) is None:
            return (
                "Синтаксические",
                "Расширить шаблон: не покрыт формат или разделители эталонного значения",
            )

    return ("Синтаксические", "Уточнить границы слова и контекстные условия шаблона")


def build_registry(
    observations: Iterable[Observation],
    rules: Iterable[Rule],
    validator: Validator,
) -> list[dict[str, object]]:
    by_name = {rule.name: rule for rule in rules}
    rows: list[dict[str, object]] = []

    for observation in observations:
        if observation.status not in ("FP", "FN"):
            continue
        if observation.status == "FP":
            cause, recommendation = classify_false_positive(observation, validator)
            priority = "medium"
        else:
            cause, recommendation = classify_false_negative(observation, by_name, validator)
            priority = "high"

        rows.append(
            {
                "rule": observation.rule,
                "rule_category": observation.rule_category,
                "status": observation.status,
                "polarity": observation.polarity,
                "category": observation.category,
                "format": observation.format,
                "file": observation.file,
                "record_id": observation.record_id,
                "declared_entity": observation.declared_entity,
                "scenario": observation.scenario,
                "matched_values": observation.matched_values,
                "evidence": observation.evidence,
                "snippet": observation.snippet,
                "cause": cause,
                "recommendation": recommendation,
                "priority": priority,
            }
        )

    order = {"FN": 0, "FP": 1}
    rows.sort(key=lambda row: (order[str(row["status"])], str(row["rule"]), str(row["file"])))
    return rows


def cause_summary(rows: Iterable[dict[str, object]]) -> dict[str, int]:
    return dict(Counter(str(row["cause"]) for row in rows))
