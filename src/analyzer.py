from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

# Реестр правил хранится рядом с модулем, чтобы путь не зависел от каталога запуска.
RULES_PATH = Path(__file__).with_name("rules.yml")

# Маркеры задаются на верхнем уровне YAML и подставляются в шаблоны правил.
MARKER_TOKEN = re.compile(r"\*([A-Za-z_][A-Za-z0-9_]*)|\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
MARKER_SUFFIX = "_markers"


# Sentinel: правило использует валидатор по умолчанию (validate_<name>).
# None означает явное отсутствие валидации.
_RULE_VALIDATOR_DEFAULT = object()


# Rule - описание одного правила из YAML.
@dataclass(frozen=True)
class Rule:
    name: str
    category: str
    entity: str
    description: str
    pattern: str
    validator: str | None = _RULE_VALIDATOR_DEFAULT


# Finding - сущность, обнаруженная RegEx-анализатором.
@dataclass(frozen=True)
class Finding:
    rule: str
    category: str
    entity: str
    value: str
    start: int
    end: int


# Candidate - структурное совпадение RegEx.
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
        # Верхнеуровневые *_markers are просто подставляемые regex-фрагменты.
        markers = {
            key: value
            for key, value in payload.items()
            if isinstance(key, str) and key.endswith(MARKER_SUFFIX) and isinstance(value, str)
        } if isinstance(payload, dict) else {}
        entries = payload["rules"] if isinstance(payload, dict) else payload
        rules: list[Rule] = []
        for entry in entries:
            pattern = Analyzer._expand_markers(entry["pattern"], markers)
            # validator: null → None (без валидации); отсутствие поля → _RULE_VALIDATOR_DEFAULT.
            validator = (
                None if "validator" in entry else _RULE_VALIDATOR_DEFAULT
            )
            rules.append(
                Rule(
                    name=entry["name"],
                    category=entry["category"],
                    entity=entry["entity"],
                    description=entry.get("description", ""),
                    pattern=pattern,
                    validator=validator,
                )
            )
        return rules

    @staticmethod
    def _expand_markers(pattern: str, markers: dict[str, str]) -> str:
        # Поддерживаются формы *marker и ${marker}; подстановка без раскрытия backslash.
        def replace(match: re.Match[str]) -> str:
            name = match.group(1) or match.group(2)
            if name not in markers:
                raise ValueError(f"неизвестный маркер {name}")
            return markers[name]

        return MARKER_TOKEN.sub(replace, pattern)

    def scan(self, text: str) -> list[Candidate]:
        candidates = []
        for rule, regex in self.compiled:
            for match in regex.finditer(text):
                # Поддержка именованных групп value*: собираем все части значения,
                # чтобы составные формы (серия + номер) давали единую сущность.
                gd = match.groupdict()
                value_groups = [
                    (name, gd[name]) for name in gd if name.startswith("value") and gd[name] is not None
                ]
                if value_groups:
                    value = " ".join(group_value for _, group_value in value_groups)
                    start = min(match.start(name) for name, _ in value_groups)
                    end = max(match.end(name) for name, _ in value_groups)
                else:
                    value = match.group(0)
                    start, end = match.start(), match.end()
                candidates.append(Candidate(rule=rule, value=value, start=start, end=end))
        # Стабильный порядок результатов по позиции в тексте.
        candidates.sort(key=lambda item: (item.start, item.end, item.rule.name))
        return candidates


# Обратная совместимость с прежним функциональным API загрузки правил.
load_rules = Analyzer.load_rules
