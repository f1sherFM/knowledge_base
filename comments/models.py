from django.conf import settings
from django.db import models

from core.constants import DELETED_COMMENT_PLACEHOLDER
from core.models import TimeStampedModel


class CommentQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_deleted=False)


class Comment(TimeStampedModel):
    note = models.ForeignKey(
        "notes.Note",
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="Заметка",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="Автор",
    )
    text = models.TextField(verbose_name="Текст")
    is_deleted = models.BooleanField(default=False, verbose_name="Удален")

    objects = CommentQuerySet.as_manager()

    class Meta:
        ordering = ("created_at",)
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"

    def __str__(self) -> str:
        return f"Комментарий #{self.pk} к {self.note}"

    @property
    def display_text(self) -> str:
        return DELETED_COMMENT_PLACEHOLDER if self.is_deleted else self.text

    def soft_delete(self):
        # Храним запись, чтобы не ломать историю обсуждения и счетчики.
        self.is_deleted = True
        self.text = ""
        self.save(update_fields=("is_deleted", "text", "updated_at"))
