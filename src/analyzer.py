from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from .validator import VALIDATORS

RULES_PATH = Path(__file__).with_name("rules.yml")

_FLAGS = {
    "IGNORECASE": re.IGNORECASE,
    "MULTILINE": re.MULTILINE,
    "DOTALL": re.DOTALL,
}


@dataclass(frozen=True)
class Rule:
    name: str
    category: str
    entity: str
    description: str
    pattern: str
    validator: str
    flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Finding:
    rule: str
    category: str
    entity: str
    value: str
    start: int
    end: int


@dataclass(frozen=True)
class Candidate:
    rule: Rule
    value: str
    start: int
    end: int
    validated: bool


def load_rules(path: Path = RULES_PATH) -> list[Rule]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    entries = payload["rules"] if isinstance(payload, dict) else payload
    rules: list[Rule] = []
    for entry in entries:
        flags = tuple(entry.get("flags") or ())
        unknown = set(flags) - set(_FLAGS)
        if unknown:
            raise ValueError(f"{entry['name']}: неизвестные флаги {sorted(unknown)}")
        if entry["validator"] not in VALIDATORS:
            raise ValueError(f"{entry['name']}: неизвестный валидатор {entry['validator']}")
        rules.append(
            Rule(
                name=entry["name"],
                category=entry["category"],
                entity=entry["entity"],
                description=entry.get("description", ""),
                pattern=entry["pattern"],
                validator=entry["validator"],
                flags=flags,
            )
        )
    return rules


def compile_rules(rules: list[Rule]) -> list[tuple[Rule, re.Pattern[str]]]:
    compiled: list[tuple[Rule, re.Pattern[str]]] = []
    for rule in rules:
        flags = 0
        for flag in rule.flags:
            flags |= _FLAGS[flag]
        compiled.append((rule, re.compile(rule.pattern, flags)))
    return compiled


def scan(text: str, rules: list[Rule] | None = None) -> list[Candidate]:
    compiled = compile_rules(rules if rules is not None else load_rules())
    candidates: list[Candidate] = []
    for rule, regex in compiled:
        validator = VALIDATORS[rule.validator]
        for match in regex.finditer(text):
            value = match.group(0)
            candidates.append(
                Candidate(
                    rule=rule,
                    value=value,
                    start=match.start(),
                    end=match.end(),
                    validated=validator(value),
                )
            )
    candidates.sort(key=lambda item: (item.start, item.end, item.rule.name))
    return candidates


def analyze(text: str, rules: list[Rule] | None = None) -> list[Finding]:
    return [
        Finding(
            rule=candidate.rule.name,
            category=candidate.rule.category,
            entity=candidate.rule.entity,
            value=candidate.value,
            start=candidate.start,
            end=candidate.end,
        )
        for candidate in scan(text, rules)
        if candidate.validated
    ]
