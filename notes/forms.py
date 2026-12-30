from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction

from core.services import sync_note_tags, validate_tag_names
from notes.models import Note
from notes.services import NoteEditConflict, update_note_fields


class NoteForm(forms.ModelForm):
    tags_input = forms.CharField(
        required=False,
        label="Теги",
        help_text="Введите теги через запятую.",
    )

    class Meta:
        model = Note
        fields = ("title", "content", "is_public", "tags_input")
        widgets = {
            "content": forms.Textarea(attrs={"rows": 12}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["tags_input"].initial = ", ".join(
                self.instance.tags.values_list("name", flat=True)
            )
            self.fields["revision"] = forms.DateTimeField(
                widget=forms.HiddenInput, initial=self.instance.updated_at.isoformat()
            )

    def clean_tags_input(self):
        return validate_tag_names(self.cleaned_data["tags_input"])

    def save(self, commit=True):
        note = super().save(commit=False)
        if not commit:
            return note
        creating = note.pk is None
        try:
            with transaction.atomic():
                if note.pk:
                    update_note_fields(
                        note,
                        {key: self.cleaned_data[key] for key in ("title", "content", "is_public")},
                        author=note.author,
                        revision=self.cleaned_data["revision"],
                    )
                else:
                    note.save()
                sync_note_tags(note, self.cleaned_data["tags_input"])
        except NoteEditConflict as exc:
            raise ValidationError(
                "Заметка изменилась. Сохраните черновик отдельно и обновите страницу."
            ) from exc
        except ValidationError:
            if creating:
                note.pk = None
                note._state.adding = True
                note.slug = ""
            raise
        return note
