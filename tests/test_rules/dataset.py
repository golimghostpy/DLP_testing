from __future__ import annotations

import random

from faker import Faker

from .config import (
    CONTEXT_TEMPLATES,
    DEFAULT_REPEAT,
    DEFAULT_SEED,
    POLARITIES,
    PRIMARY_CATEGORIES,
    BuildContext,
    Record,
)
from .specs import ENTITY_SPECS

# Сборка записей: для каждой сущности создается контекст со значением.
def make_context(context: BuildContext, value: str, context_template: str | None = None) -> str:
    # Контекст имитирует деловой документ; подстановка делает значение естественным.
    name = context.fake.name()
    company = context.fake.company()
    date = context.fake.date_between(start_date="-2y", end_date="today").strftime("%d.%m.%Y")
    template = context_template or CONTEXT_TEMPLATES[context.entity]
    return template.format(
        value=value,
        name=name,
        company=company,
        date=date,
    )


def mixed_document(fake: Faker, values: dict[str, str]) -> str:
    # Смешанный документ содержит все типы сущностей в одном тексте.
    return (
        f"Кадровое дело сотрудника {fake.name()}. "
        f"Паспорт РФ: {values['passport']}. СНИЛС: {values['snils']}. "
        f"ИНН физ. лица: {values['inn']}. Полис ОМС: {values['oms']}. "
        f"Телефон: {values['phone']}. E-mail: {values['email']}. "
        f"Платежные данные: карта {values['card']}, код подтверждения {values['cvv']}. "
        f"Конфигурация: {values['api_key']}, {values['password']}."
    )


def _pick_mixed_value(context: BuildContext, spec, polarity: str) -> str:
    # Выбирает одно представление сущности для mixed-записи нужной полярности.
    variants = spec.positive if polarity == "positive" else spec.negative
    # Кейсы с собственным контекстом не подходят для общего mixed-документа.
    compatible = [variant for variant in variants if variant.context_template is None]
    variant = context.rng.choice(compatible or variants)
    return variant.operation(spec.base(context), context)


def build_records(
    seed: int = DEFAULT_SEED,
    repeat: int = DEFAULT_REPEAT,
) -> dict[tuple[str, str], list[Record]]:
    if repeat < 1:
        raise ValueError("repeat должен быть не меньше 1")
    # Детерминированная генерация: одинаковый seed дает одинаковый набор.
    rng = random.Random(seed)
    fake = Faker("ru_RU")
    fake.seed_instance(seed)
    records: dict[tuple[str, str], list[Record]] = {}

    # Категорийные наборы: каждая запись проверяет один сценарий одной сущности.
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
                        items.append(
                            Record(
                                entity,
                                variant.name,
                                value,
                                make_context(context, value, variant.context_template),
                            )
                        )
            records[(category, polarity)] = items

    # Mixed-набор: отдельный документ на сущность, чтобы строки не дублировались.
    for polarity in POLARITIES:
        mixed_items: list[Record] = []
        for _ in range(repeat):
            for entity, spec in ENTITY_SPECS.items():
                context = BuildContext(rng, fake, entity, spec.base)
                values = {
                    name: _pick_mixed_value(
                        BuildContext(rng, fake, name, item.base), item, polarity
                    )
                    for name, item in ENTITY_SPECS.items()
                }
                # Целевая сущность получает свое значение; остальные создают фон cross-entity.
                target = values[entity]
                document = mixed_document(fake, values)
                mixed_items.append(Record(entity, "cross_entity", target, document))
        records[("mixed", polarity)] = mixed_items

    return records
