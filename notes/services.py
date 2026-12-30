from django.utils import timezone

from notes.models import Note


class NoteEditConflict(Exception):
    """The note no longer matches the state required for this edit."""


def update_note_fields(note, fields, *, author, revision=None):
    """Target only fields belonging to the edit; never write a stale counter.

    The caller wraps this update and any tag replacement in one transaction.
    HTML supplies its rendered revision because it submits an entire form.
    API PATCH writes only submitted fields (disjoint edits are independent).
    """
    queryset = Note.objects.filter(pk=note.pk, author=author)
    if revision is not None:
        queryset = queryset.filter(updated_at=revision)

    # Updating the parent also serializes note/tag writes on row-locking
    # databases before changing the many-to-many relation.
    if not queryset.update(**fields, updated_at=timezone.now()):
        raise NoteEditConflict
    note.refresh_from_db()
    return note
