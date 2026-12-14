from django.core.exceptions import ImproperlyConfigured
from rest_framework import serializers

# 「붙지 않았다」와 「붙었는데 비어 있다」를 가르는 표식.
# None 으로는 구분할 수 없다 — 이력이 없는 사람의 입사일도 None 이다.
_MISSING = object()


class AnnotatedDateField(serializers.DateField):
    """
    쿼리셋에 annotate 되어 있을 때만 값이 들어오는 읽기 전용 일자 필드.

    입·퇴사 일자는 `employee` 가 아니라 `employment_event` 에 있다.
    뷰셋이 `annotate_employment_dates` 를 부르지 않으면 이 칸이 비는데, 예전에는
    조용히 `None` 을 돌려줬다 — **전 직원 일자가 null 로 나가도 에러가 안 난다.**
    「이 회사는 입사일을 안 적나」로 보이고 원인이 응답 어디에도 없다.

    빠뜨린 것은 프로그래밍 실수다. 터뜨린다 — 개발과 테스트에서 잡히고,
    운영에 조용히 나가지 않는다.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault('read_only', True)
        super().__init__(**kwargs)

    def get_attribute(self, instance):
        name = self.source_attrs[0]
        value = getattr(instance, name, _MISSING)
        if value is _MISSING:
            raise ImproperlyConfigured(
                f"`{name}` 은(는) annotate 로만 채워지는 칸인데 쿼리셋에 붙어 있지 "
                f"않습니다. 뷰셋의 get_queryset() 에서 "
                f"annotate_employment_dates() 를 부르세요 "
                f"(hr/services/employment_status.py)."
            )
        return value
