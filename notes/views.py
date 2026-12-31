from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.http import urlencode
from django.utils.translation import gettext as _
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from comments.forms import CommentForm
from comments.models import Comment
from core.catalog import SearchPaginationMixin
from core.selectors import notes_visible_to
from favorites.models import Favorite
from notes.forms import NoteForm
from notes.models import Note, SlugAllocationConflict
from votes.models import Vote


class HomeView(SearchPaginationMixin, ListView):
    template_name = "notes/home.html"
    context_object_name = "notes"

    def get_queryset(self):
        return self.get_catalog().apply(notes_visible_to(self.request.user), self.request.user)


class NoteListView(HomeView):
    template_name = "notes/note_list.html"


class AuthorRequiredMixin(UserPassesTestMixin):
    raise_exception = False

    def test_func(self):
        return self.get_object().author == self.request.user

    def handle_no_permission(self):
        messages.error(self.request, _("You do not have permission for this action."))
        return redirect("notes:detail", slug=self.kwargs["slug"])


class NoteDetailView(DetailView):
    template_name = "notes/note_detail.html"
    context_object_name = "note"

    def get_object(self, queryset=None):
        note = get_object_or_404(notes_visible_to(self.request.user), slug=self.kwargs["slug"])
        if self.request.method == "GET":
            Note.objects.filter(pk=note.pk).update(view_count=F("view_count") + 1)
            note.view_count += 1
        return note

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not request.user.is_authenticated:
            messages.error(request, _("Only signed-in users can comment."))
            login_url = str(reverse_lazy("accounts:login"))
            next_query = urlencode({"next": self.object.get_absolute_url()})
            return redirect(f"{login_url}?{next_query}")

        form = CommentForm(request.POST)
        if form.is_valid():
            Comment.objects.create(
                note=self.object,
                author=request.user,
                text=form.cleaned_data["text"],
            )
            messages.success(request, _("Comment added."))
            return redirect(self.object.get_absolute_url())

        context = self.get_context_data(object=self.object)
        context["comment_form"] = form
        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comment_form"] = CommentForm()
        user = self.request.user
        context["favorite_exists"] = (
            user.is_authenticated and Favorite.objects.filter(user=user, note=self.object).exists()
        )
        context["viewer_vote"] = (
            Vote.objects.filter(user=user, note=self.object).values_list("value", flat=True).first()
            if user.is_authenticated
            else None
        )
        # Новые комментарии сначала, чтобы отправленный текст был виден после редиректа.
        comments = self.object.comments.select_related("author").order_by("-created_at", "-pk")
        context["comment_page"] = Paginator(comments, 20).get_page(
            self.request.GET.get("comments_page")
        )
        return context


class NoteCreateView(LoginRequiredMixin, CreateView):
    form_class = NoteForm
    template_name = "notes/note_form.html"

    def get_initial(self):
        # Только HTML-редактор: создание приватное, пока автор явно не опубликует.
        return {**super().get_initial(), "is_public": False}

    def form_valid(self, form):
        form.instance.author = self.request.user
        try:
            response = super().form_valid(form)
        except SlugAllocationConflict:
            form.add_error(None, _("Could not assign a note address. Please save again."))
            return self.form_invalid(form)
        except ValidationError as exc:
            form.add_error(None, exc.messages)
            return self.form_invalid(form)
        messages.success(self.request, _("Note created."))
        return response

    def get_success_url(self):
        return self.object.get_absolute_url()


class NoteUpdateView(LoginRequiredMixin, AuthorRequiredMixin, UpdateView):
    model = Note
    form_class = NoteForm
    slug_field = "slug"
    slug_url_kwarg = "slug"
    template_name = "notes/note_form.html"

    def get_queryset(self):
        return Note.objects.with_related()

    def form_valid(self, form):
        # The transactional write must recheck the authenticated actor, not
        # trust an owner potentially changed since the view's earlier check.
        form.instance.author = self.request.user
        try:
            response = super().form_valid(form)
        except SlugAllocationConflict:
            form.add_error(None, _("Could not assign a note address. Please save again."))
            return self.form_invalid(form)
        except ValidationError as exc:
            form.add_error(None, exc.messages)
            return self.form_invalid(form)
        messages.success(self.request, _("Note updated."))
        return response

    def get_success_url(self):
        return self.object.get_absolute_url()


class NoteDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    model = Note
    slug_field = "slug"
    slug_url_kwarg = "slug"
    template_name = "notes/note_confirm_delete.html"
    success_url = reverse_lazy("notes:list")

    def get_queryset(self):
        return Note.objects.with_related()

    def form_valid(self, form):
        messages.success(self.request, _("Note deleted."))
        return super().form_valid(form)
