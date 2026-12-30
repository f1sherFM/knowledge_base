from django.contrib import admin
from django.utils import timezone

from comments.models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "note", "author", "is_deleted", "created_at")
    list_filter = ("is_deleted", "created_at")
    search_fields = ("text", "author__username", "note__title")
    autocomplete_fields = ("note", "author")

    def delete_model(self, request, obj):
        obj.soft_delete()

    def delete_queryset(self, request, queryset):
        queryset.active().update(is_deleted=True, text="", updated_at=timezone.now())

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("note", "author")


# Register your models here.
