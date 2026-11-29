import csv
import json
import re
import sys
from pathlib import Path

import pytest
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.analyzer import find_candidates
from src.validator import validate

TESTDATA = ROOT / "testdata"
STEMS = {
    "positive": ["personalData", "payment", "credentials"],
    "negative": ["personalDataNeg", "paymentNeg", "credentialsNeg"],
}
EXTENSIONS = ["txt", "csv", "json", "docx"]


def digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def luhn_valid(value: str) -> bool:
    numbers = [int(char) for char in digits(value)]
    if len(numbers) != 16:
        return False
    total = 0
    for index, number in enumerate(reversed(numbers)):
        if index % 2 == 1:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


def snils_valid(value: str) -> bool:
    numbers = digits(value)
    if len(numbers) != 11:
        return False
    total = sum(int(char) * (9 - index) for index, char in enumerate(numbers[:9]))
    if total < 100:
        expected = total
    else:
        expected = total % 101
        if expected in (100, 101):
            expected = 0
    return int(numbers[9:]) == expected


def inn_valid(value: str) -> bool:
    numbers = digits(value)
    if len(numbers) != 12:
        return False
    first_weights = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
    second_weights = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
    first = sum(int(a) * b for a, b in zip(numbers[:10], first_weights)) % 11 % 10
    second = sum(int(a) * b for a, b in zip(numbers[:11], second_weights)) % 11 % 10
    return numbers[10:] == f"{first}{second}"


def oms_valid(value: str) -> bool:
    numbers = digits(value)
    if len(numbers) != 16:
        return False
    reversed_digits = numbers[:15][::-1]
    odd = "".join(reversed_digits[index] for index in range(0, len(reversed_digits), 2))
    even = "".join(reversed_digits[index] for index in range(1, len(reversed_digits), 2))
    combined = even + str(int(odd) * 2)
    total = sum(int(char) for char in combined)
    return int(numbers[15]) == (10 - total % 10) % 10


CHECKSUM_VALIDATORS = {
    "snils": snils_valid,
    "inn": inn_valid,
    "oms": oms_valid,
    "card": luhn_valid,
}


def stem_for(category: str, polarity: str) -> str:
    if polarity == "positive" or category.endswith("Neg"):
        return category
    return f"{category}Neg"


def load_json(category: str, polarity: str):
    path = TESTDATA / polarity / f"{stem_for(category, polarity)}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_all(polarity: str):
    for category in STEMS[polarity]:
        payload = load_json(category, polarity)
        for record in payload["records"]:
            yield category, record


def files_for(stem: str, polarity: str):
    return [TESTDATA / polarity / f"{stem}.{extension}" for extension in EXTENSIONS]


@pytest.mark.parametrize("polarity", ["positive", "negative"])
def test_all_formats_exist(polarity):
    for stem in STEMS[polarity]:
        for path in files_for(stem, polarity):
            assert path.is_file(), path


@pytest.mark.parametrize("polarity", ["positive", "negative"])
def test_formats_contain_same_records(polarity):
    for stem in STEMS[polarity]:
        payload = load_json(stem.replace("Neg", ""), polarity)
        values = [record["value"] for record in payload["records"]]
        csv_path = TESTDATA / polarity / f"{stem}.csv"
        with csv_path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        assert [row["value"] for row in rows] == values
        text = (TESTDATA / polarity / f"{stem}.txt").read_text(encoding="utf-8")
        document = Document(TESTDATA / polarity / f"{stem}.docx")
        docx_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        for value in values:
            assert value in text
            assert value in docx_text


def test_positive_checksums_are_valid():
    found = set()
    for _, record in load_all("positive"):
        validator = CHECKSUM_VALIDATORS.get(record["entity"])
        if validator is not None:
            assert validator(record["value"]), record
            found.add(record["entity"])
    assert found == set(CHECKSUM_VALIDATORS)


def test_oms_mod10_reference_values():
    assert oms_valid("7721950097000011")
    assert not oms_valid("7721950097000010")


def test_negative_checksums_are_invalid():
    found = set()
    for _, record in load_all("negative"):
        validator = CHECKSUM_VALIDATORS.get(record["entity"])
        if validator is not None and record["scenario"] == "checksum_invalid":
            assert not validator(record["value"]), record
            found.add(record["entity"])
    assert found == {"snils", "inn", "oms", "card"}


def test_passport_variants_and_series():
    positive = [
        record
        for _, record in load_all("positive")
        if record["entity"] == "passport"
    ]
    values = [record["value"] for record in positive]
    assert "5024 123123" in values
    assert "50 24 123123" in values
    assert "5024-123123" in values
    assert "5024123123" in values
    for record in positive:
        series = digits(record["value"])[:4]
        assert series not in {"0000", "9999"}
    negative = [
        record["value"]
        for _, record in load_all("negative")
        if record["entity"] == "passport"
        and record["scenario"] == "forbidden_series"
    ]
    assert any(digits(value).startswith("0000") for value in negative)
    assert any(digits(value).startswith("9999") for value in negative)


@pytest.mark.parametrize(
    ("entity", "markers"),
    [
        ("cvv", ("CVV", "CVC", "код безопасности")),
        ("password", ("password", "pwd", "пароль")),
    ],
)
def test_context_markers(entity, markers):
    for polarity in ("positive", "negative"):
        for _, record in load_all(polarity):
            if record["entity"] != entity:
                continue
            has_marker = any(marker in record["value"] for marker in markers)
            if polarity == "positive":
                assert has_marker, record
            elif record["scenario"] == "no_context":
                assert not has_marker, record


def test_api_key_prefix_and_length():
    for polarity in ("positive", "negative"):
        for _, record in load_all(polarity):
            if record["entity"] != "api_key":
                continue
            valid_shape = (
                record["value"].startswith(("sk_", "pk_"))
                and len(record["value"]) >= 32
                and " " not in record["value"]
            )
            assert valid_shape is (polarity == "positive"), record


def test_metadata_is_present():
    for polarity in ("positive", "negative"):
        for category in STEMS[polarity]:
            payload = load_json(category.replace("Neg", ""), polarity)
            meta = payload["meta"]
            assert meta["synthetic"] is True
            assert meta["count"] == len(payload["records"])
            assert meta["entities"]
            assert meta["scenarios"]
            stem = category if polarity == "positive" else category
            text = (TESTDATA / polarity / f"{stem}.txt").read_text(encoding="utf-8")
            assert text.startswith("# file:")
            assert "# entities:" in text
            csv_path = TESTDATA / polarity / f"{stem}.csv"
            with csv_path.open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                assert set(reader.fieldnames or []) >= {"entity", "scenario", "value", "seed", "synthetic"}


def expected_candidate_value(record):
    value = record["value"]
    if record["entity"] == "cvv":
        return digits(value)[-3:]
    if record["entity"] == "password":
        return re.split(r"[:=]", value, maxsplit=1)[-1].strip()
    return value


def candidates_for(entity, value):
    return [candidate for candidate in find_candidates(value) if candidate.entity == entity]


def test_analyzer_is_independent_of_source_context():
    for _, record in load_all("positive"):
        text = f"Совсем другой документ. Случайное поле: {record['value']}. Конец."
        found = [(candidate.entity, candidate.value) for candidate in find_candidates(text)]
        expected = (record["entity"], expected_candidate_value(record))
        assert expected in found, (record, found)


def test_analyzer_ignores_structurally_wrong_values():
    wrong_values = [
        "user.example.ru",
        "pswd",
        "123",
        "sk_live_short",
        "123-456-78-90",
        "CVV 12",
        "CVV 1234",
    ]
    for value in wrong_values:
        assert find_candidates(value) == [], value


def test_positive_candidates_pass_validator():
    for _, record in load_all("positive"):
        found = candidates_for(record["entity"], record["value"])
        assert found, record
        assert validate(found[0].entity, found[0].value), record


def test_card_values_are_not_accepted_as_oms():
    for _, record in load_all("positive"):
        if record["entity"] != "card":
            continue
        for candidate in candidates_for("oms", record["value"]):
            assert not validate("oms", candidate.value), record


def test_negative_checksum_candidates_fail_validator():
    for _, record in load_all("negative"):
        if record["scenario"] != "checksum_invalid":
            continue
        found = candidates_for(record["entity"], record["value"])
        assert found, record
        assert not validate(found[0].entity, found[0].value), record
