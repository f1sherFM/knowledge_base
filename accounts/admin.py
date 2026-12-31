from django.contrib import admin

from accounts.models import Profile
from core.admin_i18n import LocalizedAdminMixin


@admin.register(Profile)
class ProfileAdmin(LocalizedAdminMixin, admin.ModelAdmin):
    list_display = ("user", "created_at")
    search_fields = ("user__username", "user__email", "bio")
    autocomplete_fields = ("user",)


# Register your models here.
