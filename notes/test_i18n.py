"""User-facing bilingual pages, locale persistence and API isolation."""

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from comments.models import Comment
from notes.models import Note

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "language,heading,create,search,form_title,signup",
    [
        ("en", "Knowledge Base", "+ Create note", "Search notes", "Title", "Create an account"),
        (
            "ru",
            "База знаний",
            "+ Создать заметку",
            "Поиск по заметкам",
            "Заголовок",
            "Создайте аккаунт",
        ),
    ],
)
def test_localized_public_and_owner_routes(
    client, user_factory, note_factory, language, heading, create, search, form_title, signup
):
    user = user_factory()
    other = user_factory()
    note = note_factory(author=user, title="C++ and Пример", tags=["django", "данные"])
    secret = note_factory(author=other, title="Hidden secret", is_public=False)
    guest = client.get("/", {"lang": language})
    assert guest.status_code == 200
    assert guest.headers["Content-Language"] == language
    assert f'<html lang="{language}">'.encode() in guest.content
    assert heading.encode() in guest.content
    assert search.encode() in guest.content
    assert secret.title.encode() not in guest.content
    assert "Cookie" in guest.headers["Vary"]
    selection = guest.cookies[settings.LANGUAGE_COOKIE_NAME]
    assert selection.value == language and selection["httponly"]
    for app in guest.context["ecosystem_localized_apps"]:
        assert parse_qs(urlsplit(app["url"]).query)["lang"] == [language]
    assert signup.encode() in client.get("/accounts/signup/").content
    client.force_login(user)
    for route in ["/", "/notes/", "/favorites/", f"/profile/{user.username}/", "/tags/django/"]:
        response = client.get(route)
        assert response.status_code == 200
        assert response.headers["Content-Language"] == language
        assert secret.title.encode() not in response.content
    owner = client.get("/")
    assert create.encode() in owner.content and note.title.encode() in owner.content
    editor = client.get("/notes/create/")
    assert form_title.encode() in editor.content
    assert editor.context["form"]["is_public"].value() is False
    invalid = client.post("/notes/create/", {"title": "", "content": "", "tags_input": "a" * 101})
    validation = {
        "en": "Tag names must not exceed 100 characters.",
        "ru": "Название тега должно содержать не более 100 символов.",
    }[language]
    assert validation.encode() in invalid.content
    detail = client.get(note.get_absolute_url())
    assert note.title.encode() in detail.content
    assert secret.title.encode() not in detail.content
    assert client.get(secret.get_absolute_url()).status_code == 404
    assert (
        client.post(
            "/notes/create/", {"title": "Language test", "content": "Cyrillic данные"}
        ).status_code
        == 302
    )
    new = Note.objects.get(title="Language test")
    assert not new.is_public
    flash = {"en": "Note created.", "ru": "Заметка создана."}[language]
    assert flash.encode() in client.get(new.get_absolute_url()).content


def test_language_switch_is_csrf_protected_safe_and_preserves_filters():
    client = Client(enforce_csrf_checks=True)
    response = client.get("/notes/", {"q": "тест & data", "scope": "public", "lang": "ru"})
    assert response.headers["Content-Language"] == "ru"
    url = reverse("nande-set-language")
    assert client.get(url).status_code == 405
    assert client.post(url, {"language": "en"}).status_code == 403
    csrf = client.cookies[settings.CSRF_COOKIE_NAME].value

    def select(language, next_):
        return client.post(
            url, {"language": language, "next": next_, "csrfmiddlewaretoken": csrf}, follow=False
        )

    selected = select("en", "/notes/?q=%D1%82%D0%B5%D1%81%D1%82&scope=public&lang=ru#top")
    assert selected.status_code == 302
    parts = urlsplit(selected.url)
    assert parts.path == "/notes/" and parts.fragment == "top"
    assert parse_qs(parts.query) == {"q": ["тест"], "scope": ["public"]}
    assert client.get(selected.url).headers["Content-Language"] == "en"
    assert select("ru", "//evil.example/notes/").url == "/"
    assert select("en", "https://evil.example/notes/").url == "/"
    assert select("de", "/").status_code == 400
    # Invalid/multiple query controls must not override the persisted language.
    assert client.get("/?lang=ru&lang=en").headers["Content-Language"] == "en"
    assert client.get("/?lang=fr").headers["Content-Language"] == "en"


def test_browser_language_negotiation_and_api_contract(client, user_factory, note_factory):
    assert (
        client.get("/", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.8").headers["Content-Language"] == "en"
    )
    assert client.get("/", HTTP_ACCEPT_LANGUAGE="ru-RU").headers["Content-Language"] == "ru"
    user = user_factory()
    note = note_factory(author=user)
    comment = Comment.objects.create(note=note, author=user, text="Deleted content")
    comment.soft_delete()
    client.get("/?lang=en")
    detail = client.get(note.get_absolute_url())
    assert b"Comment deleted." in detail.content and b"Deleted content" not in detail.content
    assert (
        "Комментарий удален.".encode() in client.get(note.get_absolute_url() + "?lang=ru").content
    )
    summary = client.get("/ecosystem/summary/?lang=en")
    assert summary.json()["service"] == "knowledge_base"
    assert {"label": "Public notes", "value": 1} in summary.json()["metrics"]
    assert settings.LANGUAGE_COOKIE_NAME not in summary.cookies
    api = APIClient()
    api.force_authenticate(user)
    response = api.post(
        "/api/notes/?lang=en", {"title": "API note", "content": "Body"}, format="json"
    )
    assert response.status_code == 201 and response.json()["is_public"] is True
    assert settings.LANGUAGE_COOKIE_NAME not in response.cookies
    assert comment.display_text == "Комментарий удален."


def test_compiled_russian_catalog_complete():
    from gettext import GNUTranslations

    with (Path(settings.BASE_DIR) / "locale/ru/LC_MESSAGES/django.mo").open("rb") as stream:
        catalog = GNUTranslations(stream)
    # Proper Russian inflection rather than a concatenated suffix.
    assert catalog.ngettext("%(count)s comment", "%(count)s comments", 1) == "%(count)s комментарий"
    assert catalog.ngettext("%(count)s comment", "%(count)s comments", 2) == "%(count)s комментария"
    assert (
        catalog.ngettext("%(count)s comment", "%(count)s comments", 5) == "%(count)s комментариев"
    )
    assert (
        catalog.ngettext("%(count)s comment", "%(count)s comments", 21) == "%(count)s комментарий"
    )
    assert catalog.gettext("Knowledge Base") == "База знаний"
    po = (Path(settings.BASE_DIR) / "locale/ru/LC_MESSAGES/django.po").read_text()
    assert "#, fuzzy" not in po


def test_custom_admin_form_and_column_labels_follow_locale(client, user_factory, note_factory):
    user = user_factory(is_staff=True, is_superuser=True)
    note = note_factory(author=user)
    client.force_login(user)
    for language, title, content in [
        ("en", "Title", "Content"),
        ("ru", "Заголовок", "Содержимое"),
    ]:
        response = client.get(
            reverse("admin:notes_note_change", args=[note.pk]), {"lang": language}
        )
        assert response.status_code == 200
        form = response.context["adminform"].form
        assert str(form["title"].label) == title
        assert str(form["content"].label) == content
        listing = client.get(reverse("admin:notes_note_changelist"))
        assert listing.status_code == 200
        assert title.encode() in listing.content
