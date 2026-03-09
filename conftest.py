import pytest
from django.contrib.auth import get_user_model

from core.services import sync_note_tags
from notes.models import Note

User = get_user_model()


@pytest.fixture
def user_factory(db):
    def factory(**kwargs):
        defaults = {
            "username": f"user_{User.objects.count() + 1}",
        }
        password = kwargs.pop("password", "StrongPass123!")
        defaults.update(kwargs)
        return User.objects.create_user(password=password, **defaults)

    return factory


@pytest.fixture
def note_factory(db):
    def factory(author, tags=None, **kwargs):
        defaults = {
            "title": f"Note {Note.objects.count() + 1}",
            "content": "Test content",
            "is_public": True,
        }
        defaults.update(kwargs)
        note = Note.objects.create(author=author, **defaults)
        if tags is not None:
            sync_note_tags(note, tags)
        return note

    return factory
