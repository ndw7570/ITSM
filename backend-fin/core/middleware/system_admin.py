 """
시스템 계정은 **업무를 고치지 않는다** (2026-11-02 결정).

전에는 정책만 있고 **막지는 않았다.** `has_role()` 이 `admin` 이상을 전부
통과시키므로(`users/roles.py`) 시스템 관리자도 링크 발급 · 승인 · 확정이
그대로 됐다. 「업무를 보는 자리가 아니다」라고 문서에만 적어 둔 상태였다.

    권한 부여       할 수 있다  ← 이 계정이 하라고 있는 일
    모든 조회       할 수 있다  ← 절차를 볼 수는 있어야 운영이 된다
    그 밖의 쓰기    **막는다**

왜 여기서 막나 — **뷰마다 `permission_classes` 를 적는 저장소**라 DRF 전역
권한(`DEFAULT_PERMISSION_CLASSES`)은 뷰가 지정하는 순간 덮어쓰인다. 쓰기를
하나라도 빠뜨리면 그 자리만 열린 채 남고, 빠뜨린 줄은 눈에 안 띈다.
**들어오는 길목 하나**에서 메서드로 가르는 쪽이 샐 구멍이 없다.

왜 등급을 내리지 않나 — 내리면 Django admin(`is_staff`)과 등급 세우기까지
닫힌다. 이 계정이 **하라고 있는 일**이 바로 그것이다.
→ `docs/PERMISSION_TIERS.md` 4-1
"""
from django.http import JsonResponse
from rest_framework_simplejwt.authentication import JWTAuthentication

from users import tier as tier_svc
from users.models import UserProfile

#: 읽기. 이 계정도 절차를 볼 수는 있어야 운영이 된다
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})

#: 쓰기를 열어 두는 길.
#:
#: ``/users/`` 아래는 **계정과 인증뿐이다**(`users/urls.py`) - 등급 세우기 ·
#: 역할 부여 · 계정 발급 · 잠그기 · 사원 연결 · 본인 비밀번호. 전부 이 계정이
#: 하라고 있는 일이다. ★ 업무 쓰기를 ``/users/`` 밑에 두면 이 문이 샌다.
#:
#: ``/admin`` 은 **체계를 운영하는 자리 그 자체**라 막지 않는다. 거기서 한 일은
#: Django 가 `LogEntry` 로 남긴다.
OPEN_PREFIXES = ("/users/", "/admin")

WHY = (
    "시스템 관리자 계정은 권한 부여와 조회만 할 수 있습니다. "
    "업무는 본인 계정(최고관리자 · 개발자)으로 처리해 주세요."
)


def _is_system_admin(request) -> bool:
    """
    세션(Django admin)과 JWT(앱) 둘 다 본다.

    미들웨어는 DRF 인증보다 **먼저** 돌아 `request.user` 가 아직 비어 있다.
    토큰을 여기서 한 번 더 푸는 값을 치르더라도, 막는 자리가 하나인 편이 낫다.
    """
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        try:
            got = JWTAuthentication().authenticate(request)
        except Exception:
            # 토큰이 썩었으면 **여기서 판정하지 않는다** - 401 은 DRF 가 낸다.
            # 여기서 막으면 「권한 없음」이 되어 다시 로그인하라는 말이 안 나간다
            return False
        if got is None:
            return False
        user = got[0]

    return tier_svc.tier_of(user) == UserProfile.Tier.SYSTEM_ADMIN


class SystemAdminReadOnlyMiddleware:
    """시스템 계정의 업무 쓰기를 길목에서 막는다"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            request.method not in SAFE_METHODS
            and not request.path.startswith(OPEN_PREFIXES)
            and _is_system_admin(request)
        ):
            # 화면이 그대로 띄우는 문구다(`messageOf` 가 `detail` 을 읽는다)
            return JsonResponse({"detail": WHY}, status=403)

        return self.get_response(request)
