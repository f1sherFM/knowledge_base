# База знаний 2.0

**NANDE · Техническая библиотека для личных знаний и открытых публикаций**

[English](README.md) · [Русский](README.ru.md)

[![Тесты](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml) [![Линтер](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml/badge.svg?branch=main)](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml) [![Покрытие](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml/badge.svg?branch=main)](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml)

Knowledge Base — приложение NANDE для хранения справочных материалов и публикаций. Собирайте технические заметки, конспекты, решения ошибок и руководства; сохраняйте личные материалы приватными или публикуйте полезные находки для других читателей. Новый интерфейс Workbench объединяет поиск, чтение и редактор в адаптивном рабочем пространстве, сохраняя понятное ядро Django без лишней сложности.

## Workbench в действии

![Русскоязычная база знаний: каталог, поиск и боковая панель](docs/screenshots/workbench-ru.webp)

*Обзор каталога на русском языке. Это реальные снимки браузера с синтетическими демонстрационными данными.*

![Русский редактор с тегами и настройкой доступа](docs/screenshots/editor-ru.webp)

*Редактор объединяет текст, организацию материала и настройки видимости в одном рабочем пространстве.*

<img src="docs/screenshots/mobile-ru.webp" width="390" alt="Русский интерфейс базы знаний на мобильном экране" />

<details>
<summary>Английский интерфейс: каталог, редактор и мобильная версия</summary>

![Англоязычный интерфейс базы знаний](docs/screenshots/workbench-en.webp)

![Англоязычный редактор заметки](docs/screenshots/editor-en.webp)

<img src="docs/screenshots/mobile-en.webp" width="390" alt="Английский интерфейс базы знаний на мобильном экране" />

</details>

## Возможности

| Сценарий | Функции |
| --- | --- |
| Поиск | Поиск по заголовкам, тексту и тегам; фильтр видимости; сортировка по новизне, обновлению или рейтингу; пагинация с сохранением фильтров. |
| Создание | Создание, редактирование и удаление собственных заметок; теги, счётчик символов и явный выбор видимости публикации. |
| Чтение | Удобная страница материала с автором, датами, видимостью, тегами и действиями. Профили авторов и страницы тегов. |
| Взаимодействие | Комментарии, один голос за заметку с возможностью изменения, сохранение в избранное. Комментарии удаляются мягко. |
| Приватность | Приватные заметки видит только автор. Новая заметка в HTML-редакторе по умолчанию приватна. При конфликте устаревшей версии редактор не перезаписывает несохранённый черновик. |
| Язык | **RU** или **EN** на общей панели NANDE. Формы, валидация, сообщения, даты и подписи интерфейса переключаются; пользовательский текст и значения API остаются неизменными. |

Адаптивный дизайн поддерживает управление с клавиатуры, видимый фокус, понятные текстовые статусы и нативный HTML: основные действия доступны без JavaScript.

## Часть NANDE

Четыре самостоятельных приложения Django используют общую дизайн-систему Workbench и настраиваемую навигацию, сохраняя собственные базы данных и права доступа.

| Приложение | Назначение | Локальный адрес по умолчанию |
| --- | --- | --- |
| [Dev Dashboard](https://github.com/f1sherFM/Dev_Dashboard) | Ежедневная работа, цели и привычки | `http://127.0.0.1:8101` |
| [Knowledge System](https://github.com/f1sherFM/knowledge_System) | Личный блокнот со связанными заметками | `http://127.0.0.1:8102` |
| **Knowledge Base** | Справочная библиотека, приватные заметки и открытые материалы | `http://127.0.0.1:8103` |
| [Team Task Manager](https://github.com/f1sherFM/Team_Task_Manager) | Рабочие пространства, проекты и задачи | `http://127.0.0.1:8104` |

Переключатель переносит только выбранный язык на настроенный адрес. Сессии, учётные данные и приватное содержимое между приложениями не передаются. `GET /healthz/` и `GET /ecosystem/summary/` используются для проверки доступности и интеграции с Dashboard: summary возвращает агрегированные показатели и сведения о последних **публичных** заметках, но не содержимое приватных.

## Стек и архитектура

Python 3.13 · Django 5.2 LTS · Django REST Framework · Simple JWT · шаблоны Django и CSS · SQLite / PostgreSQL · Gunicorn · WhiteNoise · Pytest · Ruff

- В `core/selectors.py` сосредоточены общие правила видимости и запросов; `core/catalog.py` отвечает за фильтры. Сначала проверяются права, затем уточняется выборка.
- Количество комментариев и рейтинг вычисляются на уровне запроса; рейтинг использует подзапрос, защищая сумму от дублирования JOIN. Комментарии загружаются постранично.
- Названия тегов уникальны без учёта регистра; заметки и теги используют уникальные Unicode-slug. Недоступные теги возвращают `404` в HTML и API.
- Заметки читаются непосредственно из БД: изменение видимости учитывается уже на следующем запросе без устаревшего локального кеша.
- HTML и REST используют общие бизнес-правила, сохраняя контракты API. HTML проверяет ревизию, JSON PATCH изменяет только переданные поля (при конкурентной записи одного поля побеждает последняя запись).

```text
knowledge_base/  настройки, URL, ASGI/WSGI
accounts/        регистрация, вход, профили пользователей
notes/           модель заметок, CRUD, каталог, приватность и ревизии
tags/            теги и страницы тегов
comments/        комментарии и мягкое удаление
votes/           голосование и расчёт рейтинга
favorites/       избранные заметки
api/             сериализаторы, пагинация, права, REST-представления
core/            селекторы, общие сервисы, локализация и интеграция
locale/          каталог gettext для русского языка (PO и MO)
templates/       двуязычные серверные HTML-шаблоны
static/          общий CSS Workbench и улучшения для браузера
scripts/         проверки срока поддержки и локализации
docs/            UX-отчёты, дизайн-система и скриншоты
```

## Локальный запуск

Клонируйте выпущенную версию из основной ветки (рекомендуется Python 3.13):

```bash
git clone --branch main https://github.com/f1sherFM/knowledge_base.git
cd knowledge_base
```

### Linux / macOS

```bash
python -m venv .venv
source .venv/bin/activate
cp .env.example .env
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8103
```

### Windows PowerShell

```powershell
python -m venv .venv
Copy-Item .env.example .env
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py createsuperuser
.\.venv\Scripts\python manage.py runserver 8103
```

Откройте [базу знаний](http://127.0.0.1:8103/) или [Django Admin](http://127.0.0.1:8103/admin/). Остальные приложения NANDE не обязательны для локальной работы; ссылки ведут на настроенные адреса работающих сервисов.

### Одновременный локальный запуск четырёх приложений

Для проверки экосистемы с авторизацией используйте отдельные имена хостов или loopback-адреса. Браузер разделяет cookie по хосту, **а не по порту**: один адрес `127.0.0.1` для всех приложений может привести к перезаписи независимых сессий и CSRF-cookie. Укажите во всех локальных конфигурациях следующие адреса:

```dotenv
DEV_DASHBOARD_URL=http://127.0.0.11:8101
KNOWLEDGE_SYSTEM_URL=http://127.0.0.12:8102
KNOWLEDGE_BASE_URL=http://127.0.0.13:8103
TASK_MANAGER_URL=http://127.0.0.14:8104
```

В Knowledge Base добавьте `127.0.0.13` в `ALLOWED_HOSTS` и запустите `python manage.py runserver 127.0.0.13:8103` (на Windows используйте Python из виртуального окружения). Откройте `http://127.0.0.13:8103/`. Остальные приложения запустите на соответствующих хостах и портах; добавьте каждый хост в список разрешённых хостов его приложения. Если ОС не позволяет привязаться к дополнительным loopback-адресам, сопоставьте разные локальные имена с `127.0.0.1` и укажите соответствующие URL и разрешённые хосты в настройках. Одиночный запуск выше не меняется; не используйте эту примерную конфигурацию в production.

### Конфигурация и развёртывание

Скопируйте [`.env.example`](.env.example) для разработки. Локальные dotenv-файлы игнорируются Git. При необходимости измените параметры:

| Параметр | Назначение |
| --- | --- |
| `DJANGO_ENV`, `DEBUG` | Для локальной работы — профиль разработки; по умолчанию используется production, где обязателен `DEBUG=False`. |
| `SECRET_KEY` | Секрет подписания. Создайте и храните надёжный ключ развёртывания (не менее 50 символов) вне репозитория. |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Реальные имена хостов и доверенные публичные HTTPS-адреса. |
| `DATABASE_URL` | Необязательное подключение PostgreSQL; без него используется локальная SQLite. |
| `LANGUAGE_CODE`, `TIME_ZONE` | По умолчанию русский (`ru-ru`) и `Asia/Yekaterinburg`; язык интерфейса можно переключить на английский. |
| `DEV_DASHBOARD_URL`, `KNOWLEDGE_SYSTEM_URL`, `KNOWLEDGE_BASE_URL`, `TASK_MANAGER_URL` | Настраиваемые адреса приложений экосистемы. |
| `ECOSYSTEM_CURRENT_SERVICE` | `knowledge_base` для активного состояния навигации. |

Dockerfile запускает миграции, сбор статики и Gunicorn в режиме **production** (по умолчанию `PORT=8000`, число процессов настраивает `WEB_CONCURRENCY`). Передайте настройки через окружение и обеспечьте постоянное хранение БД/медиа там, где это необходимо. Сделайте резервную копию БД до миграций, настройте HTTPS и доверенный прокси/источники, не используйте ключ разработки в production.

Старый локальный кеш публичных заметок и команда прогрева Celery удалены; при обновлении остановите прежние расписания `warm_public_cache`, если они остались.

## API

DRF API использует JWT. HTML работает с сессиями и формами с CSRF-защитой. Локализация Workbench не меняет поля API и прежние значения видимости: HTML-форма по умолчанию приватна, в API/модели сохранено публичное значение, поэтому передавайте `is_public` явно.

| Метод | Путь |
| --- | --- |
| `POST` | `/api/auth/token/` · `/api/auth/token/refresh/` |
| `GET`, `POST` | `/api/notes/` |
| `GET`, `PATCH`, `DELETE` | `/api/notes/<slug>/` |
| `GET`, `POST` | `/api/notes/<slug>/comments/` |
| `POST` | `/api/notes/<slug>/vote/` |
| `POST`, `DELETE` | `/api/notes/<slug>/favorite/` |
| `GET` | `/api/favorites/` · `/api/tags/` · `/api/tags/<slug>/notes/` |

Получите пару JWT для локальной учётной записи (замените заполнители; не добавляйте пароли в коммиты):

```bash
curl -X POST http://127.0.0.1:8103/api/auth/token/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"<username>","password":"<password>"}'
```

Создайте приватную заметку:

```bash
curl -X POST http://127.0.0.1:8103/api/notes/ \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"title":"Django tips","content":"Use select_related.","is_public":false,"tag_names":["django","orm"]}'
```

Проголосуйте за доступную заметку (`<slug>` возвращает API заметок):

```bash
curl -X POST 'http://127.0.0.1:8103/api/notes/<slug>/vote/' \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"value":1}'
```

**HTML-маршруты:** `/`, `/notes/`, `/notes/create/`, `/notes/<slug>/`, `/notes/<slug>/edit/`, `/notes/<slug>/delete/`, `/tags/<slug>/`, `/favorites/`, `/profile/<username>/`, `/accounts/signup/`, `/accounts/login/`. Для сохранённого slug `create` используется `/notes/create/detail/`.

## Проверки качества

```bash
python manage.py check
python manage.py makemigrations --check --dry-run --settings=knowledge_base.settings_test
pytest -q
pytest --cov=. --cov-report=term-missing
ruff check .
ruff format --check .
python scripts/check_locales.py --audit-marked
python scripts/check_django_support.py
```

CI запускает изолированные SQLite- и PostgreSQL-тесты, проверку миграций, покрытия, линтинга, форматирования, полноты локализации и реальные сценарии Chromium на двух языках. Актуальные результаты доступны по бейджам. Тесты не используют локальный dotenv-файл и URL production-БД; `KB_TEST_DATABASE_URL` задавайте только для отдельного тестового PostgreSQL с ролью, которой разрешено создавать временную тестовую БД.

Запуск дополнительных браузерных тестов на Linux/macOS (в PowerShell задайте те же переменные через `$env:NAME = 'value'`):

```bash
python -m pip install playwright==1.62.0
python -m playwright install chromium
KB_TEST_BROWSER=1 KB_BROWSER_SCREENSHOTS=/tmp/kb-preview pytest -q notes/test_nande2_browser.py
```

Для уже установленного совместимого браузера задайте `KB_BROWSER_EXECUTABLE`. Браузерные тесты используют синтетические данные и проверяют адаптивность, авторизацию, поиск, редактор, приватность, голоса, избранное, конфликты, управление с клавиатуры и переключение языка.

Регулярно обновляйте patch-версию Django; актуальные сроки — в [таблице поддержки](https://www.djangoproject.com/download/#supported-versions). Проверка поддержки предупреждает до начала последнего месяца (апрель 2028 для 5.2 LTS).

## Документация и локализация

- [Общая дизайн-система Workbench](docs/design-system.md)
- [UX и локализация Knowledge Base 2.0](docs/nande2-ux.md)
- [Спецификация проекта](SPECIFICATION.md)
- [Инструкции для разработчиков](AGENTS.md)

Английский служит исходным языком, русский каталог хранится в [`locale/ru/LC_MESSAGES/django.po`](locale/ru/LC_MESSAGES/django.po). После изменения переводов выполните `python scripts/check_locales.py --compile --audit-marked`, чтобы обновить и проверить версионируемый MO-файл. Не изменяйте машинные значения и пользовательский текст. Сохраняйте черновик редактора перед переключением языка.
