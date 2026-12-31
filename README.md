# Knowledge Base 2.0

**NANDE · Technical library for personal knowledge and public reference**

[English](README.md) · [Русский](README.ru.md)

[![Tests](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml) [![Lint](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml/badge.svg?branch=main)](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml) [![Coverage](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml/badge.svg?branch=main)](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml)

Knowledge Base is the reference and publishing application in NANDE. Collect technical notes, study summaries, fixes, and guides; keep work private or publish what is useful to other readers. The new Workbench interface brings discovery, reading and editing into one responsive workspace, without turning a focused Django application into an overloaded platform.

## Workbench in action

![English Knowledge Base Workbench: catalogue, search and discovery sidebar](docs/screenshots/workbench-en.webp)

*English catalogue overview. These are actual browser captures using synthetic demonstration data.*

![English editor with tags and publication controls](docs/screenshots/editor-en.webp)

*The editor keeps writing, organization and publication visibility in a focused workspace.*

<img src="docs/screenshots/mobile-en.webp" width="390" alt="English Knowledge Base on a mobile screen" />

<details>
<summary>Russian interface: catalogue, editor and mobile</summary>

![Russian Knowledge Base Workbench](docs/screenshots/workbench-ru.webp)

![Russian note editor](docs/screenshots/editor-ru.webp)

<img src="docs/screenshots/mobile-ru.webp" width="390" alt="Russian Knowledge Base on a mobile screen" />

</details>

## What you can do

| Workflow | Features |
| --- | --- |
| Discover | Search titles, content and tags; filter by visibility; sort by newest, recently updated or highest rated; paginate without losing search filters. |
| Write | Create, edit and delete your own notes; tag them; see a character count; choose publication visibility explicitly. |
| Read | Open a comfortable article view with author, dates, visibility, tags and related actions. Browse author profiles and tag pages. |
| Interact | Comment, vote once per note (or update your vote), and save notes to favorites. Comments are soft-deleted. |
| Protect | Private notes are visible only to their authors. New notes in the HTML editor start private. Stale HTML edits are rejected without overwriting the unsaved draft. |
| Switch | Choose **RU** or **EN** in the shared NANDE navigation. Forms, validation, messages, dates and interface labels follow the selection; authored text and API values do not change. |

The responsive design uses keyboard-accessible controls, visible focus, explicit status labels and a native HTML workflow that does not require JavaScript for core operations.

## Part of NANDE

Four independent Django applications share the Workbench design system and configurable navigation, while keeping their own databases and access rules.

| Application | Role | Default local URL |
| --- | --- | --- |
| [Dev Dashboard](https://github.com/f1sherFM/Dev_Dashboard) | Daily work, goals and habits | `http://127.0.0.1:8101` |
| [Knowledge System](https://github.com/f1sherFM/knowledge_System) | Private connected notebook | `http://127.0.0.1:8102` |
| **Knowledge Base** | Discoverable reference library, private notes and published articles | `http://127.0.0.1:8103` |
| [Team Task Manager](https://github.com/f1sherFM/Team_Task_Manager) | Workspaces, projects and tasks | `http://127.0.0.1:8104` |

The switcher carries only the chosen language into the configured destination. It does not share sessions, login credentials or private content across the applications. `GET /healthz/` and `GET /ecosystem/summary/` provide health and dashboard integration; the latter returns aggregate metrics and recent **public** note information, not private note bodies.

## Stack and architecture

Python 3.13 · Django 5.2 LTS · Django REST Framework · Simple JWT · Django templates + CSS · SQLite / PostgreSQL · Gunicorn · WhiteNoise · Pytest · Ruff

- Shared visibility and query logic in `core/selectors.py` and catalog filters in `core/catalog.py`: access is checked before narrowing the results.
- Querysets annotate comment counts and vote scores; vote aggregation uses a subquery to avoid JOIN multiplication. Detail comments are loaded one page at a time.
- Tag names are unique case-insensitively; notes and tags use unique Unicode slugs. Invisible tags return `404` in HTML and API.
- Notes read directly from the database, so changes in visibility take effect on the next request, without stale process-local caches.
- The HTML and REST layers share business rules while preserving API contracts. HTML revision checks protect against lost updates; JSON PATCH only updates submitted fields (concurrent writes to the same field are last-write-wins).

```text
knowledge_base/  settings, URLs, ASGI/WSGI
accounts/        registration, authentication, user profiles
notes/           note model, CRUD, catalogue, privacy and revision checks
tags/            tagging and tag pages
comments/        comments and soft deletion
votes/           voting and score aggregation
favorites/       saved notes
api/             serializers, pagination, permissions and REST views
core/            selectors, shared services, localization and integration
locale/          gettext Russian catalogue (source and compiled)
templates/       server-rendered, bilingual HTML
static/          shared Workbench CSS and browser enhancements
scripts/         support-window and locale validation
docs/            UX/design reports and screenshots
```

## Run locally

Clone the released version from the default branch (Python 3.13 recommended):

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

Open [Knowledge Base](http://127.0.0.1:8103/) or [Django Admin](http://127.0.0.1:8103/admin/). Other NANDE applications are optional for local use; their links work when those services are running at the configured addresses.

### Running all four applications locally

For an authenticated four-app preview, use distinct loopback hostnames or IPs. Browsers scope cookies by host, **not by port**: using `127.0.0.1` for every app can overwrite their independent session and CSRF cookies. Set the following destinations in each application's local configuration:

```dotenv
DEV_DASHBOARD_URL=http://127.0.0.11:8101
KNOWLEDGE_SYSTEM_URL=http://127.0.0.12:8102
KNOWLEDGE_BASE_URL=http://127.0.0.13:8103
TASK_MANAGER_URL=http://127.0.0.14:8104
```

In Knowledge Base, add `127.0.0.13` to `ALLOWED_HOSTS`, and start on `python manage.py runserver 127.0.0.13:8103` (use the virtual-environment Python on Windows). Open `http://127.0.0.13:8103/`. Bind the other applications to their matching host and port and add each host to its own allowed-host list. If the OS cannot bind the loopback aliases, map distinct local hostnames to `127.0.0.1` and configure each application with the corresponding URL and allowed host. The single-app setup above is unchanged; do not use this sample configuration in production.

### Configuration and deployment

Copy [`.env.example`](.env.example) for development. Local dotenv files are ignored by Git. Adjust the settings if needed:

| Setting | Purpose |
| --- | --- |
| `DJANGO_ENV`, `DEBUG` | Development profile locally; default profile is production and requires `DEBUG=False`. |
| `SECRET_KEY` | Private signing key. Generate and store a strong deployment key (at least 50 characters) outside the repository. |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Your actual hostnames and trusted public HTTPS origins. |
| `DATABASE_URL` | Optional PostgreSQL connection; omitted uses local SQLite. |
| `LANGUAGE_CODE`, `TIME_ZONE` | Default Russian (`ru-ru`) and `Asia/Yekaterinburg`; the UI offers English too. |
| `DEV_DASHBOARD_URL`, `KNOWLEDGE_SYSTEM_URL`, `KNOWLEDGE_BASE_URL`, `TASK_MANAGER_URL` | Configurable ecosystem destinations. |
| `ECOSYSTEM_CURRENT_SERVICE` | `knowledge_base` for the navigation active state. |

The included Dockerfile runs migrations, collects static files and starts Gunicorn in **production** mode (default `PORT=8000`, configurable `WEB_CONCURRENCY`). Supply deployment settings through the environment and persist the database/media as appropriate. Back up the database before migrations, use HTTPS and trusted proxy/origin configuration, and never deploy the development secret.

The old process-local public-note cache and Celery warm-up command are removed; stop any old scheduled `warm_public_cache` jobs when upgrading.

## API reference

The DRF API supports JWT authentication. HTML is session-based and uses CSRF-protected forms. Existing API fields and visibility defaults remain unchanged by the Workbench localization: the HTML create form starts private; the API/model visibility default remains public, so send `is_public` explicitly.

| Method | Path |
| --- | --- |
| `POST` | `/api/auth/token/` · `/api/auth/token/refresh/` |
| `GET`, `POST` | `/api/notes/` |
| `GET`, `PATCH`, `DELETE` | `/api/notes/<slug>/` |
| `GET`, `POST` | `/api/notes/<slug>/comments/` |
| `POST` | `/api/notes/<slug>/vote/` |
| `POST`, `DELETE` | `/api/notes/<slug>/favorite/` |
| `GET` | `/api/favorites/` · `/api/tags/` · `/api/tags/<slug>/notes/` |

Get a JWT pair with your local account (replace placeholders; do not commit credentials):

```bash
curl -X POST http://127.0.0.1:8103/api/auth/token/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"<username>","password":"<password>"}'
```

Create a private note:

```bash
curl -X POST http://127.0.0.1:8103/api/notes/ \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"title":"Django tips","content":"Use select_related.","is_public":false,"tag_names":["django","orm"]}'
```

Vote on a visible note (`<slug>` is returned by the notes API):

```bash
curl -X POST 'http://127.0.0.1:8103/api/notes/<slug>/vote/' \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"value":1}'
```

**HTML routes:** `/`, `/notes/`, `/notes/create/`, `/notes/<slug>/`, `/notes/<slug>/edit/`, `/notes/<slug>/delete/`, `/tags/<slug>/`, `/favorites/`, `/profile/<username>/`, `/accounts/signup/`, `/accounts/login/`. The preserved detail route for literal slug `create` is `/notes/create/detail/`.

## Quality gates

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

CI checks isolated SQLite and PostgreSQL test suites, migrations, coverage, lint/format, locale completeness and real Chromium interactions in both languages. See the workflow badges for current results. Tests never use the deployment database URL or local dotenv file; point `KB_TEST_DATABASE_URL` only at a disposable PostgreSQL instance with a role allowed to create the temporary test database.

Run the optional real-browser checks locally on Linux/macOS (on PowerShell, set the same environment variables with `$env:NAME = 'value'`):

```bash
python -m pip install playwright==1.62.0
python -m playwright install chromium
KB_TEST_BROWSER=1 KB_BROWSER_SCREENSHOTS=/tmp/kb-preview pytest -q notes/test_nande2_browser.py
```

Set `KB_BROWSER_EXECUTABLE` if necessary for an installed compatible browser. The browser suite uses synthetic data; it covers layout, authentication, search, editing, privacy, votes, favorites, conflicts, keyboard access and language switching.

Keep the Django patch pin up to date; see the [upstream support table](https://www.djangoproject.com/download/#supported-versions). The support-window check deliberately alerts before the start of the final support month (April 2028 for 5.2 LTS).

## Documentation and localization

- [Shared Workbench design system](docs/design-system.md)
- [Knowledge Base 2.0 UX and localization notes](docs/nande2-ux.md)
- [Project specification](SPECIFICATION.md)
- [Developer instructions](AGENTS.md)

English is the source language; the Russian catalogue lives at [`locale/ru/LC_MESSAGES/django.po`](locale/ru/LC_MESSAGES/django.po). After editing translations, run `python scripts/check_locales.py --compile --audit-marked` to update and verify the tracked MO file. Keep machine values and user-authored text unchanged, and save an in-progress editor draft before switching languages.
