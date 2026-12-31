from unittest.mock import patch

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from rest_framework.test import APIClient

from comments.models import Comment
from favorites.models import Favorite
from notes.models import Note
from votes.models import Vote

pytestmark = pytest.mark.django_db


def test_comment_rows_are_only_hydrated_for_requested_page(client, user_factory, note_factory):
    user = user_factory()
    note = note_factory(author=user)
    Comment.objects.bulk_create([Comment(note=note, author=user, text=str(i)) for i in range(43)])
    with (
        patch.object(Comment, "from_db", wraps=Comment.from_db) as hydrated,
        CaptureQueriesContext(connection) as queries,
    ):
        response = client.get(reverse("api_note_comments", args=[note.slug]), {"page_size": 2})
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 43 and len(data["results"]) == hydrated.call_count == 2
    assert sum('FROM "notes_note"' in record["sql"] for record in queries) == 1
    with patch.object(Comment, "from_db", wraps=Comment.from_db) as hydrated:
        assert (
            client.get(reverse("api_note_detail", args=[note.slug])).json()["comments_count"] == 43
        )
    hydrated.assert_not_called()


def test_public_to_private_is_immediately_visible_across_pages(client, note_factory, user_factory):
    user = user_factory()
    note = note_factory(author=user, title="Formerly public", tags=["only-tag"])
    urls = ["/", "/notes/", note.get_absolute_url(), "/tags/only-tag/", "/api/notes/"]
    for url in urls:
        assert b"Formerly public" in client.get(url).content
    Note.objects.filter(pk=note.pk).update(is_public=False)
    for url in urls:
        assert b"Formerly public" not in client.get(url).content
    assert client.get(note.get_absolute_url()).status_code == 404
    assert client.get("/tags/only-tag/").status_code == 404
    client.force_login(user)
    assert b"Formerly public" in client.get("/notes/", {"q": "Formerly"}).content


def test_note_create_and_favorite_schema_matches_retrieval(user_factory):
    api = APIClient()
    api.force_authenticate(user_factory())
    create = api.post("/api/notes/", {"title": "Schema", "content": "Body"}, format="json")
    assert create.status_code == 201
    url = reverse("api_note_detail", args=[create.data["slug"]])
    assert create.data == api.get(url).data
    assert create.data["comments_count"] == create.data["vote_score"] == 0
    api.post(url + "comments/", {"text": "Hi"})
    api.post(url + "vote/", {"value": -1})
    fresh = api.get(url).data
    assert fresh["comments_count"] == 1 and fresh["vote_score"] == -1
    first, repeat = api.post(url + "favorite/"), api.post(url + "favorite/")
    assert [first.status_code, repeat.status_code] == [201, 200]
    assert Favorite.objects.count() == 1
    assert first.data == repeat.data
    assert repeat.data["note"] == fresh


def test_invalid_html_votes_leave_previous_vote_intact(client, note_factory, user_factory):
    user = user_factory()
    note = note_factory(author=user)
    client.force_login(user)
    url = reverse("votes:vote", args=[note.slug])
    for valid in ["1", "-1"]:
        assert client.post(url, {"value": valid}).status_code == 302
        assert Vote.objects.get().value == int(valid)
        for payload in [{}, {"value": ""}, {"value": "??"}, {"value": "0"}]:
            response = client.post(url, payload, follow=True)
            assert response.status_code == 200
            assert "Некорректное значение голоса." in response.content.decode()
            assert Vote.objects.get().value == int(valid)


def test_refreshed_jwt_can_access_authenticated_endpoint(user_factory):
    user_factory(username="jwt", password="case-test")
    api = APIClient()
    tokens = api.post(
        "/api/auth/token/", {"username": "jwt", "password": "case-test"}, format="json"
    )
    assert tokens.status_code == 200
    refresh = api.post(
        "/api/auth/token/refresh/", {"refresh": tokens.data["refresh"]}, format="json"
    )
    assert refresh.status_code == 200
    api.credentials(HTTP_AUTHORIZATION="Bearer " + refresh.data["access"])
    assert api.get("/api/favorites/").status_code == 200
