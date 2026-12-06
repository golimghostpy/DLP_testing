# DLP — инспекция контента на основе RegEx-правил

Python-библиотека и CLI-инструмент для обнаружения синтетически сгенерированных персональных данных, платёжных реквизитов и учётных данных в текстовом потоке. Конвейер: RegEx-анализатор извлекает сущности по правилам из `rules.yml`.

## Архитектура

```
┌─────────────────────────────────────────────┐
│                   DLP                       │
│  ┌───────────────────────────────────────┐  │
│  │               Analyzer                │  │
│  │         (поиск по RegEx-правилам)     │  │
│  └───────────────────────────────────────┘  │
│                      │                      │
│                      ▼                      │
│                   Finding                   │
└─────────────────────────────────────────────┘
```

## Структура проекта

```
dlp/
├── src/
│   ├── __init__.py          # публичный API пакета
│   ├── analyzer.py          # Analyzer, Candidate, Rule, Finding
│   ├── dlp.py               # DLP (интерфейс инспекции)
│   ├── rules.yml            # реестр RegEx-правил
│   └── main.py              # CLI: потоковая инспекция stdin
├── tests/
│   ├── conftest.py
│   ├── test_rules_scan.py   # параметризованные тесты
│   └── test_rules/
│       ├── __main__.py      # точка входа генератора
│       ├── config.py        # типы, настройки, шаблоны
│       ├── values.py        # фабрики и операции
│       ├── specs.py         # ENTITY_SPECS
│       ├── adversarial.py   # пограничные и конфликтующие кейсы
│       ├── dataset.py       # build_records
│       ├── writers.py       # запись в .txt/.csv/.json/.docx
│       └── generator.py     # generate() + CLI
├── testdata/
│   ├── positive/            # данные для позитивных сценариев
│   └── negative/            # данные для негативных сценариев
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

## Пакет `src` — RegEx-анализатор

| Модуль | Назначение |
|--------|------------|
| `analyzer.py` | Загрузка правил из `rules.yml`, компиляция RegEx, поиск кандидатов (`Analyzer.scan()`) |
| `dlp.py` | Интерфейс инспекции (`DLP.inspect()`, `DLP.scan()`) |
| `rules.yml` | Реестр RegEx-правил: имя, категория, сущность, шаблон |
| `main.py` | CLI: непрерывная потоковая инспекция из stdin |

### API

```python
from src.dlp import DLP

dlp = DLP()
findings = dlp.inspect("СНИЛС: 112-233-445 95")
# [Finding(rule='snils', category='personalData', entity='СНИЛС',
#          value='112-233-445 95', start=7, end=21)]
```

Зависимости подменяемы:

```python
from src.dlp import DLP
from src.analyzer import Analyzer

dlp = DLP(analyzer=Analyzer(rules))
```

## Пакет `tests/test_rules` — генератор тестовых данных

Декларативный генератор синтетических записей с детерминированным сидом (`seed=20260421`).

### Модули

| Модуль | Назначение |
|--------|------------|
| `config.py` | Настройки, типы (`Record`, `EntitySpec`, `Variant`), шаблоны контекста |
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

Параметризованные тесты через `pytest.mark.parametrize`:

| Тест | Что проверяет |
|------|---------------|
| `test_rules_are_compiled_and_safe` | Правила загружены, скомпилированы, без lookaround, с `re.IGNORECASE` |
| `test_positive_cases_are_detected` | Позитивный контекст даёт находку нужной сущности через `DLP.inspect()` |
| `test_negative_cases_are_not_detected` | Негативный контекст не даёт находку этой сущности |
| `test_adversarial_case` | Пограничные кейсы дают ровно ожидаемые сущности и не дают ложных |

### Запуск

```bash
pytest test_rules_scan.py -v
```

### Allure-отчёт

```bash
pytest test_rules_scan.py --alluredir=allure-results -v
allure generate allure-results -o allure-report --clean
allure open allure-report
```

`allure-results/` — сырые данные `allure-pytest`; для HTML-отчёта нужен установленный [Allure CLI](https://allurereport.org/docs/install/). Альтернатива без генерации папки: `allure serve allure-results`.

## Реестр правил (`src/rules.yml`)

10 правил, охватывающих 3 категории:

### personalData

| Сущность | Шаблон |
|----------|--------|
| Паспорт РФ | 10 цифр, серия 4 (2+2), номер 6; серия `0000`/`9999` не считается валидной |
| СНИЛС | 11 цифр; без контекста формат `XXX-XXX-XXX YY`, с маркером допускаются нестандартные группировки/обфускация |
| ИНН физ. лица | 12 цифр; только с маркером, допускаются нестандартные группировки/обфускация |
| Полис ОМС | 16 цифр |
| Телефон | +7/8 + 10 цифр; только с маркером, допускаются нестандартные группировки/обфускация |
| E-mail | local@domain.tld |

### payment

| Сущность | Шаблон |
|----------|--------|
| Банковская карта | 16 цифр, префикс 4/5/6 |
| CVV/CVC | 3 цифры с маркером (`CVV`/`CVC`/`CVV2`/`CVC2`, `код безопасности`) |

### credentials

| Сущность | Шаблон |
|----------|--------|
| API-ключ | Только префиксы `sk_`/`pk_` + 29+ символов (другие форматы токенов не покрываются) |
| Пароль | password/pwd/пароль + 8+ символов |

## Негативные сценарии

| Категория | Примеры |
|-----------|---------|
| passport | Неверная длина, серия 0000/9999, номер без контекста |
| snils | Неверная длина, неверная группировка, ложные фразы |
| inn | Неверная длина, число без маркера ИНН |
| oms | Неверная длина, полисы КАСКО/путешественника без ОМС |
| phone | Короткая длина, слишком длинный номер, слова-ловушки (`телевизор`, `мобилизация`) |
| email | Отсутствие @, двойной @, нет зоны, пустая локальная часть |
| card | Неверный префикс, неверная длина, обфускация |
| cvv | Отсутствие контекстного маркера, неверная длина |
| api_key | Короткая длина, неверный префикс |
| password | Отсутствие контекста, короткая длина, неверный маркер |
