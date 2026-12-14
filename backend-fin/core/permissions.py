"""
역할 기반 권한.

**기본은 막는 것이고, 뷰가 열어 준다.** (`PERMISSION_MATRIX.md` 2절 규칙 5)

반대로 하면 — 필요한 곳에만 퍼미션을 붙이면 — 새 뷰가 무방비로 태어나고,
빠뜨려도 아무도 모른다. 권한은 **빠뜨렸을 때 닫히는 쪽**이 기본값이어야 한다.
`readonly.py` 를 한 파일로 모은 것과 같은 이유다.

여는 법은 뷰에 `allowed_roles` 를 선언하는 것 하나뿐이다.

    class PositionViewSet(BaseCommonViewSet):
        allowed_roles = {"list": ALL_ROLES, "retrieve": ALL_ROLES, "*": ("hr",)}

키는 ViewSet 이면 `action`(`list` · `create` · 커스텀 액션명), 그 밖의 APIView 면
HTTP 메서드 소문자(`get` · `post` · `patch`)다. `*` 는 나머지 전부.
"""
from rest_framework.permissions import BasePermission

from users.roles import has_role

# 로그인한 모든 역할. 조회를 전 역할에 열어 두는 자리에 쓴다 —
# 드롭다운이 조직·직책을 읽기 때문에 하나라도 막으면 화면이 빈다
ALL_ROLES = ("hr", "rev", "apr", "sec", "ga")

# 아무도 못 지나간다. 「아직 역할을 못 정했다」를 열어 두는 것으로 때우지 않기 위해 둔다
NO_ONE: tuple[str, ...] = ()


class HasRole(BasePermission):
    """
    `DEFAULT_PERMISSION_CLASSES` 에 들어간다. 선언 없는 뷰는 통과하지 못한다.

    역할이 없는 계정도 막힌다 — 로그인은 됐지만 아직 역할을 못 받은 계정이다.
    열어 주면 그 계정이 전 직원 인사정보를 읽는다.
    """

    message = "이 동작을 할 권한이 없습니다."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return False
        table = getattr(view, "allowed_roles", None)
        if not table:
            # 선언을 빠뜨린 뷰. 열어 주면 빠뜨린 것을 영영 모른다.
            # superuser 도 막는다 — 선언을 빠뜨린 것은 개발 실수이지 권한 문제가 아니고,
            # 전권 계정이 지나가 버리면 빠뜨린 것을 영영 모른다
            return False

        # superuser 가 통과하는 규칙은 has_role 안에 있다 — 여기서 또 가르지 않는다
        return has_role(user, self._allowed(table, view, request))

    @staticmethod
    def _allowed(table: dict, view, request) -> tuple[str, ...]:
        """ViewSet 은 action, 그 밖의 APIView 는 HTTP 메서드로 찾는다"""
        key = getattr(view, "action", None) or request.method.lower()
        if key in table:
            return table[key]
        return table.get("*", NO_ONE)
