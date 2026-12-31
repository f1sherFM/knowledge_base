from __future__ import annotations

from django.db.models import Prefetch, QuerySet
from django.shortcuts import get_object_or_404


def notes_visible_to(user) -> QuerySet:
    from notes.models import Note

    return Note.objects.visible_to(user).with_metrics().with_related()


def note_detail_queryset(user) -> QuerySet:
    from comments.models import Comment

    return notes_visible_to(user).prefetch_related(
        Prefetch(
            "comments",
            queryset=Comment.objects.select_related("author").order_by("created_at"),
        )
    )


def note_by_slug_for_user(slug: str, user):
    return note_detail_queryset(user).get(slug=slug)


def search_notes_for_user(user, query: str | None = None) -> QuerySet:
    queryset = notes_visible_to(user)
    if query:
        queryset = queryset.search(query)
    return queryset.order_by("-created_at")


def profile_notes_for_viewer(profile_user, viewer, query: str | None = None) -> QuerySet:
    return search_notes_for_user(viewer, query).filter(author=profile_user)


def tag_notes_for_viewer(tag_slug: str, viewer, query: str | None = None):
    from notes.models import Note
    from tags.models import Tag

    # Visibility belongs to the tag, not to this particular search result.
    visible_ids = Note.objects.visible_to(viewer).values("pk")
    tag = get_object_or_404(Tag.objects.filter(notes__in=visible_ids).distinct(), slug=tag_slug)
    return tag, search_notes_for_user(viewer, query).filter(tags=tag).distinct()


def favorite_notes_for_user(user) -> QuerySet:
    from notes.models import Note

    return (
        Note.objects.visible_to(user)
        .with_metrics()
        .with_related()
        .filter(favorited_by__user=user)
        .distinct()
    )
