from typing import Optional, Sequence
from django.db.models import QuerySet
from django.db.models import Q
from rest_framework.request import Request
from rest_framework import viewsets
from core.mixins.query_mixins import RetrieveDetailSwitchMixin
from core.mixins.pagination import PaginationMixin
from .response import success_response
from rest_framework.decorators import action
from core.constants.soft_delete import SOFT_DELETE_MODE_PARAM


class SoftDeleteViewSet(viewsets.ModelViewSet):
    """
    SoftDeleteModel을 위한 공용 ViewSet

    Query Parameters:
    - soft_delete_mode:
        - 'deleted': 삭제된 데이터만 조회
        - 'all': 삭제된 데이터 포함 전체 조회
        - (없음): 살아있는 데이터만 조회 (기본값)
    """
    request: Request


    def get_queryset(self):
        if self.queryset is None:
            raise NotImplementedError("queryset attribute must be set.")

        mode = self.request.query_params.get(SOFT_DELETE_MODE_PARAM)
        return self.queryset.model.objects.for_mode(mode)


    # 복구(restore) 액션은 열지 않는다.
    #
    # 모든 뷰셋에 자동으로 붙어 18개 주소가 생겼는데 화면에는 되살리기 기능이
    # 없어 **한 번도 불린 적이 없었다.** 아무도 안 보는 채로 역할 검사 없이
    # 열려 있으면, 로그인만 하면 누구나 지운 직원·조직·채용대상자를 되살릴 수 있다.
    #
    # 기능 자체를 버린 것이 아니다. 데이터는 그대로이고 되살리는 수단도 그대로다 —
    # `objects.all_with_deleted()` 로 꺼내 `is_deleted = False` 로 저장하면 된다.
    # 끊은 것은 **인증만으로 들어오는 HTTP 입구**뿐이고, 화면이 필요해지는 날
    # 역할 검사와 감사 기록을 붙여 다시 연다.

    def perform_create(self, serializer):
        serializer.save(is_deleted=False)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        self.perform_destroy(instance)
        # **지운 것도 이력에 남는다.** 전이는 다 남는데 삭제만 안 탔다 —
        # 되살리기가 생긴 지금은 더 나쁘다. 되살릴지 판단하려면 왜 지웠는지를
        # 알아야 한다 (QA 발견 13번). 동반 삭제하는 뷰는 자기 자리에서 부른다.
        #
        # 여기서 늦게 들여온다 — `core` 가 `hr` 를 위에서 끌어오면 층이 뒤집히고
        # 앱 로딩 순서에 따라 순환 import 가 난다
        from hr.services import delete_audit

        delete_audit.record(request, instance)
        return success_response({'id': instance.pk}, 'Deleted successfully.')


class BaseCommonViewSet(PaginationMixin, RetrieveDetailSwitchMixin, SoftDeleteViewSet):
    """
    SoftDelete, 필터, list/retrieve별 serializer 및 prefetch/select 분기 공통 지원
    """
    FILTER_FIELDS = None
    list_serializer_class = None
    detail_serializer_class = None
    prefetch_detail = None  # ex: ('staffs', )
    select_detail = None  # ex: ('department', )

    # 🔹 각 ViewSet에서 덮어쓸 수 있는 정렬 기본값
    default_ordering: Optional[Sequence[str]] = None  # ex: ('country_code',)

    def paginate_queryset(self, queryset: QuerySet) -> Optional[list]:
        """
        DRF GenericAPIView 의 paginate_queryset을 오버라이드.
        실질적인 정책은 PaginationMixin.should_disable_pagination() 에서 관리.
        """
        if self.should_disable_pagination():
            return None
        # 여기서 super()는 SoftDeleteViewSet → ModelViewSet → GenericAPIView 로 이어짐
        # PyCharm도 이 체인은 인식 가능해서 경고 안 뜸
        return super().paginate_queryset(queryset)

    def apply_default_ordering(self, qs: QuerySet) -> QuerySet:
        """
        default_ordering 이 정의돼 있으면 이를 적용.
        (('code',) 또는 ['-created_at', 'id'] 같은 형태)
        """
        if self.default_ordering:
            # tuple/list 모두 지원
            return qs.order_by(*self.default_ordering)
        return qs

    def get_serializer_class(self):
        if self.should_use_detail():
            return self.detail_serializer_class or self.serializer_class
        return self.list_serializer_class or self.serializer_class

    def _apply_filters(self, qs: QuerySet) -> QuerySet:
        """선언된 필터만 건다"""
        filter_kwargs = self.get_filter_kwargs() if hasattr(self, 'get_filter_kwargs') else {}
        return qs.filter(**filter_kwargs) if filter_kwargs else qs

    def _apply_detail_joins(self, qs: QuerySet) -> QuerySet:
        """상세일 때만 붙인다 — 목록에 JOIN 을 달면 전원에 곱해진다"""
        if not (self.action == 'retrieve' or self.should_use_detail()):
            return qs
        if self.select_detail:
            names = self.select_detail
            qs = qs.select_related(*(names if isinstance(names, (list, tuple)) else [names]))
        if self.prefetch_detail:
            names = self.prefetch_detail
            qs = qs.prefetch_related(*(names if isinstance(names, (list, tuple)) else [names]))
        return qs

    def get_queryset(self):
        qs = super().get_queryset()
        qs = self._apply_filters(qs)
        qs = self._apply_detail_joins(qs)
        return self.apply_default_ordering(qs)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
        # return Response({
        #     "success": True,
        #     # "meta": {
        #     # },
        #     "results": serializer.data,
        # })


ALL_ROLES = ("hr", "rev", "apr", "sec", "ga")

class MasterDataViewSet(BaseCommonViewSet):
    """드롭다운이 쓰는 마스터. 모두가 읽고 HR 만 고친다"""
    allowed_roles = {
        "list": ALL_ROLES, "retrieve": ALL_ROLES,
        "*": ("hr",),
    }
