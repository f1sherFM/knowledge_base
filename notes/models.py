import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connections, models, router, transaction
from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils.text import slugify

from core.models import TimeStampedModel
from core.services import generate_unique_slug


class NoteQuerySet(models.QuerySet):
    def public(self):
        return self.filter(is_public=True)

    def visible_to(self, user):
        if getattr(user, "is_authenticated", False):
            return self.filter(Q(is_public=True) | Q(author=user))
        return self.public()

    def with_related(self):
        return self.select_related("author").prefetch_related("tags")

    def with_metrics(self):
        from votes.models import Vote

        vote_score_subquery = (
            Vote.objects.filter(note=OuterRef("pk"))
            .values("note")
            .annotate(score=Sum("value"))
            .values("score")
        )

        return self.annotate(
            comments_count=Count("comments", filter=Q(comments__is_deleted=False), distinct=True),
            vote_score=Coalesce(
                Subquery(vote_score_subquery, output_field=IntegerField()),
                Value(0),
            ),
        )

    def search(self, query: str):
        if connections[self.db].vendor == "sqlite":
            # SQLite LIKE ignores case only for ASCII. Django implements
            # SQLite iregex with Python's Unicode-aware re. Escape *all*
            # metacharacters: search takes a literal substring, not a pattern.
            literal = re.escape(query)
            return self.filter(
                Q(title__iregex=literal)
                | Q(content__iregex=literal)
                | Q(tags__name__iregex=literal)
            ).distinct()
        return self.filter(
            Q(title__icontains=query) | Q(content__icontains=query) | Q(tags__name__icontains=query)
        ).distinct()


class SlugAllocationConflict(ValidationError):
    """Repeated contention on automatically assigned note URLs."""


class Note(TimeStampedModel):
    title = models.CharField(max_length=255, verbose_name="Заголовок")
    slug = models.SlugField(
        max_length=260, allow_unicode=True, unique=True, blank=True, verbose_name="Slug"
    )
    content = models.TextField(verbose_name="Содержимое")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notes",
        verbose_name="Автор",
    )
    is_public = models.BooleanField(default=True, verbose_name="Публичная")
    view_count = models.PositiveIntegerField(default=0, verbose_name="Просмотры")
    tags = models.ManyToManyField("tags.Tag", blank=True, related_name="notes", verbose_name="Теги")

    objects = NoteQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Заметка"
        verbose_name_plural = "Заметки"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self):
        return reverse("notes:detail", kwargs={"slug": self.slug})

    def save(self, *args, **kwargs):
        if self.slug or not self._state.adding:
            if not self.slug:
                self.slug = generate_unique_slug(self, self.title)
            return super().save(*args, **kwargs)

        # First try the INSERT itself. A preliminary SELECT inside a deferred
        # SQLite transaction would let two readers deadlock on the write.
        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        self.slug = (slugify(self.title, allow_unicode=True) or "item")[
            : self._meta.get_field("slug").max_length
        ]
        for attempt in range(5):
            try:
                # The savepoint keeps the outer note+tags transaction usable.
                with transaction.atomic(using=using):
                    return super().save(*args, **kwargs)
            except IntegrityError as exc:
                if not self._is_slug_collision(exc, using):
                    raise
                self.slug = ""
                if attempt == 4:
                    raise SlugAllocationConflict(
                        "Не удалось выделить адрес заметки. Повторите сохранение."
                    ) from exc
                self.slug = generate_unique_slug(self, self.title, using=using)

    @staticmethod
    def _is_slug_collision(exc, using):
        cause = exc.__cause__
        if connections[using].vendor == "sqlite":
            return str(cause) == "UNIQUE constraint failed: notes_note.slug"
        diag = getattr(cause, "diag", None)
        return (
            getattr(cause, "sqlstate", None) == "23505"
            and diag.table_name == "notes_note"
            and diag.constraint_name == "notes_note_slug_key"
        )
