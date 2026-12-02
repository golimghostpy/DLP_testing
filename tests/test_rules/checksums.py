from __future__ import annotations

# контрольные суммы
def luhn_check_digit(prefix: str) -> str:
    total = 0
    for index, char in enumerate(reversed(prefix)):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return str((10 - total % 10) % 10)


def snils_check_digits(base9: str) -> str:
    total = sum(int(char) * (9 - index) for index, char in enumerate(base9))
    value = total if total < 100 else total % 101
    if value in (100, 101):
        value = 0
    return f"{value:02d}"


def inn_check_digits(base10: str) -> str:
    first_weights = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
    second_weights = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
    first = sum(int(a) * b for a, b in zip(base10, first_weights)) % 11 % 10
    second = sum(int(a) * b for a, b in zip(base10 + str(first), second_weights)) % 11 % 10
    return f"{first}{second}"


def oms_check_digit(base15: str) -> str:
    total = 0
    for index, char in enumerate(reversed(base15)):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return str((10 - total % 10) % 10)
