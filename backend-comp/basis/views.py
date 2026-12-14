from django.core.exceptions import ImproperlyConfigured
from rest_framework import viewsets
from rest_framework.views import APIView

from basis import policy
from basis.commands import execute
from basis.errors import Invalid, ok

ALWAYS_ALLOWED_PARAMS = frozenset({"page", "ordering"})


class ReadViewSet(viewsets.ReadOnlyModelViewSet):
    model = None
    read_action: str = ""
    filters: dict[str, str] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if not cls.read_action:
            raise ImproperlyConfigured(f"{cls.__name__}: read_action 이 필요합니다.")
        if cls.model is None:
            raise ImproperlyConfigured(f"{cls.__name__}: model 이 필요합니다.")

    def _check_params(self) -> None:
        unknown = set(self.request.query_params) - set(self.filters) - ALWAYS_ALLOWED_PARAMS
        if unknown:
            raise Invalid("unknown_query_param", f"허용되지 않은 검색 조건입니다: {', '.join(sorted(unknown))}")

    def get_queryset(self):
        self._check_params()
        rows = policy.scope(self.request.user, self.read_action, self.model.objects.all())
        for param, lookup in self.filters.items():
            value = self.request.query_params.get(param)
            if value not in (None, ""):
                rows = rows.filter(**{lookup: value})
        return rows.order_by("-id")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return ok(response.data)

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        return ok(response.data)


def command_view(command_cls, *, with_target: bool):
    class CommandView(APIView):
        http_method_names = ["post", "options"]

        def post(self, request, pk=None):
            result = execute(command_cls, request.user, target_id=pk if with_target else None, payload=request.data)
            data = command_cls.output(result).data if command_cls.output is not None and result is not None else None
            return ok(data, status=201 if command_cls.creates else 200)

    CommandView.__name__ = f"{command_cls.__name__}View"
    return CommandView.as_view()
