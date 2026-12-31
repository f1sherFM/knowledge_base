from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django.utils.functional import cached_property
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsAuthorOrReadOnly
from api.serializers import (
    CommentSerializer,
    FavoriteSerializer,
    NoteListSerializer,
    TagSerializer,
    VoteSerializer,
)
from core.selectors import (
    favorite_notes_for_user,
    notes_visible_to,
    search_notes_for_user,
    tag_notes_for_viewer,
)
from favorites.models import Favorite
from favorites.services import add_to_favorites, remove_from_favorites
from notes.models import Note
from tags.models import Tag
from votes.services import apply_vote


class NoteListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = NoteListSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        return search_notes_for_user(self.request.user, self.request.GET.get("q"))


class NoteRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = NoteListSerializer
    permission_classes = (IsAuthorOrReadOnly,)
    lookup_field = "slug"

    def get_queryset(self):
        return notes_visible_to(self.request.user)


class NoteCommentsAPIView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    @cached_property
    def note(self):
        return get_object_or_404(
            Note.objects.visible_to(self.request.user), slug=self.kwargs["slug"]
        )

    def get_queryset(self):
        return self.note.comments.select_related("author")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["note"] = self.note
        return context


class NoteVoteAPIView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, slug):
        note = get_object_or_404(notes_visible_to(request.user), slug=slug)
        serializer = VoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vote = apply_vote(note=note, user=request.user, value=serializer.validated_data["value"])
        return Response({"value": vote.value}, status=status.HTTP_200_OK)


class NoteFavoriteAPIView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, slug):
        note = get_object_or_404(notes_visible_to(request.user), slug=slug)
        favorite, created = add_to_favorites(note=note, user=request.user)
        favorite.note = note  # Use the same annotated note for both outcomes.
        return Response(
            FavoriteSerializer(favorite).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, slug):
        note = get_object_or_404(notes_visible_to(request.user), slug=slug)
        remove_from_favorites(note=note, user=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FavoriteListAPIView(generics.ListAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        note_queryset = favorite_notes_for_user(self.request.user)
        note_ids = note_queryset.values_list("id", flat=True)
        return Favorite.objects.filter(
            user=self.request.user, note_id__in=note_ids
        ).prefetch_related(Prefetch("note", queryset=note_queryset))


class TagListAPIView(generics.ListAPIView):
    serializer_class = TagSerializer

    def get_queryset(self):
        visible_note_ids = notes_visible_to(self.request.user).values_list("id", flat=True)
        return Tag.objects.filter(notes__id__in=visible_note_ids).distinct()


class TagNotesAPIView(generics.ListAPIView):
    serializer_class = NoteListSerializer

    def get_queryset(self):
        _, queryset = tag_notes_for_viewer(
            self.kwargs["slug"], self.request.user, self.request.GET.get("q")
        )
        return queryset
