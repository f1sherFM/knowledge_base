from django.conf import settings
from django.db import models

from core.constants import VOTE_CHOICES


class Vote(models.Model):
    note = models.ForeignKey(
        "notes.Note",
        on_delete=models.CASCADE,
        related_name="votes",
        verbose_name="Заметка",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="votes",
        verbose_name="Пользователь",
    )
    value = models.SmallIntegerField(choices=VOTE_CHOICES, verbose_name="Значение")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("note", "user"), name="votes_vote_note_user_unique"),
        ]
        verbose_name = "Голос"
        verbose_name_plural = "Голоса"

    def __str__(self) -> str:
        return f"{self.user} -> {self.note} ({self.value})"
