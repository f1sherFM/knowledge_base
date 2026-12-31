from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db.models import Model
from django.utils.text import slugify
from django.utils.translation import gettext as _


def generate_unique_slug(
    instance: Model, value: str, slug_field_name: str = "slug", *, using: str | None = None
) -> str:
    base_slug = slugify(value, allow_unicode=True) or "item"
    model = instance.__class__
    max_length = model._meta.get_field(slug_field_name).max_length
    slug = base_slug[:max_length]
    counter = 2

    queryset = model._default_manager.using(using)
    while queryset.filter(**{slug_field_name: slug}).exclude(pk=instance.pk).exists():
        suffix = f"-{counter}"
        slug = base_slug[: max_length - len(suffix)] + suffix
        counter += 1

    return slug


def normalize_tag_name(value: str) -> str:
    return " ".join(value.split()).strip().lower()


def parse_tag_names(raw_value: str | list[str]) -> list[str]:
    values = raw_value if isinstance(raw_value, list) else raw_value.split(",")
    result: list[str] = []
    seen: set[str] = set()

    for value in values:
        normalized = normalize_tag_name(value)
        if normalized and normalized not in seen:
            result.append(normalized)
            seen.add(normalized)

    return result


def validate_tag_names(raw_value: str | list[str], *, localize: bool = False) -> list[str]:
    from tags.models import Tag

    names = parse_tag_names(raw_value)
    max_length = Tag._meta.get_field("name").max_length
    if any(len(name) > max_length for name in names):
        if localize:
            raise ValidationError(
                _("Tag names must not exceed %(limit)s characters.") % {"limit": max_length}
            )
        raise ValidationError(f"Название тега должно содержать не более {max_length} символов.")
    return names


def sync_note_tags(note, raw_value: str | list[str]) -> None:
    from tags.models import Tag

    tag_names = validate_tag_names(raw_value)
    tags = [Tag.objects.get_or_create(name=name)[0] for name in tag_names]
    note.tags.set(tags)
