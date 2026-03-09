from django.contrib import admin

from favorites.models import Favorite


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "note", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__username", "note__title")
    autocomplete_fields = ("user", "note")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "note")


# Register your models here.
