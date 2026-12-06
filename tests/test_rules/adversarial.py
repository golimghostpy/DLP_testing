from __future__ import annotations

from dataclasses import dataclass

# Набор пограничных и конфликтующих кейсов: проверяет и обнаружение, и отсутствие FP.
# Каждый кейс содержит обязательные к обнаружению правила и правила, которых быть не должно.

NBSP = "\u00a0"


@dataclass(frozen=True)
class Case:
    name: str
    text: str
    must_detect: frozenset[str]
    must_not_detect: frozenset[str]


def _case(name: str, text: str, must, must_not) -> Case:
    return Case(
        name=name,
        text=text,
        must_detect=frozenset(must),
        must_not_detect=frozenset(must_not),
    )


def _cross(
    prefix: str,
    entity: str,
    contexts: tuple[str, ...],
    values: tuple[str, ...],
) -> list[Case]:
    cases: list[Case] = []
    for context_index, context in enumerate(contexts):
        for value_index, value in enumerate(values):
            text = context.format(v=value)
            cases.append(
                _case(
                    f"{prefix}-pos-{context_index}-{value_index}",
                    text,
                    (entity,),
                    (),
                )
            )
    return cases


def _negatives(
    prefix: str,
    entity: str,
    items: tuple[tuple[str, str], ...],
) -> list[Case]:
    return [
        _case(f"{prefix}-neg-{index}-{label}", text, (), (entity,))
        for index, (label, text) in enumerate(items)
    ]


PASSPORT_CONTEXTS = (
    "Паспорт РФ: {v}",
    "Паспорт: {v}",
    "Данные паспорта: {v}",
    "Удостоверение личности: {v}",
    "Анкета. Паспорт РФ: {v}. Организация: ООО Ромашка.",
    "Документ, удостоверяющий личность — паспорт: {v}",
    "Предъявлен паспорт гражданина РФ: {v}",
    "Поле «паспорт»: {v}",
    "В графе «паспорт» указано: {v}",
    "Документ: паспорт {v}",
    "Паспортные данные сотрудника: {v}",
)

PASSPORT_VALUES = (
    "5024 123123",
    "5024-123123",
    "5024123123",
    "53 09 788500",
    "78-63-132264",
    "5 0 2 4 1 2 3 1 2 3",
    "6000 521456",
    f"9689{NBSP}396007",
    f"5024{NBSP}123123",
    "50-24-123123",
    "5024 123 123",
    "5-0-2-4-1-2-3-1-2-3",
)

SNILS_CONTEXTS = (
    "СНИЛС: {v}",
    "СНИЛС сотрудника: {v}",
    "Страховое свидетельство: {v}",
    "Пенсионное свидетельство {v}",
    "Страховой номер: {v}",
    "Расчёт страховых взносов. СНИЛС: {v}. Дата: 01.01.2025.",
    "Номер СНИЛС: {v}",
    "Поле «снилс»: {v}",
    "СНИЛС застрахованного лица: {v}",
    "Страховое свидетельство № {v}",
)

SNILS_VALUES = (
    "112-233-445 95",
    "112 233 445 95",
    "11223344595",
    "1 1 2 2 3 3 4 4 5 9 5",
    "001-191-275 87",
    f"356{NBSP}493{NBSP}581{NBSP}20",
    "112-233-445-95",
    "112 233 445-95",
    "999-999-999 01",
    "001 191 275 87",
    f"112{NBSP}233{NBSP}445{NBSP}95",
)

INN_CONTEXTS = (
    "ИНН: {v}",
    "ИНН физ. лица: {v}",
    "ИНН сотрудника: {v}",
    "Идентификационный номер налогоплательщика: {v}",
    "Налогоплательщик: {v}",
    "Договор. ИНН: {v}. Дата: 01.01.2025.",
    "Номер ИНН: {v}",
    "Поле «инн»: {v}",
    "ИНН физического лица: {v}",
    "ИНН налогоплательщика: {v}",
    "Данные ИНН: {v}",
)

INN_VALUES = (
    "500100732259",
    "5060 1482 9466",
    "5060-1482-9466",
    "5 0 6 0 1 4 8 2 9 4 6 6",
    "235193998756",
    "014888836071",
    f"5060{NBSP}1482{NBSP}9466",
    "7777 9245 2341",
    "5001 0073 2259",
    f"2351{NBSP}9399{NBSP}8756",
    "7777-9245-2341",
)

OMS_CONTEXTS = (
    "Полис ОМС: {v}",
    "Номер полиса ОМС: {v}",
    "Медицинский полис: {v}",
    "Полис обязательного медицинского страхования: {v}",
    "ОМС: {v}",
    "Заявление на оформление полиса ОМС, сотрудник Иванов Иван. Номер полиса ОМС: {v}.",
    "Страховой медицинский полис: {v}",
    "Поле «омс»: {v}",
    "Полис ОМС сотрудника: {v}",
    "Номер медицинского полиса: {v}",
    "Данные полиса ОМС: {v}",
)

OMS_VALUES = (
    "3115781567815957",
    "4396 2410 6493 0047",
    "4396-2410-6493-0047",
    "403975 4224699966",
    "86 485 5530 278 9353",
    "4 3 9 6 2 4 1 0 6 4 9 3 0 0 4 7",
    "7721 9500 9700 0011",
    "772195 0097000011",
    "3115 7815 6781 5957",
    f"4396{NBSP}2410{NBSP}6493{NBSP}0047",
    "403975-4224699966",
)

PHONE_CONTEXTS = (
    "Телефон: {v}",
    "Телефон сотрудника: {v}",
    "Мобильный: {v}",
    "Контакт: {v}",
    "Звонок по номеру: {v}",
    "Контактные данные. Телефон {v}. Дата: 01.01.2025.",
    "Тел.: {v}",
    "Поле «телефон»: {v}",
    "Телефон для связи: {v}",
    "Мобильный телефон: {v}",
    "Контакты: {v}",
)

PHONE_VALUES = (
    "+7 (913) 448-53-57",
    "+79134485357",
    "8 (999) 332-71-31",
    "89993327131",
    "8-913-448-53-57",
    "913-448-53-57",
    "9521234567",
    "7 913 448 53 57",
    f"+7{NBSP}(916){NBSP}922-15-55",
    f"+7{NBSP}913{NBSP}448{NBSP}53{NBSP}57",
    "8 999 332 71 31",
    "8 800 555 35 35",
    "9991234567",
)

CARD_CONTEXTS = (
    "Карта: {v}",
    "Номер карты: {v}",
    "Банковская карта: {v}",
    "Карта получателя: {v}",
    "Платёжные данные. Номер карты получателя: {v}. Дата: 01.01.2025.",
    "Visa карта: {v}",
    "Карта мир: {v}",
    "Поле «карта»: {v}",
    "Реквизиты карты: {v}",
    "Пластиковая карта: {v}",
    "Номер банковской карты: {v}",
)

CARD_VALUES = (
    "6012 6285 1825 3993",
    "5760882566364451",
    "6397-7368-6067-2085",
    f"4862{NBSP}6345{NBSP}2368{NBSP}0655",
    "5200 8415-9536 4229",
    "(5977) 8642 9687 9635",
    "4 5 6 5 3 7 5 1 9 7 5 2 8 3 7 0",
    "5807-846549-488716",
    "4012888888881881",
    "4276 1234 5678 9014",
    "5555 5555 5555 4444",
    "4000-0000-0000-0002",
    f"4276{NBSP}1234{NBSP}5678{NBSP}9014",
)


def build_cases() -> list[Case]:
    cases: list[Case] = []

    cases += _cross("passport", "passport", PASSPORT_CONTEXTS, PASSPORT_VALUES)
    cases += [
        _case(f"passport-composite-{index}", text, ("passport",), ())
        for index, text in enumerate(
            (
                "Серия 5024 номер 123123",
                "Серия: 50 24 номер: 123123",
                "Серия 50-24 номер 123123",
                "серия 6000 номер 521456",
                "Серия: 9689 номер 396007",
                "Паспорт: серия 5024 номер 123123",
            )
        )
    ]
    cases += [
        _case(f"passport-noctx-{index}", text, ("passport",), ())
        for index, text in enumerate(
            (
                "Значение: 5024 123123",
                "Код: 5024-123123",
                "Реквизит 5024 123123 указан",
            )
        )
    ]
    cases += _negatives(
        "passport",
        "passport",
        (
            ("order", "Номер заказа 1234567890"),
            ("invoice", "Номер счёта 4081781009"),
            ("document", "Документ № 1234567890"),
            ("series_only", "Серия 1234 без номера"),
            ("date", "Дата 2024.12.11"),
            ("date_short", "Период 2024 12.11"),
            ("wrong_length_1", "Паспорт РФ: 5024 12312"),
            ("wrong_length_2", "Паспорт РФ: 5024 1231234"),
            ("wrong_length_3", "Паспорт РФ: 50241231"),
            ("wrong_length_4", "Паспорт РФ: 50241231234"),
            ("obfuscation_1", "Паспорт РФ: 5024 12312X"),
            ("obfuscation_2", "Паспорт РФ: 50x4 123123"),
            ("compact_without_context", "Значение: 5024123123"),
            ("per_digit_without_context", "Значение: 5 0 2 4 1 2 3 1 2 3"),
            ("series_zero", "Паспорт РФ: 0000 123456"),
            ("series_nine", "Паспорт РФ: 9999 123456"),
            ("no_context_zero", "0000 123456"),
            ("no_context_nine", "9999 123456"),
            ("card_grouped", "Карта: 4276 1234 5678 9014"),
        ),
    )

    cases += _cross("snils", "snils", SNILS_CONTEXTS, SNILS_VALUES)
    cases += _negatives(
        "snils",
        "snils",
        (
            ("wrong_length_1", "СНИЛС: 112-233-445 9"),
            ("wrong_length_2", "СНИЛС: 1122334459"),
            ("wrong_length_3", "СНИЛС: 112-233-445 950"),
            ("obfuscation_1", "СНИЛС: 112-233-445 9X"),
            ("obfuscation_2", "СНИЛС: 112-23X-445 95"),
            ("compact_without_context", "Значение: 11223344595"),
            ("per_digit_without_context", "Значение: 1 1 2 2 3 3 4 4 5 9 5"),
            ("insurance_case", "Страховой случай зарегистрирован под номером 12345678901"),
            ("pension_age", "Пенсионный возраст, коэффициент 12345678901"),
            ("product_code", "Код изделия 123-456-7890"),
        ),
    )

    cases += _cross("inn", "inn", INN_CONTEXTS, INN_VALUES)
    cases += _negatives(
        "inn",
        "inn",
        (
            ("wrong_length_1", "ИНН: 50010073225"),
            ("wrong_length_2", "ИНН: 5001007322599"),
            ("obfuscation", "ИНН: 50010073225X"),
            ("grouped_without_context", "Значение: 5060 1482 9494"),
            ("compact_without_context", "Значение: 500100732259"),
            ("date_without_context", "Период 2024 1234 5678 отчёт"),
            ("tax_levy", "Налог на имущество 123456789012 рублей"),
            ("tax_deduction", "Налоговый вычет, код 123456789012"),
            ("tax_rate", "Налоговая ставка 123456789012"),
            ("article", "Артикул 2024 1234 5678"),
        ),
    )

    cases += _cross("oms", "oms", OMS_CONTEXTS, OMS_VALUES)
    cases += _negatives(
        "oms",
        "oms",
        (
            ("wrong_length_1", "Полис ОМС: 311578156781595"),
            ("wrong_length_2", "Полис ОМС: 31157815678159511"),
            ("obfuscation", "Полис ОМС: 311578156781595X"),
            ("compact_without_context", "Значение: 7721950097000011"),
            ("grouped_without_context", "Значение: 7721 9500 9700 0011"),
            ("kasko", "Страховой полис КАСКО 1234567890123456"),
            ("travel_policy", "Полис путешественника 1234567890123456"),
            ("medical_center", "Медицинский центр, счёт 1234567890123456"),
            ("insurance", "Страховой полис 1234567890123456"),
            ("just_policy", "Полис 1234567890123456"),
            ("medical_insurance", "Медицинская страховка 1234567890123456"),
            ("card_grouped", "Карта: 4276 1234 5678 9014"),
        ),
    )

    cases += _cross("phone", "phone", PHONE_CONTEXTS, PHONE_VALUES)
    cases += _negatives(
        "phone",
        "phone",
        (
            ("short", "Телефон: 913-448-53-5"),
            ("too_long", "Телефон: +7 913 448 53 570"),
            ("obfuscation", "Телефон: 9l3-448-53-57"),
            ("no_context_plus_seven", "Значение: +7 913 448 53 57"),
            ("no_context_eight", "Значение: 8 999 332 71 31"),
            ("no_context_plain", "Значение: 9521234567"),
            ("payment_amount", "Нам поступила выплата 81231231231 рублей"),
            ("tv_word", "Телевизор Samsung, серийный номер 9134840292"),
            ("mobilization_word", "Мобилизация сотрудников, номер 9134840292"),
            ("mail_word", "Почта: 9134840292"),
            ("order_word", "Номер заказа 9134840292"),
        ),
    )

    cases += _cross("card", "card", CARD_CONTEXTS, CARD_VALUES)
    cases.append(
        _case(
            "card-pos-instrumental-plural",
            "пользуйтесь нашими картами, ваш номер 4567 4567 4567 4565",
            ("card",),
            (),
        )
    )
    cases += _negatives(
        "card",
        "card",
        (
            ("invalid_prefix_3", "Карта: 3547 9596 4250 5878"),
            ("invalid_prefix_7", "Карта: 7547 9596 4250 5878"),
            ("wrong_length", "Карта: 4608 5730 0693 486"),
            ("too_long", "Карта: 59778642968796380"),
            ("obfuscation", "Карта: 5479 0478 7720 751X"),
            ("unicode_obfuscation", "Карта: 5662 2038 6304 86l4"),
            ("no_context_grouped", "Значение: 4276 1234 5678 9014"),
            ("no_context_compact", "Значение: 4012888888881881"),
            ("world_word", "Во всём мире действует акция, артикул 4565 3751 9752 8376"),
            ("japan_word", "Japan office reference 4565 3751 9752 8376"),
            ("companion_word", "Companion order 4565 3751 9752 8376"),
            ("visa_application", "Visa application 4565 3751 9752 8376"),
            ("peaceful_word", "Мирный договор подписан, счёт 4276123456789014"),
            ("account", "Номер счёта 40817810099910004312"),
            ("pan_word", "PAN 4565 3751 9752 8376"),
        ),
    )

    cases += [
        _case(
            f"email-pos-{index}",
            text,
            ("email",),
            (),
        )
        for index, text in enumerate(
            (
                "Пишите на user@example.com",
                "Адрес: user.name+tag@mail.example.co.uk",
                "Контакт a_b-c%d@sub.domain.org указан",
                "Почта USER@EXAMPLE.RU",
                "Короткий x@y.io",
                "Сотрудник: ivan.petrov_2024@example.technology.ru",
            )
        )
    ]
    cases += _negatives(
        "email",
        "email",
        (
            ("missing_at", "user.example.org"),
            ("double_at", "user@@example.com"),
            ("missing_zone", "user@example"),
            ("empty_local", "@example.co.uk"),
            ("single_letter_zone", "user@example.c"),
            ("numeric_zone", "user@example.123"),
        ),
    )

    cases += [
        _case(f"cvv-pos-{index}", text, ("cvv",), ())
        for index, text in enumerate(
            (
                "CVV: 481",
                "CVC 260",
                "код безопасности 603",
                "cvv:150",
                "CVV043",
                "CVV461",
                "CVC510",
                "Данные: CVC123",
                "Подтверждение CVV: 999",
                "код безопасности: 001",
            )
        )
    ]
    cases += _negatives(
        "cvv",
        "cvv",
        (
            ("no_context", "943"),
            ("short", "CVV 36"),
            ("long", "CVV 4120"),
            ("invalid_chars", "CVV wAR"),
            ("partial_long", "CVV 123 456"),
            ("wrong_marker", "CVX 123"),
            ("marker_only", "CVV указан в письме"),
        ),
    )

    api_positives = (
        "sk_test_x0r8vDCXhqxIQl6lx84xcpDDCJB6EmNQ",
        "sk_live_Mt8aNGnhVxkyAs3MtoQ2KQlRVJE5DA6y",
        "pk_test_FbBe6QijOz1lC5fC-23fIHvXQ2uEjPzVN",
        "sk_k0A5Z28ffrATiUvKLwvfBASfESlyt",
        "pk_live_abcdefghijklmnopqrstuvwxyz123456",
        "sk_" + "a" * 29,
    )
    cases += [
        _case(f"api-pos-{index}", f"Конфигурация: {value}", ("api_key",), ())
        for index, value in enumerate(api_positives)
    ]
    cases += _negatives(
        "api",
        "api_key",
        (
            ("short", "sk_dSG4"),
            ("wrong_prefix", "xoxb_WHsk9COGZFNe7iEj02hIo1m4IOnG911D"),
            ("valid_prefix_short", "sk_HFSYp5nf1KGu9AvilknkEDDXYZ8R"),
            ("task_word", "task_abcdefghijklmnopqrstuvwxyz123456"),
            ("tok_word", "tok_abcdefghijklmnopqrstuvwxyz123456"),
        ),
    )

    cases += [
        _case(f"password-pos-{index}", text, ("password",), ())
        for index, text in enumerate(
            (
                "password=9+^HatgqY@0",
                "пароль: ATY8PghY3^90",
                "pwd = A)1lBHEufp",
                "password=e3zJCWHj",
                "pswd=ABCdef123",
                "Пароль: Qwerty_2026",
                "password\t: A1b2C3d4",
            )
        )
    ]
    cases += _negatives(
        "password",
        "password",
        (
            ("no_context", "pswd"),
            ("short", "password=6otGve8"),
            ("required", "password: required"),
            ("changeme", "password: changeme"),
            ("example", "password: example123"),
            ("self", "password=password123"),
            ("angle", "password: <your_password>"),
            ("russian", "пароль: обязательно"),
        ),
    )

    mixed_positive = (
        "Кадровое дело сотрудника Иванов Иван Иванович. "
        "Паспорт РФ: 5024 123123. СНИЛС: 112-233-445 95. "
        "ИНН физ. лица: 500100732259. Полис ОМС: 3115781567815957. "
        "Телефон: +79134485357. E-mail: user@example.com. "
        "Платёжные данные: карта 6012 6285 1825 3993, код подтверждения CVV: 481. "
        "Конфигурация: sk_test_x0r8vDCXhqxIQl6lx84xcpDDCJB6EmNQ, password=9+^HatgqY@0."
    )
    cases.append(
        _case(
            "mixed-positive-all",
            mixed_positive,
            (
                "passport",
                "snils",
                "inn",
                "oms",
                "phone",
                "email",
                "card",
                "cvv",
                "api_key",
                "password",
            ),
            (),
        )
    )
    mixed_negative = (
        "Кадровое дело сотрудника Петров Петр Петрович. "
        "Номер заказа 1234567890. СНИЛС: 112-233-445 9. "
        "Налог на имущество 123456789012. Страховой полис КАСКО 1234567890123456. "
        "Телефон: 913-448-53-5. Не указан. "
        "Платёжные данные: Значение 4276 1234 5678 9014. "
        "Конфигурация: sk_dSG4, password: required."
    )
    cases.append(
        _case(
            "mixed-negative-confusables",
            mixed_negative,
            (),
            ("passport", "snils", "inn", "oms", "phone", "card", "api_key", "password"),
        )
    )

    return cases
