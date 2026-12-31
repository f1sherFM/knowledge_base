from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils.translation import gettext as _
from django.views.generic import CreateView, DetailView

from accounts.forms import SignupForm
from core.catalog import CatalogOptions
from core.selectors import profile_notes_for_viewer

User = get_user_model()


class SignupView(CreateView):
    form_class = SignupForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("notes:home")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, _("Account created."))
        return response


class ProfileDetailView(DetailView):
    model = User
    slug_field = "username"
    slug_url_kwarg = "username"
    template_name = "accounts/profile_detail.html"
    context_object_name = "profile_user"

    def get_object(self, queryset=None):
        return get_object_or_404(
            User.objects.select_related("profile"), username=self.kwargs["username"]
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        catalog = CatalogOptions.from_request(self.request)
        notes = catalog.apply(
            profile_notes_for_viewer(profile_user=self.object, viewer=self.request.user),
            self.request.user,
        )
        paginator = Paginator(notes, 10)
        page_obj = paginator.get_page(self.request.GET.get("page"))
        context["notes"] = page_obj.object_list
        context["page_obj"] = page_obj
        context.update(catalog.context())
        return context
