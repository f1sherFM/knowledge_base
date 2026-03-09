from django.contrib.auth import get_user_model
from rest_framework import serializers

from comments.models import Comment
from core.services import sync_note_tags
from favorites.models import Favorite
from notes.models import Note
from tags.models import Tag
from votes.models import Vote

User = get_user_model()


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("name", "slug")


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username")


class NoteListSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)
    vote_score = serializers.IntegerField(read_only=True)
    tag_names = serializers.ListField(
        child=serializers.CharField(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Note
        fields = (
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
            "tag_names",
        )
        read_only_fields = ("slug", "author", "created_at", "updated_at", "view_count")

    def create(self, validated_data):
        tag_names = validated_data.pop("tag_names", [])
        note = Note.objects.create(author=self.context["request"].user, **validated_data)
        sync_note_tags(note, tag_names)
        return note

    def update(self, instance, validated_data):
        tag_names = validated_data.pop("tag_names", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if tag_names is not None:
            sync_note_tags(instance, tag_names)
        return instance


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    display_text = serializers.CharField(read_only=True)

    class Meta:
        model = Comment
        fields = (
            "id",
            "author",
            "text",
            "display_text",
            "is_deleted",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("is_deleted", "created_at", "updated_at")

    def create(self, validated_data):
        return Comment.objects.create(
            note=self.context["note"],
            author=self.context["request"].user,
            **validated_data,
        )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["text"] = instance.display_text
        return data


class VoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vote
        fields = ("value",)


class FavoriteSerializer(serializers.ModelSerializer):
    note = NoteListSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ("id", "note", "created_at")
