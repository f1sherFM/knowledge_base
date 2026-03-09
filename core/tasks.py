from django.conf import settings
from django.core.cache import cache

from knowledge_base.celery import app


@app.task
def warm_public_notes_cache() -> dict[str, int]:
    from notes.models import Note

    notes = list(
        Note.objects.public()
        .with_metrics()
        .with_related()[: settings.PAGINATE_BY]
        .values("slug", "title", "view_count")
    )
    cache.set("public_notes_page_1", notes, settings.CACHE_TTL)
    return {"count": len(notes)}
