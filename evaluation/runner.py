from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from src.analyzer import Analyzer, Finding, Rule
from src.dlp import DLP
from .parsers import Sample

ENGINES = ("pipeline", "analyzer")
STATUSES = ("TP", "TN", "FP", "FN")


@dataclass(frozen=True)
class Observation:
    file: str
    format: str
    polarity: str
    category: str
    record_id: str
    declared_entity: str
    scenario: str
    rule: str
    rule_category: str
    expected: bool
    fired: bool
    status: str
    matched_values: str
    start: int | None
    end: int | None
    evidence: str
    snippet: str


def _status(expected: bool, fired: bool) -> str:
    if expected and fired:
        return "TP"
    if expected:
        return "FN"
    if fired:
        return "FP"
    return "TN"


def _snippet(text: str, start: int, end: int, radius: int = 60) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    prefix = "…" if left > 0 else ""
    suffix = "…" if right < len(text) else ""
    return prefix + text[left:right].replace("\n", " ") + suffix


def _snippet_around_value(text: str, value: str | None, radius: int = 60) -> str:
    if not value:
        return ""
    index = text.find(value)
    if index < 0:
        return ""
    return _snippet(text, index, index + len(value), radius)


class Inspector:
    def __init__(self, engine: str = "pipeline", rules_path: Path | str | None = None) -> None:
        if engine not in ENGINES:
            raise ValueError(f"неизвестный движок: {engine}")
        self.engine = engine
        path = Path(rules_path) if rules_path is not None else None
        self.rules: list[Rule] = Analyzer.load_rules(path) if path else Analyzer.load_rules()
        if engine == "pipeline":
            self._pipeline = DLP(Analyzer(self.rules))
            self.validator = self._pipeline.validator
        else:
            self._analyzer = Analyzer(self.rules)
            self.validator = DLP(Analyzer(self.rules)).validator

    def inspect(self, text: str) -> list[Finding]:
        if self.engine == "pipeline":
            return self._pipeline.inspect(text)
        return [
            Finding(
                rule=candidate.rule.name,
                category=candidate.rule.category,
                entity=candidate.rule.entity,
                value=candidate.value,
                start=candidate.start,
                end=candidate.end,
            )
            for candidate in self._analyzer.scan(text)
        ]


class Runner:
    def __init__(self, inspector: Inspector | None = None) -> None:
        self.inspector = inspector if inspector is not None else Inspector()
        self.rules = list(self.inspector.rules)

    def run(self, samples: Iterable[Sample]) -> list[Observation]:
        observations: list[Observation] = []
        for sample in samples:
            findings = self.inspector.inspect(sample.text)
            by_rule: dict[str, list[Finding]] = defaultdict(list)
            for finding in findings:
                by_rule[finding.rule].append(finding)

            for rule in self.rules:
                group = by_rule.get(rule.name, [])
                fired = bool(group)
                expected = rule.name in sample.labels
                first = group[0] if group else None
                if first is not None:
                    evidence = first.value
                    snippet = _snippet(sample.text, first.start, first.end)
                else:
                    evidence = sample.declared_value or ""
                    snippet = _snippet_around_value(sample.text, sample.declared_value)
                observations.append(
                    Observation(
                        file=sample.path,
                        format=sample.fmt,
                        polarity=sample.polarity,
                        category=sample.category,
                        record_id=sample.record_id,
                        declared_entity=sample.entity,
                        scenario=sample.scenario,
                        rule=rule.name,
                        rule_category=rule.category,
                        expected=expected,
                        fired=fired,
                        status=_status(expected, fired),
                        matched_values=" | ".join(item.value for item in group),
                        start=first.start if first is not None else None,
                        end=first.end if first is not None else None,
                        evidence=evidence,
                        snippet=snippet,
                    )
                )
        return observations
