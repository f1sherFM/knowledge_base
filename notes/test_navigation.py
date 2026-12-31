from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import pytest
from django.db import connection
from django.urls import reverse
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


class Links(HTMLParser):
    def __init__(self, response):
        super().__init__()
        self.hrefs = []
        self.feed(response.content.decode())

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.append(dict(attrs).get("href"))


def test_create_slug_links_to_note_without_rewriting_old_rows(client, user_factory, note_factory):
    author = user_factory()
    note = note_factory(author=author, title="create", content="Original content")
    assert note.slug == "create"
    href = note.get_absolute_url()
    assert href in Links(client.get("/")).hrefs
    detail = client.get(href)
    assert detail.context["note"].pk == note.pk
    assert b"Original content" in detail.content
    assert APIClient().get("/api/notes/create/").data["id"] == note.pk
    client.force_login(author)
    assert client.get("/notes/create/").context["form"].instance.pk is None


@pytest.mark.parametrize("endpoint", ["/tags/known/", "/api/tags/known/notes/"])
def test_empty_visible_tag_search_vs_private_or_unknown_tag(
    client, user_factory, note_factory, endpoint
):
    author = user_factory()
    note_factory(author=author, tags=["known"])
    note_factory(author=author, tags=["hidden"], is_public=False)
    response = client.get(endpoint, {"q": "absent"})
    assert response.status_code == 200
    if endpoint.startswith("/api"):
        assert response.json()["results"] == []
    else:
        assert list(response.context["notes"]) == []
    for slug in ["hidden", "unknown"]:
        assert client.get(endpoint.replace("known", slug), {"q": "absent"}).status_code == 404


def test_rendered_pagination_roundtrips_exact_query(client, user_factory, note_factory):
    author = user_factory()
    query = "C++ & data #1"
    for i in range(12):
        note_factory(author=author, content=query, title=f"Match {i}")
    note_factory(author=author, content="Unrelated")
    current = client.get("/notes/", {"q": query})
    for page in [2, 1]:
        href = next(h for h in Links(current).hrefs if h and h.startswith("?"))
        assert parse_qs(urlsplit(href).query) == {"page": [str(page)], "q": [query]}
        current = client.get("/notes/" + href)
        assert current.status_code == 200
        assert current.context["page_obj"].number == page
        assert current.context["page_obj"].paginator.count == 12


def test_sqlite_search_is_literal_and_unicode_case_insensitive(client, user_factory, note_factory):
    if connection.vendor != "sqlite":
        pytest.skip("SQLite-specific Unicode LIKE regression; PostgreSQL uses native collation")
    user = user_factory()
    a = note_factory(author=user, slug="a", title="Данные [a]+")
    b = note_factory(author=user, slug="b", title="Match", content="ДАННЫЕ [A]+")
    c = note_factory(author=user, slug="c", title="Tag", tags=["данные [a]+"])
    note_factory(author=user, slug="d", title="Данные aa")  # not a literal match
    note_factory(author=user, slug="e", title="Данные [a]+", is_public=False)
    for query in ["ДаНнЫе [a]+", "ДАННЫЕ [A]+"]:
        expected = {a.pk, b.pk, c.pk}
        assert {obj.pk for obj in client.get("/", {"q": query}).context["notes"]} == expected
        results = client.get(reverse("api_notes"), {"q": query}).json()["results"]
        assert {obj["id"] for obj in results} == expected
