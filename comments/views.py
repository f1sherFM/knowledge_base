from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.views.generic import UpdateView

from comments.forms import CommentForm
from comments.models import Comment
from notes.models import Note


class CommentAuthorOrStaffMixin(UserPassesTestMixin):
    def test_func(self):
        comment = self.get_object()
        return comment.author == self.request.user or self.request.user.is_staff

    def handle_no_permission(self):
        messages.error(self.request, "Недостаточно прав для комментария.")
        return redirect("notes:detail", slug=self.kwargs.get("slug") or self.get_object().note.slug)


class CommentUpdateView(LoginRequiredMixin, CommentAuthorOrStaffMixin, UpdateView):
    model = Comment
    form_class = CommentForm
    template_name = "comments/comment_form.html"

    def get_queryset(self):
        return visible_comments(self.request.user)

    def get_success_url(self):
        messages.success(self.request, "Комментарий обновлен.")
        return self.object.note.get_absolute_url()

    def get(self, request, *args, **kwargs):
        comment = self.get_object()
        if comment.is_deleted:
            messages.error(request, "Удаленный комментарий нельзя редактировать.")
            return redirect(comment.note.get_absolute_url())
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        comment = self.get_object()
        if comment.is_deleted:
            messages.error(request, "Удаленный комментарий нельзя редактировать.")
            return redirect(comment.note.get_absolute_url())
        return super().post(request, *args, **kwargs)


def visible_comments(user):
    # Даже автор комментария не может открыть обсуждение чужой приватной заметки.
    return Comment.objects.filter(note__in=Note.objects.visible_to(user)).select_related(
        "note", "author"
    )


@require_POST
def comment_delete_view(request, pk):
    comment = get_object_or_404(visible_comments(request.user), pk=pk)
    if not request.user.is_authenticated or (
        comment.author != request.user and not request.user.is_staff
    ):
        messages.error(request, "Недостаточно прав для комментария.")
        return redirect(comment.note.get_absolute_url())

    comment.soft_delete()
    messages.success(request, "Комментарий удален.")
    return redirect(comment.note.get_absolute_url())
