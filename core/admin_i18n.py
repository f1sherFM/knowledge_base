"""Translate administration labels without changing historical schema metadata."""

from django.contrib import admin
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy


class LocalizedAdminMixin:
    """Use explicit localized labels for custom registration forms."""

    field_labels = {
        "author": gettext_lazy("Author"),
        "avatar": gettext_lazy("Avatar"),
        "bio": gettext_lazy("Bio"),
        "content": gettext_lazy("Content"),
        "created_at": gettext_lazy("Created"),
        "is_deleted": gettext_lazy("Deleted"),
        "is_public": gettext_lazy("Public"),
        "name": gettext_lazy("Name"),
        "note": gettext_lazy("Note"),
        "slug": gettext_lazy("Slug"),
        "tags": gettext_lazy("Tags"),
        "text": gettext_lazy("Text"),
        "title": gettext_lazy("Title"),
        "updated_at": gettext_lazy("Updated"),
        "user": gettext_lazy("User"),
        "value": gettext_lazy("Value"),
        "view_count": gettext_lazy("Views"),
    }

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field is not None and db_field.name in self.field_labels:
            field.label = self.field_labels[db_field.name]
            if db_field.name == "value" and self.model._meta.model_name == "vote":
                field.choices = [(1, _("Upvote")), (-1, _("Downvote"))]
        return field

    def get_list_display(self, request):
        def translated_column(name):
            field = self.model._meta.get_field(name)

            def column(obj):
                value = getattr(obj, name)
                if name == "value" and self.model._meta.model_name == "vote":
                    return _("Upvote") if value == 1 else _("Downvote")
                return value

            column.__name__ = name
            return admin.display(
                description=self.field_labels[name],
                ordering=name,
                boolean=field.get_internal_type() == "BooleanField",
            )(column)

        return tuple(
            translated_column(name) if name in self.field_labels else name
            for name in super().get_list_display(request)
        )
