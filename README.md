# DLP — инспекция контента на основе RegEx-правил и валидации

Python-библиотека и CLI-инструмент для обнаружения синтетически сгенерированных персональных данных, платёжных реквизитов и учётных данных в текстовом потоке. Двухступенчатый конвейер: RegEx-анализатор извлекает кандидатов, математический валидатор отсеивает ложные срабатывания.

## Архитектура

```
┌─────────────────────────────────────────────────┐
│                   DLP (конвейер)                 │
│  ┌──────────────┐     ┌──────────────────────┐  │
│  │   Analyzer   │────▶│     Validator        │  │
│  │  (RegEx-1 ур.)│     │  (валидация-2 ур.)   │  │
│  └──────────────┘     └──────────────────────┘  │
│       │                       │                  │
│       ▼                       ▼                  │
│  Candidate              Finding                  │
│  (структурное          (подтверждённая           │
│   совпадение)           сущность)                │
└─────────────────────────────────────────────────┘
```

## Структура проекта

```
dlp/
├── src/
│   ├── __init__.py          # публичный API пакета
│   ├── analyzer.py          # Analyzer, Candidate, Rule, Finding
│   ├── validator.py         # Validator, VALIDATOR_NAMES
│   ├── dlp.py               # DLP (конвейер)
│   ├── rules.yml            # реестр правил
│   └── main.py              # CLI: потоковая инспекция stdin
├── tests/
│   ├── conftest.py
│   ├── test_rules_scan.py   # 4 параметризованных теста
│   └── test_rules/
│       ├── __main__.py      # точка входа генератора
│       ├── config.py        # типы, настройки, шаблоны
│       ├── checksums.py     # функции контрольных сумм
│       ├── values.py        # фабрики и операции
│       ├── specs.py         # ENTITY_SPECS
│       ├── dataset.py       # build_records
│       ├── writers.py       # .txt/.csv/.json/.docx
│       └── generator.py     # generate() + CLI
├── testdata/
│   ├── positive/            # валидные данные (4 категории × 4 формата)
│   └── negative/            # невалидные данные (4 категории × 4 формата)
├── requirements.txt
├── .gitignore
└── README.md
```

## Зависимости

```
faker>=30.0.0      # генерация синтетических данных
python-docx>=1.1.0 # запись .docx
pytest>=8.0.0      # тестирование
PyYAML>=6.0        # парсинг rules.yml
```

## Форматы выходных данных

Каждый файл содержит метаданные в заголовке (`.txt`) или в структуре JSON:

- **entities** — перечень обнаруживаемых сущностей
- **scenarios** — перечень сценариев
- **count** — количество записей
- **seed** — сид генератора
- **synthetic** — признак синтетических данных

## Быстрый старт

```bash
cd dlp
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Сгенерировать тестовые данные
python -m tests.test_rules

# 2. Проверить инспекцию на файле
cat testdata/positive/personalData.txt | python -m src.main

# 3. JSON-вывод
cat testdata/positive/payment.txt | python -m src.main --json

# 4. Завершить после чтения всего потока
cat testdata/positive/personalData.txt | python -m src.main --stop-on-eof
```

## Пакет `src` — конвейер инспекции

| Модуль | Назначение |
|--------|------------|
| `analyzer.py` | Загрузка правил из `rules.yml`, компиляция RegEx, поиск кандидатов (`Analyzer.scan()`) |
| `validator.py` | Математические и контекстные проверки кандидатов (`Validator.validate()`) |
| `dlp.py` | Объединение анализатора и валидатора в единый конвейер (`DLP.inspect()`) |
| `rules.yml` | Реестр RegEx-правил: имя, категория, сущность, шаблон, имя валидатора |
| `main.py` | CLI: непрерывная потоковая инспекция из stdin |

### API

```python
from src.dlp import DLP

dlp = DLP()
findings = dlp.inspect("СНИЛС: 112-233-445 95")
# [Finding(rule='snils', category='personalData', entity='СНИЛС',
#          value='112-233-445 95', start=7, end=21)]
```

Зависимости подменяемы — упрощает модульное тестирование отдельных уровней:

```python
from src.dlp import DLP
from src.analyzer import Analyzer
from src.validator import Validator

dlp = DLP(analyzer=Analyzer(rules), validator=Validator())
```

## Пакет `tests/test_rules` — генератор тестовых данных

Декларативный генератор синтетических записей с детерминированным сидом (`seed=20260421`).

### Модули

| Модуль | Назначение |
|--------|------------|
| `config.py` | Настройки, типы (`Record`, `EntitySpec`, `Variant`), шаблоны контекста |
| `checksums.py` | Функции расчёта контрольных сумм (Лун, Mod101, Mod11, Mod10) |
| `values.py` | Фабрики базовых значений и операции трансформации |
| `specs.py` | `ENTITY_SPECS` — декларативное описание позитивных/негативных сценариев |
| `dataset.py` | Сборка записей (`build_records`), формирование смешанных документов |
| `writers.py` | Запись в `.txt`, `.csv`, `.json`, `.docx` с метаданными |
| `generator.py` | Точка входа: `generate()` + CLI-обёртка |

### Запуск генератора

```bash
python -m tests.test_rules --output testdata --seed 20260421
```

Результат — 4 категории × 2 полярности × 4 формата = 32 файла в `testdata/positive/` и `testdata/negative/`.

## Тесты

Четыре параметризованных теста через `pytest.mark.parametrize`:

| Тест | Проверяет |
|------|-----------|
| `test_positive_cases_are_detected_by_pipeline` | Позитивные кейсы проходят полный конвейер |
| `test_negative_cases_are_rejected_by_pipeline` | Негативные кейсы отбрасываются конвейером |
| `test_analyzer_finds_patterns_in_positive_cases` | Регекс-анализатор находит кандидатов в позитивных |
| `test_analyzer_finds_patterns_in_negative_cases` | Анализатор либо не находит, либо даёт кандидата на отсев |

```bash
pytest tests/test_rules_scan.py -v
```

## Реестр правил (`src/rules.yml`)

10 правил, охватывающих 3 категории:

### personalData

| Сущность | Шаблон | Валидатор |
|----------|--------|-----------|
| Паспорт РФ | 10 цифр, серия 4 (2+2), номер 6 | `validate_passport` — серия ≠ 0000/9999 |
| СНИЛС | XXX-XXX-XXX YY | `validate_snils` — модуль 101, веса 9…1 |
| ИНН физ. лица | 12 цифр | `validate_inn` — две контрольные цифры, модуль 11 |
| Полис ОМС | 16 цифр | `validate_oms` — Mod10 ISO/HL7 27931:2009 |
| Телефон | +7/8 + 10 цифр | `validate_phone` — префикс +8 отклоняется |
| E-mail | local@domain.tld | `validate_email` — полный формат, 2-6 букв зона |

### payment

| Сущность | Шаблон | Валидатор |
|----------|--------|-----------|
| Банковская карта | 16 цифр, префикс 4/5/6 | `validate_card` — алгоритм Луна |
| CVV/CVC | 3 цифры с маркером | `validate_cvv` — контекстный маркер обязателен |

### credentials

| Сущность | Шаблон | Валидатор |
|----------|--------|-----------|
| API-ключ | sk_/pk_ + 29+ символов | `validate_api_key` — без пробелов |
| Пароль | password/pwd/пароль + 8+ символов | `validate_password` — контекстный маркер обязателен |

## Негативные сценарии

| Категория | Примеры |
|-----------|---------|
| passport | Запрещённые серии (0000, 9999), неверная длина, обфускация |
| snils | Неверная контрольная сумма, все нули |
| inn | Неверная контрольная сумма, неверная длина |
| oms | Неверная контрольная сумма, неверная длина |
| phone | Отсутствие префикса, +8, короткая длина, обфускация |
| email | Отсутствие @, двойной @, нет зоны, пустая локальная часть |
| card | Неверная контрольная сумма, неверный префикс, обфускация |
| cvv | Отсутствие контекстного маркера, неверная длина |
| api_key | Короткая длина, неверный префикс, пробелы |
| password | Отсутствие контекста, короткая длина, неверный маркер |
