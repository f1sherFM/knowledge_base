from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from core.catalog import SearchPaginationMixin
from core.selectors import favorite_notes_for_user, notes_visible_to
from favorites.services import add_to_favorites, remove_from_favorites


class FavoriteListView(LoginRequiredMixin, SearchPaginationMixin, ListView):
    template_name = "favorites/favorite_list.html"
    context_object_name = "notes"

    def get_queryset(self):
        return self.get_catalog().apply(
            favorite_notes_for_user(self.request.user), self.request.user
        )


@login_required
@require_POST
def favorite_create_view(request, slug):
    note = get_object_or_404(notes_visible_to(request.user), slug=slug)
    add_to_favorites(note=note, user=request.user)
    messages.success(request, _("Note added to favorites."))
    return redirect(note.get_absolute_url())


@login_required
@require_POST
def favorite_delete_view(request, slug):
    note = get_object_or_404(notes_visible_to(request.user), slug=slug)
    remove_from_favorites(note=note, user=request.user)
    messages.success(request, _("Note removed from favorites."))
    return redirect(note.get_absolute_url())
