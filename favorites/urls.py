from django.urls import path

from favorites.views import FavoriteListView, favorite_create_view, favorite_delete_view

app_name = "favorites"

urlpatterns = [
    path("", FavoriteListView.as_view(), name="list"),
    path("<uslug:slug>/add/", favorite_create_view, name="add"),
    path("<uslug:slug>/remove/", favorite_delete_view, name="remove"),
]
