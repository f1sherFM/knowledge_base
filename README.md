# Knowledge Base

[![Coverage](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml/badge.svg)](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml)
[![Tests](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml/badge.svg)](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml)
[![Lint](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml/badge.svg)](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml)

`knowledge_base` is a production-like Django pet project for a personal knowledge base: notes, study summaries, technical guides, bug fixes, and ideas. The scope stays intentionally tight: a clean core, clear business rules, reusable query logic, and a complete HTML + API baseline without premature complexity.

## Screenshots

### Home

![Home page](docs/screenshots/home.png)

### Note detail

![Note detail](docs/screenshots/note-detail.png)

### Tag page

![Tag page](docs/screenshots/tag-page.png)

## Features

- Public and private notes with author-only editing.
- Search across title, content, and tags.
- Tags with slug generation and case-insensitive uniqueness.
- Comments with soft delete.
- Voting with update-in-place behavior.
- Favorites for authenticated users.
- HTML interface and DRF API with JWT authentication.
- Shared selectors/query helpers reused across HTML and API.
- CI with tests, lint, format check, and coverage report.

## Architecture decisions

- `core/selectors.py` is the source of truth for visibility rules and shared note query logic.
- `comments_count` and `vote_score` are annotated at queryset level to avoid N+1 queries in lists and detail pages.
- `vote_score` uses a `Subquery`, so it is not corrupted by JOIN duplication with comments.
- Tag visibility is protected: if a user cannot see any note for a tag, both HTML and API return `404`.
- The project keeps a single `settings.py` and avoids over-engineering in the early stage.

## Tech stack

- Python 3.13
- Django 5.2 LTS (exact patch in `requirements.txt`; [upstream support table](https://www.djangoproject.com/download/#supported-versions))
- Django REST Framework
- Simple JWT
- SQLite
- Pytest
- Ruff

## Quick start

### Windows PowerShell

```powershell
python -m venv .venv
Copy-Item .env.example .env
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py createsuperuser
.\.venv\Scripts\python manage.py runserver
```

### Generic

```bash
python -m venv .venv
source .venv/bin/activate
cp .env.example .env
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/admin/`

Local dotenv files are ignored by Git. The example explicitly enables the
development profile. The default profile and Docker entry point are production:
set a strong private `SECRET_KEY` (at least 50 characters), `DEBUG=False`, and the
deployment's `ALLOWED_HOSTS` before starting. Generate and store the key outside
the repository; do not copy any development key into production. Production
session/CSRF cookies require HTTPS; terminate TLS at the deployment proxy and
configure `CSRF_TRUSTED_ORIGINS` for the public origin. The test suite selects its
own isolated SQLite settings by default and never uses a local dotenv file or the deployment database URL. To test PostgreSQL, use only a disposable server: set `KB_TEST_DATABASE_URL` to its URL with a role allowed to create the temporary test database.

## Project structure

- `knowledge_base/` - settings, root URLs, ASGI/WSGI
- `accounts/` - signup/login, profile model, profile page
- `notes/` - note model, HTML CRUD, search, privacy rules
- `tags/` - tag model and tag page
- `comments/` - comments and soft delete logic
- `votes/` - voting model and vote update logic
- `favorites/` - favorites page and add/remove behavior
- `api/` - serializers, permissions, pagination, REST endpoints
- `core/` - selectors, services, constants
- `templates/` - shared and app HTML templates
- `docs/screenshots/` - README screenshots

## HTML routes

- `GET /`
- `GET /notes/`
- `GET|POST /notes/create/`
- `GET|POST /notes/<slug>/` (for the literal slug `create`, detail is `/notes/create/detail/`; existing rows need no migration)
- `GET|POST /notes/<slug>/edit/`
- `GET|POST /notes/<slug>/delete/`
- `GET /tags/<slug>/`
- `GET /favorites/`
- `GET /profile/<username>/`
- `GET|POST /accounts/signup/`
- `GET|POST /accounts/login/`

## API endpoints

### Auth

- `POST /api/auth/token/`
- `POST /api/auth/token/refresh/`

### Notes

- `GET /api/notes/`
- `POST /api/notes/`
- `GET /api/notes/<slug>/`
- `PATCH /api/notes/<slug>/`
- `DELETE /api/notes/<slug>/`

### Comments

- `GET /api/notes/<slug>/comments/`
- `POST /api/notes/<slug>/comments/`

### Votes

- `POST /api/notes/<slug>/vote/`

### Favorites

- `POST /api/notes/<slug>/favorite/`
- `DELETE /api/notes/<slug>/favorite/`
- `GET /api/favorites/`

### Tags

- `GET /api/tags/`
- `GET /api/tags/<slug>/notes/`

## API examples

Get JWT pair:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"password"}'
```

Create a note:

```bash
curl -X POST http://127.0.0.1:8000/api/notes/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Django tips","content":"Use select_related.","is_public":true,"tag_names":["django","orm"]}'
```

Vote for a note:

```bash
curl -X POST http://127.0.0.1:8000/api/notes/django-tips/vote/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"value":1}'
```

HTML note forms submit a revision timestamp: if a note changed since the form
opened, the stale submission is rejected without replacing its text or tags.
JSON PATCH updates only submitted fields; simultaneous writes to the same field
are last-write-wins. Neither edit path rewrites the view counter.

## Quality gates

Run tests:

```bash
pytest -q
```

Run coverage:

```bash
pytest --cov=. --cov-report=term-missing
```

Run lint:

```bash
ruff check .
ruff format --check .
```

## Verification

The project was re-checked in a fresh clone with a clean virtual environment:

- dependency installation from `requirements-dev.txt`
- `python manage.py migrate`
- `python manage.py check`
- `pytest -q`
- `pytest --cov=. --cov-report=term-missing`
- `ruff check .`
- `ruff format --check .`

Current local result:

- See the linked CI runs above for current test counts and coverage.

## Read path and maintenance

Note lists and details read directly from the database, so making a note private is effective on the very next request. The old process-local cache and Celery warm-up command are removed; stop any old scheduled `warm_public_cache` jobs when upgrading. Comment API reads load only the requested page.

The test workflow checks the installed Django series against its support window on pushes, PRs and a monthly schedule. Review the [upstream support table](https://www.djangoproject.com/download/#supported-versions), refresh the patch pin regularly and update the window when changing series. The guard deliberately alerts before the start of the final support month (April 2028 for 5.2 LTS).
