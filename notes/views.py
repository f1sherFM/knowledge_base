from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from comments.forms import CommentForm
from comments.models import Comment
from core.selectors import note_detail_queryset, search_notes_for_user
from favorites.models import Favorite
from notes.forms import NoteForm
from notes.models import Note


class SearchPaginationMixin:
    paginate_by = settings.PAGINATE_BY

    def get_query(self):
        return self.request.GET.get("q", "").strip()

    def get_paginated_queryset(self, queryset):
        paginator = Paginator(queryset, self.paginate_by)
        page_obj = paginator.get_page(self.request.GET.get("page"))
        return page_obj


class HomeView(SearchPaginationMixin, ListView):
    template_name = "notes/home.html"
    context_object_name = "notes"

    def get_queryset(self):
        query = self.get_query()
        if not query and not self.request.user.is_authenticated:
            cached = cache.get("public_notes_page_1")
            if cached:
                self.cached_notes = cached
        return search_notes_for_user(self.request.user, query)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        page_obj = self.get_paginated_queryset(self.object_list)
        context["page_obj"] = page_obj
        context["notes"] = page_obj.object_list
        context["query"] = self.get_query()
        context["cached_notes"] = getattr(self, "cached_notes", None)
        return context


class NoteListView(HomeView):
    template_name = "notes/note_list.html"


class AuthorRequiredMixin(UserPassesTestMixin):
    raise_exception = False

    def test_func(self):
        return self.get_object().author == self.request.user

    def handle_no_permission(self):
        messages.error(self.request, "Недостаточно прав для этого действия.")
        return redirect("notes:detail", slug=self.kwargs["slug"])


class NoteDetailView(DetailView):
    template_name = "notes/note_detail.html"
    context_object_name = "note"

    def get_object(self, queryset=None):
        note = get_object_or_404(note_detail_queryset(self.request.user), slug=self.kwargs["slug"])
        if self.request.method == "GET":
            Note.objects.filter(pk=note.pk).update(view_count=F("view_count") + 1)
            note.view_count += 1
        return note

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not request.user.is_authenticated:
            messages.error(request, "Только авторизованные пользователи могут комментировать.")
            return redirect("accounts:login")

        form = CommentForm(request.POST)
        if form.is_valid():
            Comment.objects.create(
                note=self.object,
                author=request.user,
                text=form.cleaned_data["text"],
            )
            messages.success(request, "Комментарий добавлен.")
            return redirect(self.object.get_absolute_url())

        context = self.get_context_data(object=self.object)
        context["comment_form"] = form
        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comment_form"] = CommentForm()
        context["favorite_exists"] = (
            self.request.user.is_authenticated
            and Favorite.objects.filter(user=self.request.user, note=self.object).exists()
        )
        if self.object.is_public:
            cache.set(
                f"public_note_summary:{self.object.slug}",
                {
                    "title": self.object.title,
                    "comments_count": self.object.comments_count,
                    "vote_score": self.object.vote_score,
                },
                settings.CACHE_TTL,
            )
        return context


class NoteCreateView(LoginRequiredMixin, CreateView):
    form_class = NoteForm
    template_name = "notes/note_form.html"

    def form_valid(self, form):
        form.instance.author = self.request.user
        try:
            response = super().form_valid(form)
        except ValidationError as exc:
            form.add_error(None, exc.messages)
            return self.form_invalid(form)
        messages.success(self.request, "Заметка создана.")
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
        except ValidationError as exc:
            form.add_error(None, exc.messages)
            return self.form_invalid(form)
        messages.success(self.request, "Заметка обновлена.")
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
        messages.success(self.request, "Заметка удалена.")
        return super().form_valid(form)
