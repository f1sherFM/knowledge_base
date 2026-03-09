import pytest

from favorites.models import Favorite


@pytest.mark.django_db
def test_add_and_remove_favorite(client, user_factory, note_factory):
    author = user_factory(username="author")
    user = user_factory(username="user")
    note = note_factory(author=author)
    client.force_login(user)

    client.post(f"/favorites/{note.slug}/add/")
    client.post(f"/favorites/{note.slug}/add/")

    assert Favorite.objects.count() == 1

    client.post(f"/favorites/{note.slug}/remove/")
    assert Favorite.objects.count() == 0


@pytest.mark.django_db
def test_favorites_page_requires_login(client):
    response = client.get("/favorites/")
    assert response.status_code == 302
