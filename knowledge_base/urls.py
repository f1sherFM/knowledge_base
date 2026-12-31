from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, register_converter

from accounts.views import ProfileDetailView
from core.converters import UnicodeSlugConverter
from core.nande_i18n import set_nande_language
from core.views import ecosystem_summary, healthz

register_converter(UnicodeSlugConverter, "uslug")

urlpatterns = [
    path("i18n/language/", set_nande_language, name="nande-set-language"),
    path("healthz/", healthz, name="healthz"),
    path("ecosystem/summary/", ecosystem_summary, name="ecosystem-summary"),
    path("admin/", admin.site.urls),
    path("profile/<str:username>/", ProfileDetailView.as_view(), name="profile"),
    path("", include("notes.urls")),
    path("accounts/", include("accounts.urls")),
    path("tags/", include("tags.urls")),
    path("comments/", include("comments.urls")),
    path("favorites/", include("favorites.urls")),
    path("votes/", include("votes.urls")),
    path("api/", include("api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
