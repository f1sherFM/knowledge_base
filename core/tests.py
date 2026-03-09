import pytest
from django.core.cache import cache

from core.tasks import warm_public_notes_cache


@pytest.mark.django_db
def test_public_cache_warm_task(note_factory, user_factory):
    cache.clear()
    author = user_factory(username="author")
    note_factory(author=author, title="Cached note")

    result = warm_public_notes_cache.delay().get(timeout=5)

    assert result["count"] == 1
    assert cache.get("public_notes_page_1")[0]["title"] == "Cached note"
