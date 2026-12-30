from django.urls import path

from votes.views import vote_view

app_name = "votes"

urlpatterns = [
    path("<uslug:slug>/", vote_view, name="vote"),
]
