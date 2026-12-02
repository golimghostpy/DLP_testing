from __future__ import annotations

import random

from faker import Faker

from .config import (
    CONTEXT_TEMPLATES,
    DEFAULT_SEED,
    POLARITIES,
    PRIMARY_CATEGORIES,
    BuildContext,
    Record,
)
from .specs import ENTITY_SPECS

# сборка записей
def make_context(context: BuildContext, value: str) -> str:
    name = context.fake.name()
    company = context.fake.company()
    date = context.fake.date_between(start_date="-2y", end_date="today").strftime("%d.%m.%Y")
    return CONTEXT_TEMPLATES[context.entity].format(
        value=value,
        name=name,
        company=company,
        date=date,
    )


def mixed_document(fake: Faker, values: dict[str, str]) -> str:
    return (
        f"Кадровое дело сотрудника {fake.name()}. "
        f"Паспорт РФ: {values['passport']}. СНИЛС: {values['snils']}. "
        f"ИНН физ. лица: {values['inn']}. Полис ОМС: {values['oms']}. "
        f"Телефон: {values['phone']}. E-mail: {values['email']}. "
        f"Платёжные данные: карта {values['card']}, код подтверждения {values['cvv']}. "
        f"Конфигурация: {values['api_key']}, {values['password']}."
    )


def build_records(seed: int = DEFAULT_SEED, repeat: int = 1) -> dict[tuple[str, str], list[Record]]:
    if repeat < 1:
        raise ValueError("repeat должен быть не меньше 1")
    rng = random.Random(seed)
    fake = Faker("ru_RU")
    fake.seed_instance(seed)
    records: dict[tuple[str, str], list[Record]] = {}

    for category in PRIMARY_CATEGORIES:
        for polarity in POLARITIES:
            items: list[Record] = []
            for entity, spec in ENTITY_SPECS.items():
                if spec.category != category:
                    continue
                variants = spec.positive if polarity == "positive" else spec.negative
                for variant in variants:
                    for _ in range(repeat):
                        context = BuildContext(rng, fake, entity, spec.base)
                        value = variant.operation(spec.base(context), context)
                        items.append(Record(entity, variant.name, value, make_context(context, value)))
            records[(category, polarity)] = items

    for polarity in POLARITIES:
        candidates: dict[str, list[str]] = {}
        for category in PRIMARY_CATEGORIES:
            for record in records[(category, polarity)]:
                candidates.setdefault(record.entity, []).append(record.value)
        mixed_items: list[Record] = []
        for _ in range(repeat):
            values = {
                entity: rng.choice(options)
                for entity, options in candidates.items()
            }
            document = mixed_document(fake, values)
            mixed_items.extend(
                Record(entity, "cross_entity", value, document)
                for entity, value in values.items()
            )
        records[("mixed", polarity)] = mixed_items

    return records
