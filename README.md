# Knowledge Base

[![Coverage](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml/badge.svg)](https://github.com/f1sherFM/knowledge_base/actions/workflows/coverage.yml)
[![Tests](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml/badge.svg)](https://github.com/f1sherFM/knowledge_base/actions/workflows/tests.yml)
[![Lint](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml/badge.svg)](https://github.com/f1sherFM/knowledge_base/actions/workflows/lint.yml)

`knowledge_base` is a Django pet project for a personal knowledge base: notes, study summaries, bug fixes, technical guides, and ideas. The project is intentionally built around a clean core without heavy early-stage features.

## Features

- public and private notes
- create, edit, delete, search, and paginate notes
- tags with automatic slug generation and case-insensitive uniqueness
- comments with soft delete
- votes with update-on-repeat behavior
- favorites list
- HTML interface and DRF API with JWT auth
- basic cache and Celery warmup task

## Architecture Decisions

- Shared query logic lives in [`core/selectors.py`](/Users/kiril/Personal%20Knowledge%20Base/core/selectors.py) to avoid duplicating privacy and annotation rules between HTML and API.
- Tags are normalized at the model layer and protected by a database-level case-insensitive constraint.
- `comments_count` and `vote_score` are added through queryset annotations, not per-object properties, to avoid N+1 queries.
- Comment deletion is soft delete only via `is_deleted`.
- API write operations reuse the same domain rules as the HTML layer.

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/admin/`

## Project Structure

- `knowledge_base/` - project settings, root URLs, Celery bootstrap
- `accounts/` - profile model, signup/login, profile page
- `notes/` - note model, HTML CRUD, search, privacy
- `tags/` - tag model and tag page
- `comments/` - comments and soft delete logic
- `votes/` - vote model and voting logic
- `favorites/` - favorites logic and favorites page
- `api/` - DRF serializers, permissions, endpoints, pagination
- `core/` - shared utilities, selectors, constants, tasks
- `templates/` - shared and app HTML templates

## HTML Routes

- `/`
- `/notes/`
- `/notes/create/`
- `/notes/<slug>/`
- `/notes/<slug>/edit/`
- `/notes/<slug>/delete/`
- `/tags/<slug>/`
- `/favorites/`
- `/profile/<username>/`
- `/accounts/signup/`
- `/accounts/login/`

## API Examples

Get JWT pair:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/token/ ^
  -H "Content-Type: application/json" ^
  -d "{\"username\":\"admin\",\"password\":\"password\"}"
```

Create note:

```bash
curl -X POST http://127.0.0.1:8000/api/notes/ ^
  -H "Authorization: Bearer <access_token>" ^
  -H "Content-Type: application/json" ^
  -d "{\"title\":\"Django tips\",\"content\":\"Use select_related.\",\"is_public\":true,\"tag_names\":[\"django\",\"orm\"]}"
```

Vote for note:

```bash
curl -X POST http://127.0.0.1:8000/api/notes/django-tips/vote/ ^
  -H "Authorization: Bearer <access_token>" ^
  -H "Content-Type: application/json" ^
  -d "{\"value\":1}"
```

Get favorites:

```bash
curl http://127.0.0.1:8000/api/favorites/ ^
  -H "Authorization: Bearer <access_token>"
```

## Tests

Run the suite:

```bash
pytest -q
```

Coverage report:

```bash
pytest --cov=. --cov-report=term-missing
```

The tests cover:

- note creation and privacy
- slug and tag normalization rules
- search and pagination
- soft delete comments
- vote update behavior
- add/remove favorite
- JWT auth and API permissions
- tags endpoints
- cache/Celery smoke behavior

## Background Task

The project includes `core.tasks.warm_public_notes_cache`, a small Celery task that warms the cached first page of public notes. In development and tests, Celery runs eagerly; for a real deployment, replace the in-memory broker/backend with Redis or another persistent broker.
