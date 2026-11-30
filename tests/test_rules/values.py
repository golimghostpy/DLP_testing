from __future__ import annotations

import re
import string

from .checksums import inn_check_digits, luhn_check_digit, oms_check_digit, snils_check_digits
from .config import (
    API_PREFIXES,
    CARD_PREFIXES,
    DOMAINS,
    NBSP,
    PHONE_CODES,
    BuildContext,
    Operation,
)

# вспомогательные функции
def digits_only(value: str) -> str:
    return "".join(char for char in value if char.isdigit())


def split_groups(value: str, sizes: tuple[int, ...]) -> list[str]:
    parts: list[str] = []
    position = 0
    for size in sizes:
        parts.append(value[position : position + size])
        position += size
    if position < len(value):
        parts.append(value[position:])
    return parts


def grouped(value: str, sizes: tuple[int, ...], separator: str) -> str:
    return separator.join(split_groups(value, sizes))


def increment_digit(digit: str) -> str:
    return str((int(digit) + 1) % 10)


def last_digit_index(value: str) -> int:
    return max(index for index, char in enumerate(value) if char.isdigit())


def compose(*operations: Operation) -> Operation:
    def apply(value: str, context: BuildContext) -> str:
        for operation in operations:
            value = operation(value, context)
        return value

    return apply


def api_token(context: BuildContext, length: int) -> str:
    return context.fake.bothify(
        text="?" * length,
        letters=string.ascii_letters + string.digits,
    )


def local_part(context: BuildContext) -> str:
    allowed = string.ascii_lowercase + "0123456789._"
    value = "".join(char for char in context.fake.user_name().lower() if char in allowed)
    return value or "user"


# базовые значения сущностей
def new_passport(context: BuildContext) -> str:
    series = f"{context.rng.randint(1, 9)}{context.fake.numerify('###')}"
    return f"{series} {context.fake.numerify('######')}"


def new_snils(context: BuildContext) -> str:
    base = f"{context.rng.randint(1, 9)}{context.fake.numerify('########')}"
    return f"{base[:3]}-{base[3:6]}-{base[6:]} {snils_check_digits(base)}"


def new_inn(context: BuildContext) -> str:
    base = f"{context.rng.choice(('50', '77', '01', '23'))}{context.fake.numerify('########')}"
    return base + inn_check_digits(base)


def new_oms(context: BuildContext) -> str:
    base = f"{context.rng.randint(1, 9)}{context.fake.numerify('##############')}"
    return base + oms_check_digit(base)


def new_phone(context: BuildContext) -> str:
    code = context.rng.choice(PHONE_CODES)
    subscriber = context.fake.numerify("#######")
    return f"+7 ({code}) {subscriber[:3]}-{subscriber[3:5]}-{subscriber[5:]}"


def new_email(context: BuildContext) -> str:
    return f"{local_part(context)}@{context.rng.choice(DOMAINS)}"


def new_card(context: BuildContext) -> str:
    base = context.rng.choice(CARD_PREFIXES) + context.fake.numerify("##############")
    return grouped(base + luhn_check_digit(base), (4, 4, 4, 4), " ")


def new_cvv(context: BuildContext) -> str:
    return f"CVV: {context.fake.numerify('###')}"


def new_api_key(context: BuildContext) -> str:
    return context.rng.choice(API_PREFIXES) + api_token(context, 32)


def new_password(context: BuildContext) -> str:
    secret = context.fake.password(length=context.rng.randint(8, 16), special_chars=True, digits=True)
    return f"password={secret}"


# операции над значениями
def unchanged(value: str, context: BuildContext) -> str:
    return value


def fresh_base(value: str, context: BuildContext) -> str:
    return context.new_base()


def compact_digits(value: str, context: BuildContext) -> str:
    return digits_only(value)


def separated(value: str, context: BuildContext, *, separator: str) -> str:
    return re.sub(r"[\s-]+", separator, value)


def grouped_digits(value: str, context: BuildContext, *, sizes: tuple[int, ...], separator: str) -> str:
    return grouped(digits_only(value), sizes, separator)


def constant(value: str, context: BuildContext, *, text: str) -> str:
    return text


def padded(value: str, context: BuildContext, *, prefix: str = " ", suffix: str = " ") -> str:
    return f"{prefix}{value}{suffix}"


def mixed_grouped_digits(
    value: str,
    context: BuildContext,
    *,
    sizes: tuple[int, ...],
    separators: tuple[str, ...],
) -> str:
    parts = split_groups(digits_only(value), sizes)
    body = "".join(
        part + separators[index % len(separators)]
        for index, part in enumerate(parts[:-1])
    )
    return body + parts[-1]


def parenthesized_grouped_digits(
    value: str,
    context: BuildContext,
    *,
    sizes: tuple[int, ...],
    separator: str,
    index: int = 0,
) -> str:
    parts = split_groups(digits_only(value), sizes)
    parts[index] = f"({parts[index]})"
    return separator.join(parts)


def passport_boundary(value: str, context: BuildContext) -> str:
    series = f"{context.rng.randint(1, 9)}000"
    return f"{series} {context.fake.numerify('######')}"


def forbidden_passport(value: str, context: BuildContext, *, series: str) -> str:
    return f"{series} {digits_only(value)[4:]}"


def drop_last_digit(value: str, context: BuildContext) -> str:
    index = last_digit_index(value)
    return value[:index] + value[index + 1 :]


def wrong_checksum(value: str, context: BuildContext) -> str:
    index = last_digit_index(value)
    return value[:index] + increment_digit(value[index]) + value[index + 1 :]


def obfuscate(value: str, context: BuildContext, *, position: int, char: str) -> str:
    index = position if position >= 0 else len(value) + position
    characters = list(value)
    characters[index] = char
    return "".join(characters)


def snils_boundary(value: str, context: BuildContext) -> str:
    base = "001" + context.fake.numerify("######")
    return base + snils_check_digits(base)


def all_zero_snils(value: str, context: BuildContext) -> str:
    return "0" * 11


def inn_boundary(value: str, context: BuildContext) -> str:
    base = "01" + context.fake.numerify("########")
    return base + inn_check_digits(base)


def phone_format(value: str, context: BuildContext, *, pattern: str) -> str:
    subscriber = digits_only(value)[1:]
    return pattern.format(
        code=subscriber[:3],
        first=subscriber[3:6],
        middle=subscriber[6:8],
        last=subscriber[8:],
    )


def phone_no_prefix(value: str, context: BuildContext) -> str:
    subscriber = digits_only(value)[1:]
    return f"{subscriber[:3]}-{subscriber[3:6]}-{subscriber[6:8]}-{subscriber[8:]}"


def phone_short(value: str, context: BuildContext) -> str:
    subscriber = digits_only(value)[1:]
    return f"+7 ({subscriber[:3]}) {subscriber[3:6]}-{subscriber[6:8]}-{subscriber[8:-1]}"


def phone_obfuscation(value: str, context: BuildContext) -> str:
    subscriber = digits_only(value)[1:]
    code = subscriber[:1] + "l" + subscriber[2:]
    return f"+7{NBSP}({code}){NBSP}{subscriber[3:6]}-{subscriber[6:8]}-{subscriber[8:]}"


def email_dotted(value: str, context: BuildContext) -> str:
    local, _ = value.split("@")
    return f"{local.replace('_', '.')}@example.com"


def email_subdomain(value: str, context: BuildContext, *, prefix: str) -> str:
    local, domain = value.split("@")
    return f"{local}@{prefix}.{domain}"


def email_tag(value: str, context: BuildContext, *, tag: str) -> str:
    local, domain = value.split("@")
    return f"{local}+{tag}@{domain}"


def email_missing_at(value: str, context: BuildContext) -> str:
    local, domain = value.split("@")
    return f"{local}.{domain}"


def email_double_at(value: str, context: BuildContext) -> str:
    local, domain = value.split("@")
    return f"{local}@@{domain}"


def email_missing_zone(value: str, context: BuildContext) -> str:
    local, domain = value.split("@")
    return f"{local}@{domain.split('.')[0]}"


def email_empty_local(value: str, context: BuildContext) -> str:
    _, domain = value.split("@")
    return f"@{domain}"


def email_long_tld(value: str, context: BuildContext) -> str:
    local, _ = value.split("@")
    return f"{local}@example.technology"


def cvv_with_marker(value: str, context: BuildContext, *, marker: str, separator: str = " ") -> str:
    return f"{marker}{separator}{context.fake.numerify('###')}"


def cvv_with_length(value: str, context: BuildContext, *, length: int) -> str:
    return f"CVV {context.fake.numerify('#' * length)}"


def cvv_with_letters(value: str, context: BuildContext) -> str:
    return f"CVV {context.fake.lexify(text='???')}"


def without_context(value: str, context: BuildContext) -> str:
    return "pswd"


def bare_digits(value: str, context: BuildContext) -> str:
    return digits_only(value)


def card_invalid_prefix(value: str, context: BuildContext) -> str:
    base = "3" + context.fake.numerify("##############")
    return grouped(base + luhn_check_digit(base), (4, 4, 4, 4), " ")


def card_grouped_short(value: str, context: BuildContext) -> str:
    base = context.rng.choice(CARD_PREFIXES) + context.fake.numerify("#############")
    return grouped(base + luhn_check_digit(base), (4, 6, 5), "-")


def api_parts(value: str) -> tuple[str, str]:
    prefix = next(item for item in API_PREFIXES if value.startswith(item))
    return prefix, value[len(prefix) :]


def api_hyphenated(value: str, context: BuildContext) -> str:
    prefix, token = api_parts(value)
    return prefix + token[:16] + "-" + token[16:]


def api_boundary_length(value: str, context: BuildContext) -> str:
    return "sk_" + api_token(context, 29)


def api_short_length(value: str, context: BuildContext) -> str:
    return "sk_" + api_token(context, 4)


def api_wrong_prefix(value: str, context: BuildContext) -> str:
    return "xoxb_" + api_token(context, 32)


def api_whitespace(value: str, context: BuildContext) -> str:
    prefix, token = api_parts(value)
    return prefix + token + " " + api_token(context, 5)


def api_valid_prefix_short(value: str, context: BuildContext) -> str:
    return "sk_" + api_token(context, 28)


def password_with_marker(
    value: str,
    context: BuildContext,
    *,
    marker: str,
    length: int,
    alnum: bool = False,
) -> str:
    secret = (
        api_token(context, length)
        if alnum
        else context.fake.password(length=length, special_chars=True, digits=True)
    )
    return f"{marker}{secret}"
