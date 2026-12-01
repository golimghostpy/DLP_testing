from __future__ import annotations

import re

# Полные шаблоны для проверки контекстных сущностей после поиска кандидатов.
_EMAIL_FULL = re.compile(
    r"[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,6}",
    re.IGNORECASE,
)

_API_KEY_FULL = re.compile(
    r"(?:sk|pk)_[a-z0-9_\-]{29,}",
    re.IGNORECASE,
)

_CVV_FULL = re.compile(
    r"(?:cvv|cvc|код[ \t]+безопасности)"
    r"[ \t]*[:=\-]?[ \t]*\d{3}",
    re.IGNORECASE,
)

_PASSWORD_FULL = re.compile(
    r"(?:password|pwd|пароль)"
    r"[ \t]*[:=][ \t]*[^\s,;\"]{8,}",
    re.IGNORECASE,
)


# Второй уровень инспекции: математические и контекстные проверки кандидатов.
class Validator:
    email_full = _EMAIL_FULL
    api_key_full = _API_KEY_FULL
    cvv_full = _CVV_FULL
    password_full = _PASSWORD_FULL

    @staticmethod
    def digits(value: str) -> str:
        return "".join(char for char in value if char.isdigit())

    # Алгоритм Луна для номеров банковских карт.
    @staticmethod
    def luhn_valid(number: str) -> bool:
        total = 0
        for index, char in enumerate(reversed(number)):
            digit = int(char)
            if index % 2 == 1:
                digit *= 2
                if digit > 9:
                    digit -= 9
            total += digit
        return total % 10 == 0

    # Контрольное число СНИЛС по модулю 101 с весами от 9 до 1.
    @staticmethod
    def snils_control(base9: str) -> str:
        total = sum(int(char) * (9 - index) for index, char in enumerate(base9))
        value = total if total < 100 else total % 101
        if value in (100, 101):
            value = 0
        return f"{value:02d}"

    # Две контрольные цифры ИНН физического лица по модулю 11.
    @staticmethod
    def inn_controls(base10: str) -> tuple[str, str]:
        first_weights = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
        second_weights = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
        first = sum(int(char) * weight for char, weight in zip(base10, first_weights)) % 11 % 10
        second_base = base10 + str(first)
        second = sum(int(char) * weight for char, weight in zip(second_base, second_weights)) % 11 % 10
        return str(first), str(second)

    # Контрольное число полиса ОМС по алгоритму Минздрава РФ (Mod10).
    @staticmethod
    def oms_control(base15: str) -> str:
        total = 0
        for index, char in enumerate(reversed(base15)):
            digit = int(char)
            if index % 2 == 0:
                digit *= 2
                if digit > 9:
                    digit -= 9
            total += digit
        return str((10 - total % 10) % 10)

    # Диспетчер: имя конкретной проверки приходит из реестра правил.
    def validate(self, name: str, value: str) -> bool:
        method = getattr(self, name, None)
        if not callable(method):
            raise ValueError(f"неизвестный валидатор {name}")
        return method(value)

    def validate_passport(self, value: str) -> bool:
        digits = self.digits(value)
        if len(digits) != 10:
            return False
        return digits[:4] not in {"0000", "9999"}

    def validate_snils(self, value: str) -> bool:
        digits = self.digits(value)
        if len(digits) != 11 or set(digits) == {"0"}:
            return False
        return self.snils_control(digits[:9]) == digits[9:]

    def validate_inn(self, value: str) -> bool:
        digits = self.digits(value)
        if len(digits) != 12:
            return False
        return self.inn_controls(digits[:10]) == (digits[10], digits[11])

    def validate_oms(self, value: str) -> bool:
        digits = self.digits(value)
        if len(digits) != 16:
            return False
        return self.oms_control(digits[:15]) == digits[15]

    def validate_phone(self, value: str) -> bool:
        digits = self.digits(value)
        if len(digits) != 11:
            return False
        # Префикс +8 не является корректным, хотя шаблон его и находит.
        if value.startswith("+8"):
            return False
        return digits[0] in "78"

    def validate_email(self, value: str) -> bool:
        candidate = value.strip()
        if candidate.count("@") != 1:
            return False
        if candidate.startswith(".") or candidate.endswith("."):
            return False
        return self.email_full.fullmatch(candidate) is not None

    def validate_card(self, value: str) -> bool:
        digits = self.digits(value)
        if len(digits) != 16 or digits[0] not in "456":
            return False
        return self.luhn_valid(digits)

    def validate_cvv(self, value: str) -> bool:
        return self.cvv_full.fullmatch(value.strip()) is not None

    def validate_api_key(self, value: str) -> bool:
        candidate = value.strip()
        if any(char.isspace() for char in candidate):
            return False
        return self.api_key_full.fullmatch(candidate) is not None

    def validate_password(self, value: str) -> bool:
        match = self.password_full.fullmatch(value.strip())
        return match is not None


# Список допустимых имён используется Analyzer при загрузке реестра правил.
VALIDATOR_NAMES = tuple(
    name for name in dir(Validator) if name.startswith("validate_") and name != "validate"
)
