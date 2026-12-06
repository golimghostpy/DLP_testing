from __future__ import annotations

from .analyzer import Analyzer, Candidate, Finding, Rule, _RULE_VALIDATOR_DEFAULT
from .validator import Validator


# Класс-модуль: объединяет анализатор и валидатор в единый конвейер инспекции.
class DLP:
    def __init__(self, analyzer: Analyzer | None = None, validator: Validator | None = None) -> None:
        # Зависимости можно подменить, что упрощает тестирование отдельных уровней.
        self.analyzer = analyzer if analyzer is not None else Analyzer()
        self.validator = validator if validator is not None else Validator()

    @classmethod
    def from_rules(cls, rules: list[Rule]) -> "DLP":
        # Сборка инспекции из уже загруженного реестра правил.
        return cls(Analyzer(rules))

    def scan(self, text: str) -> list[Candidate]:
        # Публичный доступ к кандидатам нужен тестам поиска паттернов.
        return self.analyzer.scan(text)

    def _full_match(self, text: str, candidate: Candidate) -> str | None:
        # Полное совпадение (вместе с маркером) нужно контекстным валидаторам.
        for rule, regex in self.analyzer.compiled:
            if rule.name != candidate.rule.name:
                continue
            for match in regex.finditer(text):
                groups = match.groupdict()
                names = [
                    name
                    for name in groups
                    if name.startswith("value") and groups[name] is not None
                ]
                if names:
                    start = min(match.start(name) for name in names)
                    end = max(match.end(name) for name in names)
                else:
                    start, end = match.span()
                if start == candidate.start and end == candidate.end:
                    return match.group(0)
        return None

    def _validator_input(self, text: str, candidate: Candidate) -> tuple[str | None, str]:
        # _RULE_VALIDATOR_DEFAULT → используем validate_<name>; None → без валидации.
        validator_attr = getattr(candidate.rule, "validator", _RULE_VALIDATOR_DEFAULT)
        if validator_attr is None:
            return None, candidate.value
        if validator_attr is _RULE_VALIDATOR_DEFAULT:
            validator_attr = f"validate_{candidate.rule.name}"
        validator_name = validator_attr
        base = validator_name[len("validate_"):] if validator_name.startswith("validate_") else validator_name
        value = candidate.value
        full_regex = getattr(self.validator, f"{base}_full", None)
        if full_regex is not None and full_regex.fullmatch(value) is None:
            full = self._full_match(text, candidate)
            if full is not None:
                value = full
        return validator_name, value

    def inspect(self, text: str) -> list[Finding]:
        # Кандидат становится находкой только после успешной валидации.
        # Если правило не требует валидации (validator=None), кандидат сразу становится находкой.
        findings: list[Finding] = []
        for candidate in self.scan(text):
            validator_name, value = self._validator_input(text, candidate)
            if validator_name is not None and not self.validator.validate(validator_name, value):
                continue
            findings.append(
                Finding(
                    rule=candidate.rule.name,
                    category=candidate.rule.category,
                    entity=candidate.rule.entity,
                    value=candidate.value,
                    start=candidate.start,
                    end=candidate.end,
                )
            )
        return findings
