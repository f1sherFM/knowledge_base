from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone

from comments.models import Comment
from favorites.models import Favorite
from notes.models import Note
from tags.models import Tag


def healthz(_request):
    return JsonResponse({"status": "ok", "service": "knowledge_base"})


def ecosystem_summary(_request):
    notes = Note.objects.all()
    public_notes = notes.public()
    latest_notes = public_notes.order_by("-created_at")[:3]
    return JsonResponse(
        {
            "service": "knowledge_base",
            "status": "ok",
            "generated_at": timezone.now().isoformat(),
            "metrics": [
                {"label": "Public notes", "value": public_notes.count()},
                {"label": "Total notes", "value": notes.count()},
                {"label": "Tags", "value": Tag.objects.count()},
                {"label": "Favorites", "value": Favorite.objects.count()},
                {"label": "Comments", "value": Comment.objects.active().count()},
            ],
            "recent_items": [
                {
                    "label": note.title,
                    "detail": f"{note.view_count} views",
                    "url": reverse("notes:detail", kwargs={"slug": note.slug}),
                }
                for note in latest_notes
            ],
            "links": [
                {"label": "Notes", "url": reverse("notes:list")},
                {"label": "Favorites", "url": reverse("favorites:list")},
            ],
        }
    )
