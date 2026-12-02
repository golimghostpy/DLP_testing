from __future__ import annotations

from .analyzer import Analyzer, Candidate, Finding, Rule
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

    def inspect(self, text: str) -> list[Finding]:
        # Кандидат становится находкой только после успешной валидации.
        findings: list[Finding] = []
        for candidate in self.scan(text):
            validator_name = getattr(
                candidate.rule, "validator", f"validate_{candidate.rule.name}"
            )
            if not self.validator.validate(validator_name, candidate.value):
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
