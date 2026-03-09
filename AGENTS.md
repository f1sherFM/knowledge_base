# Personal Knowledge Base

## About the project

`knowledge_base` is a Django project for storing and organizing a personal knowledge base:
notes, study summaries, bug fixes, technical guides, and ideas.

The project should feel like a production-like pet project without unnecessary complexity.
The goal is to build a strong, clean core that works both as a real tool and as a portfolio project.

---

## Core idea

The user can:

- create notes
- edit and delete their own notes
- add tags
- search across notes
- comment
- vote for useful notes
- add notes to favorites
- separate notes into public and private

The project combines ideas from a personal wiki, a knowledge base, and a note-taking system for a developer.

---

## Important

- Do not turn the project into an overloaded platform.
- Do not add AI, nested comments, Elasticsearch, or other heavy features at the start.
- Build a strong, understandable core first.
- The code must be readable, structured, and include useful Russian comments in important places.
- DRF + JWT must not be added immediately. Add them only at the API stage, after HTML/models/admin and social logic are complete.

---

## Project structure

Django project: `knowledge_base`

Apps:

- `accounts`
- `notes`
- `tags`
- `comments`
- `votes`
- `favorites`
- `api`
- `core`

### App responsibilities

#### `accounts`
User profile, auth-related logic, profile page.

#### `notes`
Core note business logic.

#### `tags`
Tags and note tagging logic.

#### `comments`
Comments for notes.

#### `votes`
Votes for notes (`+1` / `-1`).

#### `favorites`
User favorite notes.

#### `api`
DRF layer. Must be added only after the base HTML part and social logic are complete.

#### `core`
Shared utilities, mixins, selectors, services, constants.

---

## Models

### Profile
- user
- avatar
- bio
- created_at

### Note
- title
- slug
- content
- author
- is_public
- created_at
- updated_at
- view_count
- tags = ManyToMany(Tag)

### Tag
- name
- slug

### Comment
- note
- author
- text
- created_at
- updated_at
- is_deleted

### Vote
- note
- user
- value (`1` or `-1`)
- created_at

Constraint:
- `UniqueConstraint(note, user)`

### Favorite
- user
- note
- created_at

Constraint:
- `UniqueConstraint(user, note)`

---

## Business logic

### Notes
- public notes are visible to everyone
- private notes are visible only to the author
- only the author can create, edit, and delete a note

### Comments
- only authenticated users can comment
- only the comment author or staff can edit/delete a comment
- comment deletion must be implemented as soft delete via `is_deleted`

### Votes
- one user = one vote per note
- a repeated vote updates the existing vote

### Favorites
- a note can be added to favorites only once
- a note can be removed from favorites

---

## Implementation order (must be followed strictly)

### Stage 1 - HTML + models + admin
First implement the base Django part:

- models
- migrations
- Django admin
- HTML templates
- base navigation
- note, tag, and profile pages
- public/private notes

Do not start DRF at this stage.

---

### Stage 2 - Social logic
After the base HTML part is complete, add:

- comments
- votes
- favorites
- profile page with user notes
- access rules
- soft delete for comments

---

### Stage 3 - API (DRF + JWT)
Only after stages 1 and 2 are complete, add:

- DRF
- JWT auth
- notes API
- comments API
- votes API
- favorites API
- tags API

---

### Stage 4 - Cache / Celery / CI
After HTML and API are ready, add:

- caching
- background tasks / Celery
- CI
- linters / formatting
- final README polish

---

## Cross-cutting testing requirement

Do not postpone tests entirely to the final stage.

Key business logic must be covered as the project is implemented:

- after base models and HTML: tests for notes and privacy
- after social logic: tests for comments / votes / favorites
- after API: tests for permissions / JWT / endpoints

---

## HTML part

Required pages:

- `/`
- `/notes/`
- `/notes/<slug>/`
- `/notes/create/`
- `/notes/<slug>/edit/`
- `/tags/<slug>/`
- `/favorites/`
- `/profile/<username>/`

---

## API part

Prefix: `/api/`

### Auth
- `/api/auth/token/`
- `/api/auth/token/refresh/`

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

---

## Technical requirements

- slug for `Note` and `Tag`
- slug auto-generation if missing
- proper permissions
- `select_related` / `prefetch_related`
- search across notes by `title`, `content`, and `tags`
- basic pagination
- `comments_count`
- `vote_score`

---

## Tests

Minimum scenario coverage required by the end of implementation:

- note creation
- note privacy
- soft delete comments
- update existing vote
- add/remove favorite
- API permissions
- JWT auth
- search
- tags

---

## README

README must include:

- project description
- features
- architecture decisions
- quick start
- API examples
- tests
- project structure

---

## Early-stage limitations

Do not add these on early stages:

- nested comments
- markdown editor
- AI summary
- Elasticsearch
- team/org roles
- complex async features

Build a strong and clean base version first.
