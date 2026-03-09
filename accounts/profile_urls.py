from django.urls import path

from accounts.views import ProfileDetailView

app_name = "accounts"

urlpatterns = [
    path("profile/<str:username>/", ProfileDetailView.as_view(), name="profile"),
]
