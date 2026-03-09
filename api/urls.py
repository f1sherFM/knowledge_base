from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from api.views import (
    FavoriteListAPIView,
    NoteCommentsAPIView,
    NoteFavoriteAPIView,
    NoteListCreateAPIView,
    NoteRetrieveUpdateDestroyAPIView,
    NoteVoteAPIView,
    TagListAPIView,
    TagNotesAPIView,
)

urlpatterns = [
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("notes/", NoteListCreateAPIView.as_view(), name="api_notes"),
    path("notes/<slug:slug>/", NoteRetrieveUpdateDestroyAPIView.as_view(), name="api_note_detail"),
    path("notes/<slug:slug>/comments/", NoteCommentsAPIView.as_view(), name="api_note_comments"),
    path("notes/<slug:slug>/vote/", NoteVoteAPIView.as_view(), name="api_note_vote"),
    path("notes/<slug:slug>/favorite/", NoteFavoriteAPIView.as_view(), name="api_note_favorite"),
    path("favorites/", FavoriteListAPIView.as_view(), name="api_favorites"),
    path("tags/", TagListAPIView.as_view(), name="api_tags"),
    path("tags/<slug:slug>/notes/", TagNotesAPIView.as_view(), name="api_tag_notes"),
]
