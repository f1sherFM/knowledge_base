from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from comments.models import Comment
from favorites.models import Favorite
from notes.models import Note
from notes.test_navigation import Links
from votes.models import Vote

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("endpoint", ["/", "/notes/", "/tags/shared/", "/profile/author/"])
def test_catalog_visibility_filter_does_not_expand_access(
    client, user_factory, note_factory, endpoint
):
    owner = user_factory(username="author")
    visitor = user_factory(username="visitor")
    public = note_factory(author=owner, title="Public", tags=["shared"])
    private = note_factory(author=owner, title="Private secret", tags=["shared"])
    Note.objects.filter(pk=private.pk).update(is_public=False)
    mine = note_factory(author=visitor, title="Own secret", is_public=False, tags=["shared"])
    for scope in ["all", "mine", "private", "invalid"]:
        response = client.get(endpoint, {"scope": scope})
        assert [x.pk for x in response.context["notes"]] == [public.pk]
        assert b"Private secret" not in response.content
    client.force_login(visitor)
    expected = [] if endpoint.startswith("/profile/") else [mine.pk]
    response = client.get(endpoint, {"scope": "private"})
    assert [x.pk for x in response.context["notes"]] == expected
    assert b"Private secret" not in response.content
    response = client.get(endpoint, {"scope": "public"})
    assert [x.pk for x in response.context["notes"]] == [public.pk]


def test_catalog_sort_scope_and_pagination_preserve_query(client, note_factory, user_factory):
    user = user_factory()
    client.force_login(user)
    q = "C++ & data #1"
    notes = [note_factory(author=user, title=f"Result {i}", content=q) for i in range(12)]
    Vote.objects.create(user=user, note=notes[0], value=1)
    params = {"q": q, "scope": "mine", "sort": "top"}
    response = client.get("/notes/", params)
    assert response.context["notes"][0].pk == notes[0].pk
    assert response.context["page_obj"].paginator.count == 12
    href = next(h for h in Links(response).hrefs if h and h.startswith("?"))
    assert parse_qs(urlsplit(href).query) == {**{k: [v] for k, v in params.items()}, "page": ["2"]}
    assert len(client.get("/notes/" + href).context["notes"]) == 2
    assert client.get("/notes/", {"sort": "-password"}).context["catalog"].sort == "recent"


def test_favorites_search_is_bounded_and_excludes_newly_private_notes(
    client, user_factory, note_factory
):
    author, reader = user_factory(), user_factory()
    visible = [note_factory(author=author, content="Find C++") for _ in range(12)]
    hidden = note_factory(author=author, content="Find C++", is_public=False)
    other = note_factory(author=author, content="Unrelated")
    for note in [*visible, hidden, other]:
        Favorite.objects.create(user=reader, note=note)
    client.force_login(reader)
    response = client.get("/favorites/", {"q": "C++"})
    assert response.context["page_obj"].paginator.count == 12
    assert len(response.context["notes"]) == 10
    assert hidden.pk not in {note.pk for note in response.context["notes"]}
    response = client.get("/favorites/", {"q": "C++", "page": 2})
    assert len(response.context["notes"]) == 2


def test_html_new_note_requires_explicit_public_opt_in_but_api_defaults_unchanged(
    client, user_factory
):
    user = user_factory()
    client.force_login(user)
    assert client.get("/notes/create/").context["form"]["is_public"].value() is False
    data = {"title": "Private by default", "content": "sensitive work in progress"}
    assert client.post("/notes/create/", data).status_code == 302
    assert not Note.objects.get(title=data["title"]).is_public
    api = APIClient()
    api.force_authenticate(user)
    response = api.post("/api/notes/", {"title": "API note", "content": "Body"}, format="json")
    assert response.status_code == 201
    assert Note.objects.get(title="API note").is_public


def test_detail_comment_pagination_vote_state_and_escaped_content(
    client, user_factory, note_factory
):
    author = user_factory()
    note = note_factory(author=author, content="<script>alert(1)</script>")
    for i in range(42):
        Comment.objects.create(note=note, author=author, text=f"Comment {i}")
    Vote.objects.create(note=note, user=author, value=-1)
    Favorite.objects.create(note=note, user=author)
    client.force_login(author)
    url = note.get_absolute_url()
    result = client.get(url)
    assert len(result.context["comment_page"].object_list) == 20
    assert result.context["comment_page"].object_list[0].text == "Comment 41"
    assert result.context["viewer_vote"] == -1
    assert result.context["favorite_exists"]
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in result.content
    assert b"<script>alert(1)</script>" not in result.content
    assert len(client.get(url, {"comments_page": 3}).context["comment_page"].object_list) == 2
    assert client.post(url, {"text": "Newest message"}).status_code == 302
    assert b"Newest message" in client.get(url).content


def test_comment_form_does_not_expose_private_note_after_visibility_change(
    client, user_factory, note_factory
):
    owner = user_factory()
    commenter = user_factory()
    staff = user_factory(is_staff=True)
    note = note_factory(author=owner)
    comment = Comment.objects.create(note=note, author=commenter, text="Previously public comment")
    edit = reverse("comments:edit", args=[comment.pk])
    delete = reverse("comments:delete", args=[comment.pk])
    client.force_login(commenter)
    assert client.get(edit).status_code == 200
    Note.objects.filter(pk=note.pk).update(is_public=False)
    for actor in [commenter, staff]:
        client.force_login(actor)
        assert client.get(edit).status_code == 404
        assert client.post(edit, {"text": "Unauthorized change"}).status_code == 404
        assert client.post(delete).status_code == 404
    comment.refresh_from_db()
    assert comment.text == "Previously public comment" and not comment.is_deleted


def test_login_preserves_safe_next_but_refuses_external_redirect(
    client, user_factory, note_factory
):
    user = user_factory()
    note = note_factory(author=user)
    url = reverse("accounts:login")
    response = client.get(url, {"next": note.get_absolute_url()})
    assert f'name="next" value="{note.get_absolute_url()}"'.encode() in response.content
    data = {"username": user.username, "password": "StrongPass123!"}
    assert (
        client.post(url, {**data, "next": note.get_absolute_url()}).url == note.get_absolute_url()
    )
    client.logout()
    assert client.post(url, {**data, "next": "https://evil.example/"}).url == "/"
