from __future__ import annotations

import re

_EMAIL_FULL = re.compile(
    r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,6}",
    re.IGNORECASE,
)

_API_KEY_FULL = re.compile(
    r"(?:sk|pk)_[A-Za-z0-9_\-]{29,}",
    re.IGNORECASE,
)

_CVV_FULL = re.compile(
    r"(?<![A-Za-zА-Яа-я])(?:CVV|CVC|код[ \t]+безопасности)"
    r"[ \t]*[:=\-]?[ \t]*(?P<value>\d{3})(?!\d)",
    re.IGNORECASE,
)

_PASSWORD_FULL = re.compile(
    r"(?<![A-Za-zА-Яа-я])(?:password|pwd|пароль)"
    r"[ \t]*[:=][ \t]*(?P<value>[^\s,;.\"]{8,})",
    re.IGNORECASE,
)


def _digits(value: str) -> str:
    return "".join(char for char in value if char.isdigit())


def _luhn_valid(number: str) -> bool:
    total = 0
    for index, char in enumerate(reversed(number)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def _snils_control(base9: str) -> str:
    total = sum(int(char) * (9 - index) for index, char in enumerate(base9))
    value = total if total < 100 else total % 101
    if value in (100, 101):
        value = 0
    return f"{value:02d}"


def _inn_controls(base10: str) -> tuple[str, str]:
    first_weights = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
    second_weights = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
    first = sum(int(char) * weight for char, weight in zip(base10, first_weights)) % 11 % 10
    second_base = base10 + str(first)
    second = sum(int(char) * weight for char, weight in zip(second_base, second_weights)) % 11 % 10
    return str(first), str(second)


def _oms_control(base15: str) -> str:
    total = 0
    for index, char in enumerate(reversed(base15)):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return str((10 - total % 10) % 10)


def validate_passport(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 10:
        return False
    return digits[:4] not in {"0000", "9999"}


def validate_snils(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 11 or set(digits) == {"0"}:
        return False
    return _snils_control(digits[:9]) == digits[9:]


def validate_inn(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 12:
        return False
    return _inn_controls(digits[:10]) == (digits[10], digits[11])


def validate_oms(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 16:
        return False
    return _oms_control(digits[:15]) == digits[15]


def validate_phone(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 11:
        return False
    return digits[0] in "78"


def validate_email(value: str) -> bool:
    candidate = value.strip()
    if candidate.count("@") != 1:
        return False
    if candidate.startswith(".") or candidate.endswith("."):
        return False
    return _EMAIL_FULL.fullmatch(candidate) is not None


def validate_card(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 16 or digits[0] not in "456":
        return False
    return _luhn_valid(digits)


def validate_cvv(value: str) -> bool:
    match = _CVV_FULL.fullmatch(value.strip())
    if match is None:
        return False
    return len(match.group("value")) == 3


def validate_api_key(value: str) -> bool:
    candidate = value.strip()
    if any(char.isspace() for char in candidate):
        return False
    return _API_KEY_FULL.fullmatch(candidate) is not None


def validate_password(value: str) -> bool:
    match = _PASSWORD_FULL.fullmatch(value.strip())
    if match is None:
        return False
    secret = match.group("value")
    return len(secret) >= 8 and not any(char.isspace() for char in secret)


VALIDATORS = {
    "validate_passport": validate_passport,
    "validate_snils": validate_snils,
    "validate_inn": validate_inn,
    "validate_oms": validate_oms,
    "validate_phone": validate_phone,
    "validate_email": validate_email,
    "validate_card": validate_card,
    "validate_cvv": validate_cvv,
    "validate_api_key": validate_api_key,
    "validate_password": validate_password,
}
