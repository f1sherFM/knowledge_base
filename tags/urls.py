from django.urls import path

from tags.views import TagDetailView

app_name = "tags"

urlpatterns = [
    path("<slug:slug>/", TagDetailView.as_view(), name="detail"),
]
