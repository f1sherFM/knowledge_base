from django.contrib import admin

from core.admin_i18n import LocalizedAdminMixin
from tags.models import Tag


@admin.register(Tag)
class TagAdmin(LocalizedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


# Register your models here.
