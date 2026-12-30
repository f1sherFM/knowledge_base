from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower

from core.services import generate_unique_slug, normalize_tag_name


class Tag(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Название")
    slug = models.SlugField(
        max_length=120, allow_unicode=True, unique=True, blank=True, verbose_name="Slug"
    )

    class Meta:
        ordering = ("name",)
        constraints = [
            models.UniqueConstraint(Lower("name"), name="tags_tag_name_ci_unique"),
        ]
        verbose_name = "Тег"
        verbose_name_plural = "Теги"

    def __str__(self) -> str:
        return self.name

    def clean(self):
        self.name = normalize_tag_name(self.name)
        if not self.name:
            raise ValidationError({"name": "Название тега не может быть пустым."})
        if not self.slug:
            self.slug = generate_unique_slug(self, self.name)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
