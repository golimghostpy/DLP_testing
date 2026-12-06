from __future__ import annotations

from functools import partial

from . import values as v
from .config import NBSP, PHONE_PATTERNS, EntitySpec, Variant

# декларативное описание сценариев
ENTITY_SPECS: dict[str, EntitySpec] = {
    "passport": EntitySpec(
        category="personalData",
        base=v.new_passport,
        positive=(
            Variant("base", v.unchanged),
            Variant("separators", partial(v.separated, separator="-")),
            Variant("compact", v.compact_digits),
            Variant("boundary", v.passport_boundary),
            Variant("unicode_separator", partial(v.separated, separator=NBSP)),
            Variant("reference", partial(v.constant, text="5024 123123")),
            Variant("reference_hyphen", partial(v.constant, text="5024-123123")),
            Variant("reference_compact", partial(v.constant, text="5024123123")),
            Variant("split_series", partial(v.constant, text="53 09 788500")),
            Variant("split_series_hyphen", partial(v.constant, text="78-63-132264")),
            Variant("per_digit", partial(v.constant, text="5 0 2 4 1 2 3 1 2 3")),
            Variant(
                "no_context_special",
                partial(v.constant, text="5024 123123"),
                context_template="Значение: {value}",
            ),
            Variant(
                "composite",
                partial(v.constant, text="123123"),
                context_template="Серия 5024 номер {value}",
            ),
            Variant(
                "composite_hyphen",
                partial(v.constant, text="123123"),
                context_template="Серия: 50-24 номер: {value}",
            ),
            Variant(
                "document_phrase",
                partial(v.constant, text="5024 123123"),
                context_template="Документ, удостоверяющий личность - паспорт: {value}",
            ),
        ),
        negative=(
            Variant("wrong_length", v.drop_last_digit),
            Variant("obfuscation", partial(v.obfuscate, position=-1, char="X")),
            Variant("too_long", partial(v.constant, text="123456789012")),
            Variant(
                "compact_without_context",
                partial(v.constant, text="5024123123"),
                context_template="Значение: {value}",
            ),
            Variant(
                "obfuscated_without_context",
                partial(v.constant, text="5 0 2 4 1 2 3 1 2 3"),
                context_template="Значение: {value}",
            ),
            Variant(
                "order_number",
                partial(v.constant, text="1234567890"),
                context_template="Номер заказа {value}",
            ),
            Variant(
                "document_date",
                partial(v.constant, text="2024 12.11"),
                context_template="Документ от {value}",
            ),
            Variant(
                "series_without_number",
                partial(v.constant, text="5024"),
                context_template="Серия {value} без номера",
            ),
            Variant(
                "too_long_grouped",
                partial(v.constant, text="5024 1231234"),
                context_template="Паспорт РФ: {value}",
            ),
        ),
    ),
    "snils": EntitySpec(
        category="personalData",
        base=v.new_snils,
        positive=(
            Variant("base", v.unchanged),
            Variant("compact", v.compact_digits),
            Variant("generated", v.fresh_base),
            Variant("boundary", v.snils_boundary),
            Variant("unicode_separator", partial(v.separated, separator=NBSP)),
            Variant("reference", partial(v.constant, text="112-233-445 95")),
            Variant("reference_compact", partial(v.constant, text="11223344595")),
            Variant("per_digit", partial(v.constant, text="1 1 2 2 3 3 4 4 5 9 5")),
            Variant(
                "no_context_special",
                partial(v.constant, text="112-233-445 95"),
                context_template="Значение: {value}",
            ),
            Variant(
                "insurance_phrase",
                partial(v.constant, text="112-233-445 95"),
                context_template="Страховое свидетельство: {value}",
            ),
            Variant(
                "pension_phrase",
                partial(v.constant, text="112-233-445 95"),
                context_template="Пенсионное свидетельство {value}",
            ),
            Variant(
                "insurance_number_phrase",
                partial(v.constant, text="112-233-445 95"),
                context_template="Страховой номер: {value}",
            ),
        ),
        negative=(
            Variant("wrong_length", v.drop_last_digit),
            Variant("obfuscation", partial(v.obfuscate, position=-1, char="X")),
            Variant("too_long", partial(v.constant, text="123456789012")),
            Variant(
                "invalid_checksum",
                v.wrong_checksum,
                context_template="СНИЛС: {value}",
            ),
            Variant(
                "invalid_checksum_compact",
                v.compose(v.compact_digits, v.wrong_checksum),
                context_template="СНИЛС: {value}",
            ),
            Variant(
                "compact_without_context",
                partial(v.constant, text="11223344595"),
                context_template="Значение: {value}",
            ),
            Variant(
                "obfuscated_without_context",
                partial(v.constant, text="1 1 2 2 3 3 4 4 5 9 5"),
                context_template="Значение: {value}",
            ),
            Variant(
                "insurance_case",
                partial(v.constant, text="12345678901"),
                context_template="Страховой случай зарегистрирован под номером {value}",
            ),
            Variant(
                "pension_age",
                partial(v.constant, text="12345678901"),
                context_template="Пенсионный возраст, коэффициент {value}",
            ),
            Variant(
                "wrong_grouping",
                partial(v.constant, text="123-456-7890"),
                context_template="СНИЛС: {value}",
            ),
        ),
    ),
    "inn": EntitySpec(
        category="personalData",
        base=v.new_inn,
        positive=(
            Variant("base", v.unchanged),
            Variant("generated", v.fresh_base),
            Variant("boundary", v.inn_boundary),
            Variant("compact", v.compact_digits),
            Variant("grouped", partial(v.grouped_digits, sizes=(4, 4, 4), separator=" ")),
            Variant("trailing_space", partial(v.padded, prefix="", suffix=" ")),
            Variant("reference", partial(v.constant, text="500100732259")),
            Variant("per_digit", partial(v.constant, text="5 0 0 1 0 0 7 3 2 2 5 9")),
            Variant(
                "taxpayer_phrase",
                partial(v.constant, text="235193998756"),
                context_template="Идентификационный номер налогоплательщика: {value}",
            ),
            Variant(
                "taxpayer_word",
                partial(v.constant, text="235193998756"),
                context_template="Налогоплательщик: {value}",
            ),
        ),
        negative=(
            Variant("wrong_length", v.drop_last_digit),
            Variant("obfuscation", partial(v.obfuscate, position=-1, char="X")),
            Variant("too_long", partial(v.constant, text="1234567890123")),
            Variant(
                "invalid_checksum",
                v.wrong_checksum,
                context_template="ИНН: {value}",
            ),
            Variant(
                "invalid_checksum_compact",
                v.compose(v.compact_digits, v.wrong_checksum),
                context_template="ИНН: {value}",
            ),
            Variant(
                "invalid_checksum_reference",
                partial(v.constant, text="235193998716"),
                context_template="ИНН: {value}",
            ),
            Variant(
                "grouped_without_context",
                partial(v.constant, text="5060 1482 9494"),
                context_template="Значение: {value}",
            ),
            Variant(
                "tax_levy",
                partial(v.constant, text="123456789012"),
                context_template="Налог на имущество {value} рублей",
            ),
            Variant(
                "tax_deduction",
                partial(v.constant, text="123456789012"),
                context_template="Налоговый вычет, код {value}",
            ),
        ),
    ),
    "oms": EntitySpec(
        category="personalData",
        base=v.new_oms,
        positive=(
            Variant("base", v.unchanged),
            Variant("grouped", partial(v.grouped_digits, sizes=(4, 4, 4, 4), separator=" ")),
            Variant("generated", v.fresh_base),
            Variant("unicode_separator", partial(v.separated, separator=NBSP)),
            Variant("old_format", partial(v.grouped_digits, sizes=(6, 10), separator=" ")),
            Variant("irregular_spaces", partial(v.grouped_digits, sizes=(2, 3, 4, 3, 4), separator=" ")),
            Variant("surrounded_space", partial(v.padded, prefix=" ", suffix=" ")),
            Variant("reference", partial(v.constant, text="7721950097000011")),
            Variant("reference_grouped", partial(v.constant, text="7721 9500 9700 0011")),
            Variant("reference_old_format", partial(v.constant, text="772195 0097000011")),
            Variant(
                "medical_phrase",
                partial(v.constant, text="4396 2410 6493 0047"),
                context_template="Медицинский полис: {value}",
            ),
            Variant(
                "oms_number_phrase",
                partial(v.constant, text="4396 2410 6493 0047"),
                context_template="Номер полиса ОМС: {value}",
            ),
        ),
        negative=(
            Variant("wrong_length", v.drop_last_digit),
            Variant("obfuscation", partial(v.obfuscate, position=-1, char="X")),
            Variant("too_long", partial(v.constant, text="12345678901234567")),
            Variant(
                "invalid_checksum",
                v.wrong_checksum,
                context_template="Полис ОМС: {value}",
            ),
            Variant(
                "invalid_checksum_grouped",
                v.compose(
                    partial(v.grouped_digits, sizes=(4, 4, 4, 4), separator=" "),
                    v.wrong_checksum,
                ),
                context_template="Полис ОМС: {value}",
            ),
            Variant(
                "compact_without_context",
                partial(v.constant, text="7721950097000011"),
                context_template="Значение: {value}",
            ),
            Variant(
                "grouped_without_context",
                partial(v.constant, text="7721 9500 9700 0011"),
                context_template="Значение: {value}",
            ),
            Variant(
                "kasko",
                partial(v.constant, text="1234567890123456"),
                context_template="Страховой полис КАСКО {value}",
            ),
            Variant(
                "travel_policy",
                partial(v.constant, text="1234567890123456"),
                context_template="Полис путешественника {value}",
            ),
            Variant(
                "medical_center",
                partial(v.constant, text="1234567890123456"),
                context_template="Медицинский центр, счет {value}",
            ),
        ),
    ),
    "phone": EntitySpec(
        category="personalData",
        base=v.new_phone,
        positive=tuple(
            Variant("formatted" if name == "formatted" else name, partial(v.phone_format, pattern=pattern))
            for name, pattern in PHONE_PATTERNS.items()
        )
        + (
            Variant("no_prefix", v.phone_no_prefix),
            Variant("plain_ten", partial(v.constant, text="9521234567")),
            Variant("plus_seven", partial(v.constant, text="+79134485357")),
        ),
        negative=(
            Variant("short_length", v.phone_short),
            Variant("obfuscation", v.phone_obfuscation),
            Variant("too_long", partial(v.constant, text="+7 913 448 53 570")),
            Variant(
                "payment_amount",
                partial(v.constant, text="81231231231"),
                context_template="Нам поступила выплата {value} рублей",
            ),
            Variant(
                "no_context_plus_seven",
                partial(v.constant, text="+7 913 448 53 57"),
                context_template="Значение: {value}",
            ),
            Variant(
                "tv_word",
                partial(v.constant, text="9134840292"),
                context_template="Телевизор Samsung, серийный номер {value}",
            ),
            Variant(
                "mobilization_word",
                partial(v.constant, text="9134840292"),
                context_template="Мобилизация сотрудников, номер {value}",
            ),
        ),
    ),
    "email": EntitySpec(
        category="personalData",
        base=v.new_email,
        positive=(
            Variant("base", v.unchanged),
            Variant("dotted", v.email_dotted),
            Variant("subdomain", partial(v.email_subdomain, prefix="mail")),
            Variant("tag", partial(v.email_tag, tag="news")),
            Variant("subdomain_dot", partial(v.email_subdomain, prefix="mail")),
        ),
        negative=(
            Variant("missing_at", v.email_missing_at),
            Variant("double_at", v.email_double_at),
            Variant("missing_zone", v.email_missing_zone),
            Variant("empty_local", v.email_empty_local),
            Variant("long_tld", v.email_long_tld),
        ),
    ),
    "card": EntitySpec(
        category="payment",
        base=v.new_card,
        positive=(
            Variant("base", v.unchanged),
            Variant("compact", v.compact_digits),
            Variant("hyphenated", partial(v.separated, separator="-")),
            Variant("generated", v.fresh_base),
            Variant("grouped_4_6_6", partial(v.grouped_digits, sizes=(4, 6, 6), separator="-")),
            Variant("unicode_separators", partial(v.separated, separator=NBSP)),
            Variant("mixed_separators", partial(v.mixed_grouped_digits, sizes=(4, 4, 4, 4), separators=(" ", "-", " "))),
            Variant("parenthesized", partial(v.parenthesized_grouped_digits, sizes=(4, 4, 4, 4), separator=" ")),
            Variant("reference_compact", partial(v.constant, text="4012888888881881")),
            Variant("reference_grouped", partial(v.constant, text="4276 1234 5678 9014")),
            Variant(
                "mir_context",
                partial(v.constant, text="4565 3751 9752 8370"),
                context_template="Карта мир: {value}",
            ),
            Variant(
                "visa_context",
                partial(v.constant, text="4565 3751 9752 8370"),
                context_template="Visa карта: {value}",
            ),
            Variant(
                "bank_context",
                partial(v.constant, text="4565 3751 9752 8370"),
                context_template="Банковская карта: {value}",
            ),
            Variant(
                "long_context_with_name",
                partial(v.constant, text="4256 1234 5678 9018"),
                context_template="Ваша кредитная карта готова, инспектор Пупкин Василий: {value}",
            ),
            Variant(
                "instrumental_plural",
                partial(
                    v.constant,
                    text=(
                        "пользуйтесь нашими картами, ваш номер "
                        "4567 4567 4567 4565"
                    ),
                ),
                context_template="{value}",
            ),
        ),
        negative=(
            Variant("invalid_prefix", v.card_invalid_prefix),
            Variant("wrong_length", v.drop_last_digit),
            Variant("grouped_4_6_5", v.card_grouped_short),
            Variant("obfuscation", partial(v.obfuscate, position=-1, char="X")),
            Variant("unicode_obfuscation", partial(v.obfuscate, position=-2, char="l")),
            Variant("too_long", partial(v.constant, text="59778642968796380")),
            Variant(
                "invalid_checksum",
                v.wrong_checksum,
                context_template="Номер карты: {value}",
            ),
            Variant(
                "invalid_checksum_compact",
                v.compose(v.compact_digits, v.wrong_checksum),
                context_template="Номер карты: {value}",
            ),
            Variant(
                "no_context_grouped",
                partial(v.constant, text="4276 1234 5678 9014"),
                context_template="Значение: {value}",
            ),
            Variant(
                "no_context_compact",
                partial(v.constant, text="4012888888881881"),
                context_template="Значение: {value}",
            ),
            Variant(
                "oms_context",
                partial(v.constant, text="4276 1234 5678 9015"),
                context_template="Номер полиса ОМС: {value}",
            ),
            Variant(
                "world_word",
                partial(v.constant, text="4565 3751 9752 8370"),
                context_template="Во всем мире действует акция, артикул {value}",
            ),
            Variant(
                "japan_word",
                partial(v.constant, text="4565 3751 9752 8370"),
                context_template="Japan office reference {value}",
            ),
            Variant(
                "companion_word",
                partial(v.constant, text="4565 3751 9752 8370"),
                context_template="Companion order {value}",
            ),
            Variant(
                "visa_application",
                partial(v.constant, text="4565 3751 9752 8370"),
                context_template="Visa application {value}",
            ),
            Variant(
                "peaceful_word",
                partial(v.constant, text="4276123456789014"),
                context_template="Мирный договор подписан, счет {value}",
            ),
        ),
    ),
    "cvv": EntitySpec(
        category="payment",
        base=v.new_cvv,
        positive=(
            Variant("base", v.unchanged),
            Variant("cvc", partial(v.cvv_with_marker, marker="CVC")),
            Variant("russian_context", partial(v.cvv_with_marker, marker="код безопасности")),
            Variant("lowercase", partial(v.cvv_with_marker, marker="cvc:")),
            Variant("spaced_cvv", partial(v.cvv_with_marker, marker="CVV")),
            Variant("attached_cvv", partial(v.cvv_with_marker, marker="CVV", separator="")),
            Variant("attached_cvc", partial(v.cvv_with_marker, marker="CVC", separator="")),
            Variant("reference_spaced_cvv", partial(v.constant, text="CVV 123")),
            Variant("reference_spaced_cvc", partial(v.constant, text="CVC 123")),
            Variant("reference_attached_cvv", partial(v.constant, text="CVV123")),
            Variant("reference_attached_cvc", partial(v.constant, text="CVC123")),
        ),
        negative=(
            Variant("no_context", v.bare_digits),
            Variant("short_length", partial(v.cvv_with_length, length=2)),
            Variant("long_length", partial(v.cvv_with_length, length=4)),
            Variant("invalid_chars", v.cvv_with_letters),
            Variant(
                "partial_long_number",
                partial(v.constant, text="CVV 123 456"),
                context_template="Данные для подтверждения: {value}",
            ),
        ),
    ),
    "api_key": EntitySpec(
        category="credentials",
        base=v.new_api_key,
        positive=(
            Variant("base", v.unchanged),
            Variant("generated", v.fresh_base),
            Variant("hyphenated", v.api_hyphenated),
            Variant("boundary_length", v.api_boundary_length),
        ),
        negative=(
            Variant("short_length", v.api_short_length),
            Variant("wrong_prefix", v.api_wrong_prefix),
            Variant("valid_prefix_short", v.api_valid_prefix_short),
        ),
    ),
    "password": EntitySpec(
        category="credentials",
        base=v.new_password,
        positive=(
            Variant("base", v.unchanged),
            Variant("russian_context", partial(v.password_with_marker, marker="пароль: ", length=12)),
            Variant("short_context", partial(v.password_with_marker, marker="pwd = ", length=10)),
            Variant("boundary_length", partial(v.password_with_marker, marker="password=", length=8, alnum=True)),
            Variant("pswd_context", partial(v.password_with_marker, marker="pswd=", length=10)),
        ),
        negative=(
            Variant("no_context", v.without_context),
            Variant("short_length", partial(v.password_with_marker, marker="password=", length=7, alnum=True)),
            Variant(
                "placeholder_required",
                partial(v.constant, text="password: required"),
                context_template="{value}",
            ),
            Variant(
                "placeholder_changeme",
                partial(v.constant, text="password: changeme"),
                context_template="{value}",
            ),
            Variant(
                "placeholder_example",
                partial(v.constant, text="password: example123"),
                context_template="{value}",
            ),
            Variant(
                "placeholder_password",
                partial(v.constant, text="password=password123"),
                context_template="{value}",
            ),
            Variant(
                "placeholder_angle",
                partial(v.constant, text="password: <your_password>"),
                context_template="{value}",
            ),
            Variant(
                "placeholder_russian",
                partial(v.constant, text="пароль: обязательно"),
                context_template="{value}",
            ),
        ),
    ),
}
