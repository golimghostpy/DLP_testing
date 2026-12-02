from __future__ import annotations

from .analyzer import Analyzer, Candidate, Finding, Rule


# Класс-модуль: единый интерфейс инспекции на базе RegEx-анализатора.
class DLP:
    def __init__(self, analyzer: Analyzer | None = None) -> None:
        self.analyzer = analyzer if analyzer is not None else Analyzer()

    @classmethod
    def from_rules(cls, rules: list[Rule]) -> "DLP":
        return cls(Analyzer(rules))

    def scan(self, text: str) -> list[Candidate]:
        return self.analyzer.scan(text)

    def inspect(self, text: str) -> list[Finding]:
        return [
            Finding(
                rule=candidate.rule.name,
                category=candidate.rule.category,
                entity=candidate.rule.entity,
                value=candidate.value,
                start=candidate.start,
                end=candidate.end,
            )
            for candidate in self.scan(text)
        ]
