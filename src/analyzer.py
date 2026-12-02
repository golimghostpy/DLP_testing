from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

# Реестр правил хранится рядом с модулем, чтобы путь не зависел от каталога запуска.
RULES_PATH = Path(__file__).with_name("rules.yml")


# Rule — описание одного правила из YAML.
@dataclass(frozen=True)
class Rule:
    name: str
    category: str
    entity: str
    description: str
    pattern: str


# Finding — сущность, обнаруженная RegEx-анализатором.
@dataclass(frozen=True)
class Finding:
    rule: str
    category: str
    entity: str
    value: str
    start: int
    end: int


# Candidate — структурное совпадение RegEx.
@dataclass(frozen=True)
class Candidate:
    rule: Rule
    value: str
    start: int
    end: int


# Анализатор: поиск сущностей по скомпилированным RegEx.
class Analyzer:
    # Единый флаг для всех правил: шаблоны пишутся в нижнем регистре.
    GLOBAL_FLAGS = re.IGNORECASE

    def __init__(self, rules: list[Rule] | None = None) -> None:
        self.rules = rules if rules is not None else self.load_rules()
        # Компиляция выполняется один раз на весь жизненный цикл анализатора.
        self.compiled = [
            (rule, re.compile(rule.pattern, self.GLOBAL_FLAGS)) for rule in self.rules
        ]

    @staticmethod
    def load_rules(path: Path = RULES_PATH) -> list[Rule]:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
        entries = payload["rules"] if isinstance(payload, dict) else payload
        rules: list[Rule] = []
        for entry in entries:
            rules.append(
                Rule(
                    name=entry["name"],
                    category=entry["category"],
                    entity=entry["entity"],
                    description=entry.get("description", ""),
                    pattern=entry["pattern"],
                )
            )
        return rules

    def scan(self, text: str) -> list[Candidate]:
        candidates = [
            Candidate(rule=rule, value=match.group(0), start=match.start(), end=match.end())
            for rule, regex in self.compiled
            for match in regex.finditer(text)
        ]
        # Стабильный порядок результатов по позиции в тексте.
        candidates.sort(key=lambda item: (item.start, item.end, item.rule.name))
        return candidates


# Обратная совместимость с прежним функциональным API загрузки правил.
load_rules = Analyzer.load_rules
