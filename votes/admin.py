from django.contrib import admin

from votes.models import Vote


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("note", "user", "value", "created_at")
    list_filter = ("value", "created_at")
    search_fields = ("note__title", "user__username")
    autocomplete_fields = ("note", "user")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("note", "user")


# Register your models here.
