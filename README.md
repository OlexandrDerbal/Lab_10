# Інтернет-магазин · online-store 1.0.0

Лабораторна робота №10, варіант 3. Дербаль Олександр, ФеП-33.

Магазин зберігає назву, категорію, ціну, опис і залишок товару в SQLite.
Ціна на вході API задається в гривнях, у БД — у копійках. Купівля виконується
в транзакції, що запобігає списанню понад залишок. Це навчальний API без
автентифікації. Демонструйте його на локальній машині.

## Перший запуск у Windows (cmd)

Відкрийте папку Lab_10 з pyproject.toml. Потрібні Python 3.12, SQLite 3.35+
і доступ до інтернету під час встановлення залежностей.

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -e ".[dev]"
copy .env.example .env
python -m online_store.server --demo
```

Перейдіть до [Swagger UI](http://127.0.0.1:8000/docs) або
[стану сервісу](http://127.0.0.1:8000/health). Для зупинки натисніть Ctrl+C.
Наступного разу активуйте .venv і повторіть останню команду.
Сервер автоматично застосовує міграції. Параметр --demo додає шість товарів
лише за відсутності категорій. Для порожньої бази запустіть без --demo.
Окремо доступні store-init --demo, store-db list, store-db category Спорт.
Команда online-store відкриває початкове меню з окремими даними в пам’яті.

## Конфігурація

| Змінна | Локальне значення | Значення в контейнері |
|---|---|---|
| APP_ENV | development, test або production | production |
| DATABASE_URL | sqlite:///shop.sqlite3 | sqlite:////data/shop.sqlite3 |
| LOG_LEVEL | INFO, DEBUG, WARNING, ERROR або CRITICAL | INFO |
| APP_PORT | 8000 | 8000 |

Змінні процесу пріоритетніші за .env. Після зміни перезапустіть застосунок.
Приклад для cmd — set LOG_LEVEL=DEBUG. У production вимкнено журнал HTTP-доступу.
Значення URL та вміст .env не виводяться через /health. SQLite не потребує пароля.
Зберігайте локальні налаштування в .env, у Git додавайте тільки безпечний .env.example.
Якщо інтеграції потребуватимуть ключів, передавайте їх через GitHub Secrets
лише кроку, який їх потребує. Не додавайте значення до Dockerfile, образу чи журналу.

## Збірка та перевірка wheel

```bat
python -m build
python -m twine check --strict dist/*
dir dist
py -3.12 -m venv ..\wheel-test
..\wheel-test\Scripts\python -m pip install dist\online_store-1.0.0-py3-none-any.whl
..\wheel-test\Scripts\python -m pip check
..\wheel-test\Scripts\python -m online_store.server --demo
```

Спочатку зупиніть попередній сервер. У готовому ZIP файли .whl і .tar.gz уже є в dist.
Для встановлення wheel потрібен Python 3.12+ та залежності з PyPI.

## Docker

Потрібен Docker Desktop із Linux containers та BuildKit. Звільніть порт 8000.
Найпростіший варіант з іменованим томом та початковими даними

```bat
docker compose up -d --build --wait
docker compose ps
curl.exe http://127.0.0.1:8000/health
docker compose down
```

Альтернатива для демонстрації окремих команд

```bat
docker build -t online-store:1.0.0 .
docker image ls online-store
docker run -d --name shop10 -p 127.0.0.1:8000:8000 -e APP_ENV=production -e LOG_LEVEL=INFO -e DATABASE_URL=sqlite:////data/shop.sqlite3 -v shop10-data:/data online-store:1.0.0 python -m online_store.server --host 0.0.0.0 --demo
docker ps --filter name=shop10
docker logs shop10
curl.exe http://127.0.0.1:8000/health
```

Дочекайтеся стану healthy. Перевірте /docs. Після покупки виконайте
docker restart shop10 та повторіть GET /products/1. База в томі shop10-data.
Для повторного запуску наявного контейнера використовуйте docker start shop10.
Зупинка — docker stop shop10. Compose використовує свій окремий том.
Образ запускається від користувача shop (UID 10001). Звичайний CMD без --demo
створює схему без тестових товарів.

## Маршрути та сценарій захисту

У Swagger виберіть метод, натисніть Try it out, заповніть поля та натисніть Execute.
Спочатку перевірте початковий каталог, потім виконайте зміни.

| HTTP | Шлях | Дія або приклад |
|---|---|---|
| GET | /health | 200 при доступній схемі, 503 при помилці БД |
| GET | /products | name=МИШ, category=техніка, offset=0, limit=20 |
| GET | /products/{id} | Товар 1 — Миша, 4 шт. по 450,50 грн |
| GET | /categories/{id}/products | 3 — Навушники й Колонки |
| GET | /summary | Спочатку 5912,00 грн, найдорожча Клавіатура |
| GET | /batch?ids=1&ids=99 | HTTPX, результати 200 та 404 |
| GET | /price-preview | Підвищення на 5 % без запису в БД, ціни в копійках |
| POST | /products/{id}/purchase | Для id=1 передайте {"quantity":2}, потім {"quantity":3} |
| POST | /products | {"name":"Чохол","category_id":2,"price":"250.00","quantity":5} |
| PATCH | /products/{id} | Для створеного id передайте {"price":"275.50","quantity":8} |
| DELETE | /products/{id} | Видаліть створений товар, очікується 204 |

Після першої покупки залишиться 2 шт., сума знизиться до 5011,00 грн.
Друга спроба поверне 409. Для некоректної кількості очікується 422.
Перевірте відсутній товар (404). Схема доступна за /openapi.json.

## Архітектура

- src/online_store — конфігурація, міграції Alembic, запуск та початкове меню.
- src/store_api — маршрути FastAPI, моделі Pydantic, сервіс і клієнт HTTPX.
- src/store_db — репозиторії SQLAlchemy, SQLite і транзакція покупки.
- src/store_perf — NumPy, кеш статистики з очищенням та експерименти з потоками й процесами.
- tests — модульні та інтеграційні перевірки. Матеріали попередніх робіт є у docs та reports/lab09.

## Якість і CI/CD

```bat
ruff check .
ruff format --check .
mypy src
pytest -v --cov=src --cov-branch --cov-fail-under=80
git log -8 --oneline
git check-ignore .env
```

У .github/workflows/ci.yml на push, pull request або ручний запуск спочатку
виконуються перевірки quality, збірка й встановлення wheel у чистому середовищі.
Артефакти доступні у вкладці Actions. Далі завдання docker збирає образ, перевіряє
стан, UID, покупку й збереження даних після повторного створення контейнера.
scripts/smoke.py призначено для нового тестового тому CI, оскільки він змінює залишок.
Автоматичне розгортання та публікацію пакета не налаштовано.
На захисті покажіть Git, структуру, конфігурацію, тести, dist, Docker, Swagger і два завдання Actions.
