import pytest

from comments.models import Comment
from votes.models import Vote


@pytest.mark.django_db
def test_only_authenticated_user_can_comment(client, user_factory, note_factory):
    author = user_factory(username="author")
    note = note_factory(author=author)

    response = client.post(note.get_absolute_url(), {"text": "Anon comment"})

    assert response.status_code == 302
    assert Comment.objects.count() == 0


@pytest.mark.django_db
def test_comment_soft_delete(client, user_factory, note_factory):
    author = user_factory(username="author")
    commenter = user_factory(username="commenter")
    note = note_factory(author=author)
    comment = Comment.objects.create(note=note, author=commenter, text="Удалить меня")
    client.force_login(commenter)

    response = client.post(f"/comments/{comment.pk}/delete/")

    assert response.status_code == 302
    comment.refresh_from_db()
    assert comment.is_deleted is True
    assert comment.text == ""


@pytest.mark.django_db
def test_comment_edit_is_forbidden_for_foreign_user(client, user_factory, note_factory):
    author = user_factory(username="author")
    commenter = user_factory(username="commenter")
    outsider = user_factory(username="outsider")
    note = note_factory(author=author)
    comment = Comment.objects.create(note=note, author=commenter, text="text")
    client.force_login(outsider)

    response = client.get(f"/comments/{comment.pk}/edit/")

    assert response.status_code == 302


@pytest.mark.django_db
def test_vote_is_updated_instead_of_creating_new_record(client, user_factory, note_factory):
    author = user_factory(username="author")
    voter = user_factory(username="voter")
    note = note_factory(author=author)
    client.force_login(voter)

    client.post(f"/votes/{note.slug}/", {"value": 1})
    client.post(f"/votes/{note.slug}/", {"value": 1})
    client.post(f"/votes/{note.slug}/", {"value": -1})

    assert Vote.objects.count() == 1
    vote = Vote.objects.get()
    assert vote.value == -1


@pytest.mark.django_db
def test_invalid_vote_value_is_rejected(client, user_factory, note_factory):
    author = user_factory(username="author")
    voter = user_factory(username="voter")
    note = note_factory(author=author)
    client.force_login(voter)

    response = client.post(f"/votes/{note.slug}/", {"value": 99})

    assert response.status_code == 302
    assert Vote.objects.count() == 0
