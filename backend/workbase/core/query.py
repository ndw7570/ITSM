from typing import Any

from rest_framework.exceptions import ValidationError

from workbase.core.models import MODE_PARAM

DETAIL_PARAM = "detail"
NO_PAGE_PARAM = "no_page"
TRUE_WORDS = ("1", "true", "yes", "y", "on")

COMMON_QUERY_PARAMS = frozenset({
    "page", "page_size", NO_PAGE_PARAM, "ordering", "cursor", MODE_PARAM, DETAIL_PARAM,
})


class StrictQueryMixin:
    FILTER_FIELDS: dict = {}
    STRICT_QUERY_PARAMS: bool = True
    EXTRA_QUERY_PARAMS: frozenset = frozenset()

    def should_use_detail(self) -> bool:
        if getattr(self, "action", None) == "retrieve":
            return True
        return self.request.query_params.get(DETAIL_PARAM, "").lower() in TRUE_WORDS

    def allowed_query_params(self) -> set:
        filterset_class = getattr(self, "filterset_class", None)
        declared = set(filterset_class.base_filters) if filterset_class else set(self.FILTER_FIELDS or {})
        return declared | COMMON_QUERY_PARAMS | set(self.EXTRA_QUERY_PARAMS)

    def check_query_params(self) -> None:
        if not self.STRICT_QUERY_PARAMS:
            return
        unknown = set(self.request.query_params) - self.allowed_query_params()
        if unknown:
            raise ValidationError(f"허용되지 않은 검색 조건입니다: {', '.join(sorted(unknown))}")

    def filter_kwargs(self) -> dict[str, Any]:
        self.check_query_params()
        if getattr(self, "filterset_class", None) is not None:
            return {}
        params = self.request.query_params
        result: dict[str, Any] = {}
        for param, lookup in (self.FILTER_FIELDS or {}).items():
            if lookup.endswith("__in"):
                values = params.getlist(param)
                if values:
                    result[lookup] = values
                continue
            value = params.get(param)
            if not value:
                continue
            result[lookup] = value.lower() == "true" if lookup.endswith("__isnull") else value
        return result

    def should_disable_pagination(self) -> bool:
        if getattr(self, "disable_pagination", False):
            return True
        raw = self.request.query_params.get(NO_PAGE_PARAM)
        return raw is not None and raw.lower() in TRUE_WORDS
