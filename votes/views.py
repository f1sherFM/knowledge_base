from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from core.selectors import notes_visible_to
from votes.services import apply_vote


@login_required
@require_POST
def vote_view(request, slug):
    note = get_object_or_404(notes_visible_to(request.user), slug=slug)
    value = int(request.POST.get("value", 0))
    if value not in (-1, 1):
        messages.error(request, "Некорректное значение голоса.")
        return redirect(note.get_absolute_url())

    apply_vote(note=note, user=request.user, value=value)
    messages.success(request, "Голос сохранен.")
    return redirect(note.get_absolute_url())
