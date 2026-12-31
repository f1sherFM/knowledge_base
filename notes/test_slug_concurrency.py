from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import IntegrityError, connections
from django.db.models.signals import pre_save
from rest_framework.test import APIClient

from notes.models import Note


@pytest.mark.django_db(transaction=True)
def test_overlapping_same_title_creates_both_retain_content(user_factory):
    user = user_factory()
    ready = Barrier(2)

    def sync_first_candidates(sender, instance, **kwargs):
        if instance.slug == "shared":
            ready.wait(timeout=10)

    def submit(content):
        try:
            api = APIClient()
            api.force_authenticate(user)
            result = api.post("/api/notes/", {"title": "Shared", "content": content}, format="json")
            assert result.status_code == 201, result.data
            return result.data
        finally:
            connections.close_all()

    pre_save.connect(sync_first_candidates, sender=Note)
    try:
        with ThreadPoolExecutor(2) as pool:
            rows = list(pool.map(submit, ["Left", "Right"]))
    finally:
        pre_save.disconnect(sync_first_candidates, sender=Note)
    assert {row["slug"] for row in rows} == {"shared", "shared-2"}
    for row, expected in zip(rows, ["Left", "Right"], strict=True):
        response = APIClient().get(f"/api/notes/{row['slug']}/")
        assert response.status_code == 200
        assert response.data["content"] == expected


@pytest.mark.django_db
def test_repeated_conflicts_are_bounded_and_do_not_create_rows(user_factory, note_factory):
    user = user_factory()
    original = note_factory(author=user, title="Busy")
    api = APIClient()
    api.force_authenticate(user)
    with patch("notes.models.generate_unique_slug", return_value=original.slug) as allocate:
        result = api.post("/api/notes/", {"title": "Busy", "content": "New"}, format="json")
    assert result.status_code == 409
    assert allocate.call_count == 4
    assert list(Note.objects.values_list("pk", flat=True)) == [original.pk]


@pytest.mark.django_db
def test_unrelated_integrity_errors_are_not_retried():
    with patch("notes.models.generate_unique_slug") as allocate, pytest.raises(IntegrityError):
        Note.objects.create(title="Missing required author", content="Body")
    allocate.assert_not_called()
