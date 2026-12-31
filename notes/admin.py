from django.contrib import admin

from core.admin_i18n import LocalizedAdminMixin
from notes.models import Note


@admin.register(Note)
class NoteAdmin(LocalizedAdminMixin, admin.ModelAdmin):
    list_display = ("title", "author", "is_public", "view_count", "created_at")
    list_filter = ("is_public", "created_at", "tags")
    search_fields = ("title", "content", "author__username", "tags__name")
    autocomplete_fields = ("author",)
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("tags",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("author").prefetch_related("tags")


# Register your models here.
