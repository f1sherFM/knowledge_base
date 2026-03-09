from django.contrib import admin

from comments.models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "note", "author", "is_deleted", "created_at")
    list_filter = ("is_deleted", "created_at")
    search_fields = ("text", "author__username", "note__title")
    autocomplete_fields = ("note", "author")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("note", "author")


# Register your models here.
