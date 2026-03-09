from django import forms

from core.services import sync_note_tags
from notes.models import Note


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

    def save(self, commit=True):
        note = super().save(commit=commit)
        if commit:
            sync_note_tags(note, self.cleaned_data["tags_input"])
        return note
