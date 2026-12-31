from django import forms
from django.utils.translation import gettext_lazy as _

from comments.models import Comment


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("text",)
        labels = {"text": _("Text")}
        widgets = {
            "text": forms.Textarea(attrs={"rows": 4}),
        }
