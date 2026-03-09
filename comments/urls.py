from django.urls import path

from comments.views import CommentUpdateView, comment_delete_view

app_name = "comments"

urlpatterns = [
    path("<int:pk>/edit/", CommentUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", comment_delete_view, name="delete"),
]
