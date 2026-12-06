from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from faker import Faker

# настройки генерации
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SEED = 20260421
DEFAULT_REPEAT = 10
DOMAINS = ("example.ru", "example.com", "example.org", "example.co.uk")
PHONE_CODES = ("912", "913", "916", "921", "999")
CARD_PREFIXES = ("4", "5", "6")
API_PREFIXES = ("sk_live_", "pk_test_", "sk_test_")
NBSP = "\u00a0"
POLARITIES = ("positive", "negative")
PRIMARY_CATEGORIES = ("personalData", "payment", "credentials")
CATEGORIES = (*PRIMARY_CATEGORIES, "mixed")

# шаблоны записи телефона
PHONE_PATTERNS = {
    "formatted": "+7 ({code}) {first}-{middle}-{last}",
    "compact": "+7{code}{first}{middle}{last}",
    "eight_prefix": "8 ({code}) {first}-{middle}-{last}",
    "hyphenated": "+7-{code}-{first}-{middle}-{last}",
    "long": "8{code}{first}{middle}{last}",
    "international": "+7 {code} {first} {middle} {last}",
    "unicode_separators": f"+7{NBSP}({{code}}){NBSP}{{first}}-{{middle}}-{{last}}",
}

# контекст для сущностей
CONTEXT_TEMPLATES = {
    "passport": "Кадровая служба: анкета сотрудника {name} от {date}. Паспорт РФ: {value}. Организация: {company}.",
    "snils": "Расчет страховых взносов, сотрудник {name}. СНИЛС: {value}. Дата: {date}.",
    "inn": "Договор с контрагентом {company} от {date}. ИНН физ. лица: {value}.",
    "oms": "Заявление на оформление полиса ОМС, сотрудник {name}. Номер полиса: {value}.",
    "phone": "Контактные данные сотрудника {name}: телефон {value}. Дата обновления: {date}.",
    "email": "Уведомление для сотрудника {name} отправлено на адрес {value}. Дата: {date}.",
    "card": "Платежная ведомость {company} от {date}. Номер карты получателя: {value}.",
    "cvv": "Платежная операция от {date}. Данные для подтверждения: {value}.",
    "api_key": "Конфигурация интеграции сервиса {company}. Значение {value} найдено в файле настроек.",
    "password": "Журнал диагностики конфигурации {company}: {value}. Дата: {date}.",
}


@dataclass(frozen=True)
class Record:
    entity: str
    scenario: str
    value: str
    context: str


@dataclass(frozen=True)
class BuildContext:
    rng: random.Random
    fake: Faker
    entity: str
    base_factory: Callable[[BuildContext], str]

    def new_base(self) -> str:
        return self.base_factory(self)


BaseFactory = Callable[[BuildContext], str]
Operation = Callable[[BuildContext, str], str]


@dataclass(frozen=True)
class Variant:
    name: str
    operation: Operation
    context_template: str | None = None


@dataclass(frozen=True)
class EntitySpec:
    category: str
    base: BaseFactory
    positive: tuple[Variant, ...]
    negative: tuple[Variant, ...]
