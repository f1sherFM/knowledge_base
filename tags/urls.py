from django.urls import path

from tags.views import TagDetailView

app_name = "tags"

urlpatterns = [
    path("<uslug:slug>/", TagDetailView.as_view(), name="detail"),
]
