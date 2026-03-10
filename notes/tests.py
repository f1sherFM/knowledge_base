import pytest
from django.core.exceptions import ValidationError

from comments.models import Comment
from notes.models import Note
from tags.models import Tag
from votes.models import Vote


@pytest.mark.django_db
def test_note_creation_from_html(client, user_factory):
    user = user_factory(username="author")
    client.force_login(user)

    response = client.post(
        "/notes/create/",
        {
            "title": "Django Signals",
            "content": "Как работают post_save сигналы",
            "is_public": "on",
            "tags_input": "django, signals",
        },
    )

    assert response.status_code == 302
    note = Note.objects.get(title="Django Signals")
    assert note.author == user
    assert note.slug == "django-signals"
    assert list(note.tags.values_list("name", flat=True)) == ["django", "signals"]


@pytest.mark.django_db
def test_slug_generation_is_unique(user_factory, note_factory):
    user = user_factory()
    first = note_factory(author=user, title="Python Tips")
    second = note_factory(author=user, title="Python Tips")

    assert first.slug == "python-tips"
    assert second.slug == "python-tips-2"


@pytest.mark.django_db
def test_tag_name_is_case_insensitively_unique():
    Tag.objects.create(name="Python")
    duplicate = Tag(name="python")

    with pytest.raises(ValidationError):
        duplicate.save()


@pytest.mark.django_db
def test_private_note_visible_only_to_author(client, user_factory, note_factory):
    author = user_factory(username="author")
    outsider = user_factory(username="outsider")
    private_note = note_factory(author=author, is_public=False)

    assert client.get(private_note.get_absolute_url()).status_code == 404

    client.force_login(outsider)
    assert client.get(private_note.get_absolute_url()).status_code == 404

    client.force_login(author)
    assert client.get(private_note.get_absolute_url()).status_code == 200


@pytest.mark.django_db
def test_other_user_cannot_edit_foreign_note(client, user_factory, note_factory):
    author = user_factory(username="author")
    outsider = user_factory(username="outsider")
    note = note_factory(author=author)
    client.force_login(outsider)

    response = client.get(f"/notes/{note.slug}/edit/")

    assert response.status_code == 302
    note.refresh_from_db()
    assert note.author == author


@pytest.mark.django_db
def test_search_works_by_title_content_and_tags_without_duplicates(
    client, user_factory, note_factory
):
    author = user_factory()
    target = note_factory(
        author=author,
        title="Django ORM",
        content="select_related и prefetch_related",
        tags=["django", "django orm"],
    )
    note_factory(author=author, title="Flask", content="microframework", tags=["python"])

    response = client.get("/notes/", {"q": "django"})

    notes = list(response.context["notes"])
    assert target in notes
    assert notes.count(target) == 1


@pytest.mark.django_db
def test_notes_list_is_paginated(client, user_factory, note_factory):
    author = user_factory()
    for index in range(11):
        note_factory(author=author, title=f"Note {index}")

    response = client.get("/notes/", {"page": 2})

    assert response.status_code == 200
    assert response.context["page_obj"].number == 2
    assert len(response.context["notes"]) == 1


@pytest.mark.django_db
def test_view_count_increments_on_detail_open(client, user_factory, note_factory):
    author = user_factory()
    note = note_factory(author=author, title="Viewed note")

    client.get(note.get_absolute_url())
    note.refresh_from_db()

    assert note.view_count == 1


@pytest.mark.django_db
def test_vote_score_with_comments_and_votes(user_factory, note_factory):
    author = user_factory(username="author")
    commenter = user_factory(username="commenter")
    voter = user_factory(username="voter")
    note = note_factory(author=author)

    Comment.objects.create(note=note, author=commenter, text="First")
    Comment.objects.create(note=note, author=commenter, text="Second")
    Vote.objects.create(note=note, user=voter, value=1)

    annotated_note = Note.objects.with_metrics().get(pk=note.pk)

    assert annotated_note.comments_count == 2
    assert annotated_note.vote_score == 1


@pytest.mark.django_db
def test_hidden_tag_returns_404_html(client, user_factory, note_factory):
    author = user_factory(username="author")
    outsider = user_factory(username="outsider")
    note = note_factory(author=author, is_public=False, tags=["secret-tag"])

    client.force_login(outsider)
    response = client.get(f"/tags/{note.tags.get().slug}/")

    assert response.status_code == 404
