import pytest
from rest_framework.test import APIClient

from comments.models import Comment
from favorites.models import Favorite
from votes.models import Vote


@pytest.mark.django_db
def test_jwt_auth_returns_tokens(user_factory):
    user_factory(username="api-user", password="StrongPass123!")
    client = APIClient()

    response = client.post(
        "/api/auth/token/",
        {"username": "api-user", "password": "StrongPass123!"},
        format="json",
    )

    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


@pytest.mark.django_db
def test_api_note_list_respects_privacy(user_factory, note_factory):
    author = user_factory(username="author")
    outsider = user_factory(username="outsider", password="StrongPass123!")
    public_note = note_factory(author=author, title="Public")
    private_note = note_factory(author=author, title="Private", is_public=False)
    client = APIClient()

    response = client.get("/api/notes/")
    assert response.status_code == 200
    results = response.data["results"]
    assert any(item["slug"] == public_note.slug for item in results)
    assert all(item["slug"] != private_note.slug for item in results)

    client.force_authenticate(outsider)
    response = client.get(f"/api/notes/{private_note.slug}/")
    assert response.status_code == 404


@pytest.mark.django_db
def test_api_note_create_requires_authentication():
    client = APIClient()
    response = client.post("/api/notes/", {"title": "API", "content": "Body"}, format="json")
    assert response.status_code == 401


@pytest.mark.django_db
def test_api_author_can_update_own_note_only(user_factory, note_factory):
    author = user_factory(username="author")
    outsider = user_factory(username="outsider")
    note = note_factory(author=author)
    client = APIClient()

    client.force_authenticate(outsider)
    response = client.patch(f"/api/notes/{note.slug}/", {"title": "Hack"}, format="json")
    assert response.status_code == 403

    client.force_authenticate(author)
    response = client.patch(f"/api/notes/{note.slug}/", {"title": "Updated"}, format="json")
    assert response.status_code == 200
    assert response.data["title"] == "Updated"


@pytest.mark.django_db
def test_api_comments_vote_favorite_and_tags(user_factory, note_factory):
    author = user_factory(username="author")
    user = user_factory(username="reader")
    note = note_factory(author=author, title="Tagged", tags=["django", "api"])
    client = APIClient()
    client.force_authenticate(user)

    comment_response = client.post(
        f"/api/notes/{note.slug}/comments/",
        {"text": "Полезно"},
        format="json",
    )
    vote_response = client.post(
        f"/api/notes/{note.slug}/vote/",
        {"value": 1},
        format="json",
    )
    vote_update_response = client.post(
        f"/api/notes/{note.slug}/vote/",
        {"value": -1},
        format="json",
    )
    favorite_response = client.post(f"/api/notes/{note.slug}/favorite/")
    favorites_list_response = client.get("/api/favorites/")
    tags_response = client.get("/api/tags/")
    tag_notes_response = client.get("/api/tags/django/notes/")

    assert comment_response.status_code == 201
    assert Comment.objects.count() == 1
    assert vote_response.status_code == 200
    assert vote_update_response.status_code == 200
    assert Vote.objects.count() == 1
    assert Vote.objects.get().value == -1
    assert favorite_response.status_code == 201
    assert Favorite.objects.count() == 1
    assert favorites_list_response.status_code == 200
    assert len(favorites_list_response.data["results"]) == 1
    assert tags_response.status_code == 200
    assert any(tag["slug"] == "django" for tag in tags_response.data["results"])
    assert tag_notes_response.status_code == 200
    assert any(item["slug"] == note.slug for item in tag_notes_response.data["results"])

    delete_response = client.delete(f"/api/notes/{note.slug}/favorite/")
    assert delete_response.status_code == 204
    assert Favorite.objects.count() == 0


@pytest.mark.django_db
def test_hidden_tag_returns_404_api(user_factory, note_factory):
    author = user_factory(username="author")
    outsider = user_factory(username="outsider")
    note = note_factory(author=author, is_public=False, tags=["secret-tag"])
    client = APIClient()
    client.force_authenticate(outsider)

    response = client.get(f"/api/tags/{note.tags.get().slug}/notes/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_jwt_bearer_preserves_note_contract_and_visibility(user_factory, note_factory):
    owner = user_factory(username="schema-owner")
    outsider = user_factory(username="schema-outsider")
    public = note_factory(author=owner, title="Public reference")
    private = note_factory(author=owner, title="Private draft", is_public=False)
    api = APIClient()

    tokens = api.post(
        "/api/auth/token/",
        {"username": owner.username, "password": "StrongPass123!"},
        format="json",
    )
    assert tokens.status_code == 200 and set(tokens.data) == {"access", "refresh"}
    refresh = api.post(
        "/api/auth/token/refresh/", {"refresh": tokens.data["refresh"]}, format="json"
    )
    assert refresh.status_code == 200 and set(refresh.data) == {"access"}
    api.credentials(HTTP_AUTHORIZATION="Bearer " + refresh.data["access"])
    notes = api.get("/api/notes/").json()
    assert set(notes) == {"count", "next", "previous", "results"}
    assert {row["slug"] for row in notes["results"]} == {public.slug, private.slug}
    expected_fields = {
        "id",
        "title",
        "slug",
        "content",
        "author",
        "is_public",
        "created_at",
        "updated_at",
        "view_count",
        "comments_count",
        "vote_score",
        "tags",
    }
    detail = api.get(f"/api/notes/{private.slug}/").json()
    assert set(detail) == expected_fields
    assert detail["is_public"] is False and detail["author"]["id"] == owner.pk

    api.credentials()
    outsider_tokens = api.post(
        "/api/auth/token/",
        {"username": outsider.username, "password": "StrongPass123!"},
        format="json",
    )
    assert outsider_tokens.status_code == 200
    api.credentials(HTTP_AUTHORIZATION="Bearer " + outsider_tokens.data["access"])
    assert api.get(f"/api/notes/{private.slug}/").status_code == 404
    assert {row["slug"] for row in api.get("/api/notes/").json()["results"]} == {public.slug}
    assert (
        api.patch(f"/api/notes/{public.slug}/", {"title": "Denied"}, format="json").status_code
        == 403
    )
