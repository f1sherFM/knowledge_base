from django.urls import path, re_path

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
    path("notes/<uslug:slug>/", NoteDetailView.as_view(), name="detail"),
    # Preserve the create form AND existing "create" note slugs. Reversing
    # notes:detail selects this route only for that literal slug.
    re_path(r"^notes/(?P<slug>create)/detail/$", NoteDetailView.as_view(), name="detail"),
    path("notes/<uslug:slug>/edit/", NoteUpdateView.as_view(), name="edit"),
    path("notes/<uslug:slug>/delete/", NoteDeleteView.as_view(), name="delete"),
]
