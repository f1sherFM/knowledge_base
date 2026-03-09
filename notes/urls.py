from django.urls import path

from notes.views import (
    HomeView,
    NoteCreateView,
    NoteDeleteView,
    NoteDetailView,
    NoteListView,
    NoteUpdateView,
)

app_name = "notes"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("notes/", NoteListView.as_view(), name="list"),
    path("notes/create/", NoteCreateView.as_view(), name="create"),
    path("notes/<slug:slug>/", NoteDetailView.as_view(), name="detail"),
    path("notes/<slug:slug>/edit/", NoteUpdateView.as_view(), name="edit"),
    path("notes/<slug:slug>/delete/", NoteDeleteView.as_view(), name="delete"),
]
