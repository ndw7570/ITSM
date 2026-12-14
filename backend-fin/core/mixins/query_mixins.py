from typing import Any, Dict
from rest_framework.request import Request
from rest_framework.viewsets import ViewSetMixin
from rest_framework.exceptions import ValidationError
from core.constants.filters import EXCLUDE_FROM_STRICT_CHECK, DETAIL_PARAM

class RetrieveDetailSwitchMixin:
    """
    - self.action / ?detail=true 를 보고 상세 응답 여부 판단
    - 허용되지 않은 쿼리 파라미터를 400으로 거부
      (filterset_class 가 있으면 그 필터 목록, 없으면 FILTER_FIELDS 기준)
    """
    request: Request
    action: ViewSetMixin
    FILTER_FIELDS: dict = {}
    STRICT_QUERY_PARAMS: bool = True # 기본은 False 권장 (유연성)

    # 페이징, 정렬 등 DRF 기본 파라미터는 에러 검사에서 제외해야 함
    EXCLUDE_FROM_STRICT_CHECK = EXCLUDE_FROM_STRICT_CHECK

    def should_use_detail(self) -> bool:
        """
        상세 응답(detail_serializer_class + select/prefetch) 사용 여부.

        단건 조회이거나 ?detail=true 를 명시했을 때만 True.
        필터 파라미터 유무와는 무관하다 — 필터를 늘려도 응답 구조가 바뀌지 않도록.
        """
        if self.action == 'retrieve':
            return True
        return self.request.query_params.get(DETAIL_PARAM, '').lower() in ('true', '1')

    def get_allowed_query_params(self) -> set:
        """
        검색 조건으로 허용된 파라미터 이름.

        filterset_class 를 쓰는 뷰셋은 FilterSet 이 선언한 필터가 곧 허용 목록이 된다.
        필터를 추가하면 허용 목록이 자동으로 따라오므로 손으로 맞출 필요가 없다.
        """
        filterset_class = getattr(self, 'filterset_class', None)
        if filterset_class is not None:
            return set(filterset_class.base_filters)
        return set(self.FILTER_FIELDS or {})

    def check_query_params(self) -> None:
        """선언되지 않은 쿼리 파라미터는 400으로 거부한다. (docs/ARCHITECTURE.md 2.2 원칙 A)"""
        if not self.STRICT_QUERY_PARAMS:
            return

        unknown_keys = (
            set(self.request.query_params)
            - self.get_allowed_query_params()
            - set(self.EXCLUDE_FROM_STRICT_CHECK)
        )
        if unknown_keys:
            raise ValidationError(
                f"허용되지 않은 검색 조건입니다: {', '.join(sorted(unknown_keys))}"
            )

    def get_filter_kwargs(self) -> Dict[str, Any]:
        request: Request = self.request

        self.check_query_params()

        # filterset_class 를 쓰는 뷰셋의 실제 필터링은 DjangoFilterBackend 가 수행한다
        if getattr(self, 'filterset_class', None) is not None:
            return {}

        result = {}
        for param, lookup in (self.FILTER_FIELDS or {}).items():
            if isinstance(lookup, str) and lookup.endswith('__in'):
                values = request.query_params.getlist(param)
                if values:
                    result[lookup] = values
            elif isinstance(lookup, str):
                value = request.query_params.get(param)
                if value:
                    if lookup.endswith('__isnull'):
                        value = value.lower() == 'true'
                    result[lookup] = value
        return result