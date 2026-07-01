import pytest
from django.core.cache import cache

from core.tasks import warm_public_notes_cache
from favorites.models import Favorite


def test_healthz_returns_ok(client):
    response = client.get("/healthz/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "knowledge_base"}


@pytest.mark.django_db
def test_ecosystem_summary_returns_library_metrics(client, note_factory, user_factory):
    author = user_factory(username="summary-author")
    note = note_factory(author=author, title="Public ecosystem note", is_public=True)
    private_note = note_factory(author=author, title="Private ecosystem note", is_public=False)
    Favorite.objects.create(user=author, note=note)
    note.comments.create(author=author, text="Useful")

    response = client.get("/ecosystem/summary/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "knowledge_base"
    assert payload["status"] == "ok"
    assert {"label": "Public notes", "value": 1} in payload["metrics"]
    assert {"label": "Total notes", "value": 2} in payload["metrics"]
    assert {"label": "Favorites", "value": 1} in payload["metrics"]
    assert payload["recent_items"][0]["label"] == note.title
    assert private_note.title not in [item["label"] for item in payload["recent_items"]]


@pytest.mark.django_db
def test_public_cache_warm_task(note_factory, user_factory):
    cache.clear()
    author = user_factory(username="author")
    note_factory(author=author, title="Cached note")

    result = warm_public_notes_cache.delay().get(timeout=5)

    assert result["count"] == 1
    assert cache.get("public_notes_page_1")[0]["title"] == "Cached note"
