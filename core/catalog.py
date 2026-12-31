"""HTML catalogue controls; API selectors retain their existing contract."""

from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class CatalogOptions:
    query: str = ""
    scope: str = "all"
    sort: str = "recent"

    @classmethod
    def from_request(cls, request):
        scope = request.GET.get("scope", "all")
        scopes = {"all", "public"}
        if request.user.is_authenticated:
            scopes.update({"mine", "private"})
        sort = request.GET.get("sort", "recent")
        return cls(
            query=request.GET.get("q", "").strip(),
            scope=scope if scope in scopes else "all",
            sort=sort if sort in {"recent", "updated", "top"} else "recent",
        )

    def apply(self, queryset, user):
        # Выбор видимости только сужает уже разрешённый набор заметок.
        if self.scope == "public":
            queryset = queryset.filter(is_public=True)
        elif self.scope in {"mine", "private"} and user.is_authenticated:
            queryset = queryset.filter(author=user)
            if self.scope == "private":
                queryset = queryset.filter(is_public=False)
        if self.query:
            queryset = queryset.search(self.query)
        ordering = {
            "recent": ("-created_at", "-pk"),
            "updated": ("-updated_at", "-pk"),
            "top": ("-vote_score", "-created_at", "-pk"),
        }
        return queryset.order_by(*ordering[self.sort])

    @property
    def filtered(self):
        return bool(self.query or self.scope != "all")

    def context(self):
        return {"catalog": self, "query": self.query}


class SearchPaginationMixin:
    paginate_by = settings.PAGINATE_BY

    def get_catalog(self):
        return CatalogOptions.from_request(self.request)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.get_catalog().context())
        return context
