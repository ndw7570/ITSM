from typing import Optional, Sequence

from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied

from workbase.core.models import MODE_PARAM
from workbase.core.pagination import Pagination
from workbase.core.permissions import ANY_ROLE
from workbase.core.query import StrictQueryMixin
from workbase.core.responses import success_response


class SoftDeleteViewSet(viewsets.ModelViewSet):
    def soft_delete_mode(self) -> Optional[str]:
        mode = self.request.query_params.get(MODE_PARAM)
        if mode and not self.can_view_deleted():
            raise PermissionDenied("삭제된 항목을 볼 권한이 없습니다.")
        return mode

    def can_view_deleted(self) -> bool:
        from workbase.accounts.tier import has_full_power

        return has_full_power(self.request.user)

    def get_queryset(self):
        if self.queryset is None:
            raise NotImplementedError("queryset 을 지정해야 합니다.")
        return self.queryset.model.objects.for_mode(self.soft_delete_mode())

    def perform_create(self, serializer):
        serializer.save(is_deleted=False)

    def destroy(self, request, *args, **kwargs):
        from workbase.audit.service import record_delete

        instance = self.get_object()
        self.perform_destroy(instance)
        record_delete(request.user, instance)
        return success_response({"id": instance.pk}, "Deleted successfully.")


class BaseCommonViewSet(StrictQueryMixin, SoftDeleteViewSet):
    pagination_class = Pagination
    list_serializer_class = None
    detail_serializer_class = None
    select_detail: Sequence[str] = ()
    prefetch_detail: Sequence[str] = ()
    default_ordering: Sequence[str] = ()

    def paginate_queryset(self, queryset):
        if self.should_disable_pagination():
            return None
        return super().paginate_queryset(queryset)

    def get_serializer_class(self):
        if self.should_use_detail():
            return self.detail_serializer_class or self.serializer_class
        return self.list_serializer_class or self.serializer_class

    def get_queryset(self):
        qs = super().get_queryset()
        kwargs = self.filter_kwargs()
        if kwargs:
            qs = qs.filter(**kwargs)
        if self.should_use_detail():
            if self.select_detail:
                qs = qs.select_related(*self.select_detail)
            if self.prefetch_detail:
                qs = qs.prefetch_related(*self.prefetch_detail)
        if self.default_ordering:
            qs = qs.order_by(*self.default_ordering)
        return qs

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)


class MasterDataViewSet(BaseCommonViewSet):
    write_roles: Sequence[str] = ()

    @property
    def allowed_roles(self):
        return {"list": ANY_ROLE, "retrieve": ANY_ROLE, "*": tuple(self.write_roles)}
