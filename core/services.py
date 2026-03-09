from __future__ import annotations

from django.db.models import Model
from django.utils.text import slugify


def generate_unique_slug(instance: Model, value: str, slug_field_name: str = "slug") -> str:
    base_slug = slugify(value, allow_unicode=True) or "item"
    model = instance.__class__
    slug = base_slug
    counter = 2

    while model._default_manager.filter(**{slug_field_name: slug}).exclude(pk=instance.pk).exists():
        slug = f"{base_slug}-{counter}"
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


def sync_note_tags(note, raw_value: str | list[str]) -> None:
    from tags.models import Tag

    tag_names = parse_tag_names(raw_value)
    tags = [Tag.objects.get_or_create(name=name)[0] for name in tag_names]
    note.tags.set(tags)
