from django.core.paginator import Paginator
from django.views.generic import DetailView

from core.catalog import CatalogOptions
from core.selectors import tag_notes_for_viewer
from tags.models import Tag


class TagDetailView(DetailView):
    model = Tag
    slug_field = "slug"
    slug_url_kwarg = "slug"
    template_name = "tags/tag_detail.html"
    context_object_name = "tag"

    def get_object(self, queryset=None):
        tag, self.notes_queryset = tag_notes_for_viewer(
            tag_slug=self.kwargs["slug"],
            viewer=self.request.user,
        )
        return tag

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        catalog = CatalogOptions.from_request(self.request)
        paginator = Paginator(catalog.apply(self.notes_queryset, self.request.user), 10)
        page_obj = paginator.get_page(self.request.GET.get("page"))
        context["notes"] = page_obj.object_list
        context["page_obj"] = page_obj
        context.update(catalog.context())
        return context
