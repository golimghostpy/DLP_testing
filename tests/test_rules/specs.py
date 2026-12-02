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
            Variant("split_series", partial(v.grouped_digits, sizes=(2, 2, 6), separator=" ")),
            Variant("split_series_hyphen", partial(v.grouped_digits, sizes=(2, 2, 6), separator="-")),
            Variant("boundary", v.passport_boundary),
            Variant("unicode_separator", partial(v.separated, separator=NBSP)),
            Variant("reference", partial(v.constant, text="5024 123123")),
            Variant("reference_hyphen", partial(v.constant, text="5024-123123")),
            Variant("reference_compact", partial(v.constant, text="5024123123")),
            Variant("reference_split", partial(v.constant, text="50 24 123123")),
            Variant("reference_split_hyphen", partial(v.constant, text="50-24-123123")),
        ),
        negative=(
            Variant("forbidden_series", partial(v.forbidden_passport, series="0000")),
            Variant("forbidden_series", partial(v.forbidden_passport, series="9999")),
            Variant("wrong_length", v.drop_last_digit),
            Variant("obfuscation", partial(v.obfuscate, position=-1, char="X")),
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
        ),
        negative=(
            Variant("checksum_invalid", v.wrong_checksum),
            Variant("checksum_invalid", v.compose(v.wrong_checksum, v.compact_digits)),
            Variant("boundary", v.all_zero_snils),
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
        ),
        negative=(
            Variant("checksum_invalid", v.wrong_checksum),
            Variant("wrong_length", v.drop_last_digit),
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
        ),
        negative=(
            Variant("checksum_invalid", v.wrong_checksum),
            Variant("wrong_length", v.drop_last_digit),
        ),
    ),
    "phone": EntitySpec(
        category="personalData",
        base=v.new_phone,
        positive=tuple(
            Variant("formatted" if name == "formatted" else name, partial(v.phone_format, pattern=pattern))
            for name, pattern in PHONE_PATTERNS.items()
        ),
        negative=(
            Variant("no_prefix", v.phone_no_prefix),
            Variant("wrong_prefix", partial(v.phone_format, pattern="+8 ({code}) {first}-{middle}-{last}")),
            Variant("short_length", v.phone_short),
            Variant("obfuscation", v.phone_obfuscation),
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
        ),
        negative=(
            Variant("checksum_invalid", v.wrong_checksum),
            Variant("invalid_prefix", v.card_invalid_prefix),
            Variant("wrong_length", v.drop_last_digit),
            Variant("grouped_4_6_5", v.card_grouped_short),
            Variant("obfuscation", partial(v.obfuscate, position=-1, char="X")),
            Variant("unicode_obfuscation", partial(v.obfuscate, position=-2, char="l")),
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
            Variant("whitespace", v.api_whitespace),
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
        ),
        negative=(
            Variant("no_context", v.without_context),
            Variant("short_length", partial(v.password_with_marker, marker="password=", length=7, alnum=True)),
            Variant("wrong_context", partial(v.password_with_marker, marker="pswd=", length=10)),
        ),
    ),
}
