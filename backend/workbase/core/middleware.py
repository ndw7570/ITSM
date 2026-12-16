from django.http import JsonResponse

from workbase import conf

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})

SYSTEM_ADMIN_WRITE_DENIED = (
    "시스템 관리자 계정은 권한 부여와 조회만 할 수 있습니다. "
    "업무는 본인 계정으로 처리해 주세요."
)
PASSWORD_CHANGE_REQUIRED = "임시 비밀번호입니다. 먼저 비밀번호를 바꿔 주세요."


def request_user(request):
    from workbase.accounts.authentication import PlatformJWTAuthentication

    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return user
    try:
        found = PlatformJWTAuthentication().authenticate(request)
    except Exception:
        return None
    return found[0] if found else None


def must_change_password(user) -> bool:
    profile = getattr(user, "profile", None)
    return bool(profile and profile.must_change_password)


class AccountGuardMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        denied = self.denial(request)
        if denied is not None:
            return denied
        return self.get_response(request)

    def denial(self, request):
        from workbase.accounts.tier import is_master

        path = request.path
        if path.startswith(tuple(conf.setting("PASSWORD_CHANGE_OPEN_PREFIXES"))):
            return None
        user = request_user(request)
        if user is None:
            return None
        if must_change_password(user):
            return JsonResponse(
                {"detail": PASSWORD_CHANGE_REQUIRED, "code": "password_change_required"},
                status=403,
            )
        writes = request.method not in SAFE_METHODS
        if writes and is_master(user) and not path.startswith(tuple(conf.setting("OPEN_WRITE_PREFIXES"))):
            return JsonResponse({"detail": SYSTEM_ADMIN_WRITE_DENIED}, status=403)
        return None
