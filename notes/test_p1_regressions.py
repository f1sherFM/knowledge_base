import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework.test import APIClient

from api.serializers import NoteListSerializer
from comments.models import Comment
from notes.models import Note
from tags.models import Tag

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("title", ["Русская заметка", "Existing ASCII title"])
def test_generated_slug_works_across_html_api_and_summary(client, user_factory, title):
    author = user_factory()
    client.force_login(author)
    response = client.post(
        "/notes/create/",
        dict(title=title, content="Body", is_public="on", tags_input="Работа, python"),
    )
    assert response.status_code == 302
    note = Note.objects.get(title=title)
    assert response.url == note.get_absolute_url()
    assert client.get(response.url).status_code == 200
    assert client.get("/").status_code == 200
    assert client.get("/notes/").status_code == 200
    api = APIClient()
    tag = note.tags.get(name="работа")
    assert client.get(reverse("tags:detail", args=[tag.slug])).status_code == 200
    assert api.get(reverse("api_note_detail", args=[note.slug])).status_code == 200
    assert api.get(reverse("api_tag_notes", args=[tag.slug])).status_code == 200
    assert client.get("/ecosystem/summary/").json()["recent_items"][0]["url"] == response.url
    assert client.post(reverse("votes:vote", args=[note.slug]), {"value": 1}).status_code == 302
    assert client.post(reverse("favorites:add", args=[note.slug])).status_code == 302
    assert client.get(reverse("notes:edit", args=[note.slug])).status_code == 200
    assert client.get(reverse("notes:delete", args=[note.slug])).status_code == 200


def test_duplicate_unicode_titles_keep_distinct_slugs(user_factory, note_factory):
    author = user_factory()
    first = note_factory(author=author, title="Данные")
    second = note_factory(author=author, title="Данные")
    assert first.slug == "данные"
    assert second.slug == "данные-2"
    assert first.get_absolute_url() != second.get_absolute_url()


@pytest.mark.parametrize("is_api", [False, True])
def test_bad_tags_create_changes_nothing(client, user_factory, is_api):
    user = user_factory()
    client.force_login(user)
    api = APIClient(raise_request_exception=False)
    api.force_authenticate(user)
    client.raise_request_exception = False
    data = {"title": "New note", "content": "Content", "is_public": True}
    if is_api:
        response = api.post(
            "/api/notes/", {**data, "tag_names": ["valid", "x" * 101]}, format="json"
        )
        assert response.status_code == 400
    else:
        response = client.post("/notes/create/", {**data, "tags_input": "valid, " + "x" * 101})
        assert response.status_code == 200
        assert response.context["form"].has_error("tags_input")
    assert not Note.objects.exists()
    assert not Tag.objects.exists()


@pytest.mark.parametrize("is_api", [False, True])
def test_invalid_tag_edit_preserves_everything(client, user_factory, note_factory, is_api):
    user = user_factory()
    note = note_factory(author=user, tags=["original"])
    client.force_login(user)
    api = APIClient(raise_request_exception=False)
    api.force_authenticate(user)
    client.raise_request_exception = False
    data = {"title": "New title", "content": "Changed", "is_public": False}
    if is_api:
        response = api.patch(
            reverse("api_note_detail", args=[note.slug]),
            {**data, "tag_names": ["valid", "x" * 101]},
            format="json",
        )
        assert response.status_code == 400
    else:
        response = client.post(
            reverse("notes:edit", args=[note.slug]),
            {**data, "tags_input": "valid, " + "x" * 101, "revision": note.updated_at.isoformat()},
        )
        assert response.status_code == 200
        assert response.context["form"].has_error("tags_input")
    title, content, updated_at = note.title, note.content, note.updated_at
    note.refresh_from_db()
    assert (note.title, note.content, note.updated_at) == (title, content, updated_at)
    assert note.is_public
    assert list(note.tags.values_list("name", flat=True)) == ["original"]
    assert list(Tag.objects.values_list("name", flat=True)) == ["original"]


@pytest.mark.parametrize("is_api", [False, True])
def test_atomic_rollback_on_write_error(client, user_factory, monkeypatch, is_api):
    user = user_factory()
    client.force_login(user)
    api = APIClient(raise_request_exception=False)
    api.force_authenticate(user)
    client.raise_request_exception = False

    original_save = Tag.save

    def fail_second(instance, *args, **kwargs):
        if instance.name == "second":
            raise ValidationError("Test failure during tag persistence")
        return original_save(instance, *args, **kwargs)

    monkeypatch.setattr(Tag, "save", fail_second)
    if is_api:
        response = api.post(
            "/api/notes/",
            {"title": "Title", "content": "Body", "tag_names": ["first", "second"]},
            format="json",
        )
        assert response.status_code == 400
    else:
        response = client.post(
            "/notes/create/",
            {"title": "Title", "content": "Body", "is_public": "on", "tags_input": "first, second"},
        )
        assert response.status_code == 200
    assert not Note.objects.exists()
    assert not Tag.objects.exists()


@pytest.mark.parametrize("bulk", [False, True])
def test_admin_comment_deletion_preserves_tombstone(client, note_factory, user_factory, bulk):
    author = user_factory()
    note = note_factory(author=author)
    admin = get_user_model().objects.create_superuser(username="fixture-admin", password=None)
    client.force_login(admin)
    target = Comment.objects.create(note=note, author=author, text="Delete me")
    if bulk:
        response = client.post(
            reverse("admin:comments_comment_changelist"),
            {"action": "delete_selected", "_selected_action": str(target.pk), "post": "yes"},
        )
    else:
        response = client.post(
            reverse("admin:comments_comment_delete", args=[target.pk]), {"post": "yes"}
        )
    assert response.status_code == 302
    target.refresh_from_db()
    assert target.is_deleted
    assert target.text == ""
    assert Note.objects.with_metrics().get(pk=note.pk).comments_count == 0
    assert (
        APIClient()
        .get(reverse("api_note_comments", args=[note.slug]))
        .data["results"][0]["is_deleted"]
    )


def test_disjoint_patches_and_view_increment_are_not_lost(
    client, user_factory, note_factory, monkeypatch
):
    user = user_factory()
    note = note_factory(author=user)
    api = APIClient()
    api.force_authenticate(user)
    url = reverse("api_note_detail", args=[note.slug])
    original_update = NoteListSerializer.update
    interleaved = False

    def update(serializer, instance, data):
        nonlocal interleaved
        if not interleaved:
            interleaved = True
            response = api.patch(url, {"title": "Other tab"}, format="json")
            assert response.status_code == 200
            assert client.get(note.get_absolute_url()).status_code == 200
        return original_update(serializer, instance, data)

    monkeypatch.setattr(NoteListSerializer, "update", update)
    assert api.patch(url, {"content": "Changed body"}, format="json").status_code == 200
    note.refresh_from_db()
    assert note.title == "Other tab"
    assert note.content == "Changed body"
    assert note.view_count == 1


def test_stale_html_post_does_not_overwrite_newer_edit(client, user_factory, note_factory):
    user = user_factory()
    note = note_factory(author=user, tags=["initial"])
    client.force_login(user)
    url = reverse("notes:edit", args=[note.slug])
    revision = note.updated_at.isoformat()
    api = APIClient()
    api.force_authenticate(user)
    assert (
        api.patch(
            reverse("api_note_detail", args=[note.slug]), {"title": "Other tab"}, format="json"
        ).status_code
        == 200
    )
    response = client.post(
        url,
        {
            "title": "Outdated title",
            "content": "Stale edit",
            "revision": revision,
            "is_public": "on",
            "tags_input": "different",
        },
    )
    assert response.status_code == 200
    assert response.context["form"].non_field_errors()
    note.refresh_from_db()
    assert note.title == "Other tab"
    assert list(note.tags.values_list("name", flat=True)) == ["initial"]


def test_normal_html_edit_preserves_view_count(client, user_factory, note_factory):
    user = user_factory()
    note = note_factory(author=user, tags=["old"])
    client.force_login(user)
    url = reverse("notes:edit", args=[note.slug])
    response = client.get(url)
    assert response.status_code == 200
    revision = response.context["form"]["revision"].value()
    assert client.get(note.get_absolute_url()).status_code == 200
    assert (
        client.post(
            url,
            {
                "title": "Edit",
                "content": "New content",
                "revision": revision,
                "is_public": "on",
                "tags_input": "new",
            },
        ).status_code
        == 302
    )
    note.refresh_from_db()
    assert note.title == "Edit"
    assert note.view_count == 1
    assert list(note.tags.values_list("name", flat=True)) == ["new"]


def test_maximum_tag_length_and_normalization(client, user_factory):
    api = APIClient()
    api.force_authenticate(user_factory())
    valid = "x" * 100
    response = api.post(
        "/api/notes/",
        {"title": "Maximum", "content": "Body", "tag_names": [valid, "  Work  ", "work"]},
        format="json",
    )
    assert response.status_code == 201
    assert list(Tag.objects.values_list("name", flat=True)) == ["work", valid]
