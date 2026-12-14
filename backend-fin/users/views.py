from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import QuerySet
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from core.views.response import success_response
from hr.models.common.audit import AuditEntry
from hr.models.employee.employee import Employee

from . import account_delete
from .auth import issue_tokens, refresh_owner_id
from . import tier as tier_svc

from .roles import actor_name_of, actor_role_of, assignable_roles, grantable_roles
from .models import UserProfile
from . import provision
from .serializers import (
    AccountActiveSerializer,
    TierAssignSerializer,
    AccountCreateSerializer,
    AccountEmployeeSerializer,
    AccountSerializer,
    LoginSerializer,
    LogoutSerializer,
    MeSerializer,
    PasswordChangeSerializer,
    RoleAssignSerializer,
)
from .throttles import LoginRateThrottle

User = get_user_model()


class ThrottledTokenObtainPairView(TokenObtainPairView):
    """
    SimplJWT 기본 로그인 뷰에 throttle 과 임시 비밀번호 기한 검사를 얹는다.

    기한 검사를 **여기**에 두는 이유 — 토큰이 나간 뒤에 막으면 이미 들어온
    것이다. 비밀번호가 맞아도 기한이 지났으면 토큰을 주지 않는다.
    """
    throttle_classes = [LoginRateThrottle]
    serializer_class = LoginSerializer


class MeView(APIView):
    """
    GET /users/me/ — 로그인한 사용자와 역할.

    화면 분기의 근거를 서버가 준다. 역할을 클라이언트가 고르면
    승인자 화면을 누구나 열 수 있다.

    역할이 없는 계정도 호출할 수 있어야 한다 — 「역할이 지정되지 않았습니다」를
    화면에 띄우려면 자기 상태를 물어볼 길이 있어야 한다.
    """
    open_with_temp_password = True
    permission_classes = [IsAuthenticated]
    serializer_class = MeSerializer  # drf-spectacular 가 스키마를 만들 근거

    def get(self, request: Request) -> Response:
        return success_response(MeSerializer(request.user).data)


class PasswordChangeView(APIView):
    """
    POST /users/password/ — 본인이 자기 비밀번호를 바꾼다.

    **역할을 보지 않는다.** 역할이 없는 계정도, 임시 비밀번호로 막 들어온
    계정도 여기는 지나야 한다 — 막으면 바꿀 길이 없어진다.
    """
    open_with_temp_password = True
    permission_classes = [IsAuthenticated]
    serializer_class = PasswordChangeSerializer

    def post(self, request: Request) -> Response:
        body = PasswordChangeSerializer(data=request.data)
        body.is_valid(raise_exception=True)

        provision.change_password(
            request.user,
            current=body.validated_data["current_password"],
            new=body.validated_data["new_password"],
        )
        # 결재가 아니라 **본인 계정 작업**이다. 역할을 받기 전에도 하는 일이라
        # 「본인」으로 남긴다. 무엇으로 바꿨는지는 적지 않는다 — 로그를 볼 수
        # 있는 사람이 남의 비밀번호를 알게 되면 바꾼 보람이 없다
        profile = getattr(request.user, "profile", None)
        AuditEntry.objects.create(
            actor_id=request.user.pk,
            actor_name=actor_name_of(request.user),
            actor_role=actor_role_of(
                request.user, default=AuditEntry.ActorRole.CANDIDATE,
            ),
            employee=getattr(profile, "employee", None),
            action="비밀번호 변경",
        )
        return success_response({"must_change_password": False, **issue_tokens(request.user)})


class LogoutView(APIView):
    open_with_temp_password = True
    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    def post(self, request: Request) -> Response:
        body = LogoutSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            token = RefreshToken(body.validated_data["refresh"])
        except TokenError as error:
            raise ValidationError({"refresh": str(error)}) from error
        if refresh_owner_id(token) != request.user.pk:
            raise PermissionDenied("자기 토큰만 로그아웃할 수 있습니다.")
        token.blacklist()
        return success_response({"logged_out": True})


class CanGrantRole(BasePermission):
    """
    역할 부여 권한 — **admin 이상**.

    줄 수 있는 역할이 하나도 없으면 이 화면 자체가 열리지 않는다. 등급이
    `user` 인 계정이 전부 여기 해당한다. 역할이 무엇이든(승인자라도) 등급이
    `user` 면 남에게 역할을 줄 수 없다 — 세우는 일은 등급의 일이다.
    """
    message = "역할을 부여할 권한이 없습니다."

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(grantable_roles(request.user))


class CanResetPassword(BasePermission):
    """
    남의 비밀번호를 다시 발급할 수 있는가 — **`super_admin` 이상**.

    등급 서열(`users/tier.py` 의 `RANK`)에서 2 이상이 셋이다 —
    **최고관리자 · 개발자 · 시스템관리자**. 관리자(`admin`, 1)는 제외다.

    역할은 보지 않는다. 비밀번호 재발급은 **그 계정으로 들어갈 수 있게 되는
    일**이라, 결재선의 어느 자리냐와 무관하다. HR 이라고 남의 계정에 들어갈 수
    있으면 안 된다.
    """
    message = "비밀번호를 재발급할 권한이 없습니다."

    def has_permission(self, request: Request, view: APIView) -> bool:
        return tier_svc.at_least(request.user, UserProfile.Tier.SUPER_ADMIN)


class CanGrantTier(BasePermission):
    """
    등급을 세울 수 있는가 — **자기보다 낮은 등급만** 줄 수 있다.

    master 가 super_admin 을, super_admin 이 admin 을 세운다. 같은 등급을 줄
    수 있으면 **권한이 스스로 번식해서** 한 번 샌 뒤로 바깥에서 몇 개인지 셀
    수 없다 (2026-10-15 결정).

    역할 부여(`CanGrantRole`)와 가르는 이유 — 역할은 결재선의 자리고 등급은
    그 자리를 전부 가지느냐다. 축이 다르면 문도 다르다.
    """
    message = "권한을 세울 자격이 없습니다."

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(tier_svc.grantable_tiers(request.user))


class Conflict(APIException):
    """이미 그렇게 되어 있어 할 수 없는 일. 틀린 요청(400)과 다르다"""
    status_code = status.HTTP_409_CONFLICT


_TIER_NAME = dict(UserProfile.Tier.choices)


def _audit(actor, action: str, detail: str) -> None:
    """권한·신원 변경은 반드시 남긴다 — 나중에 「누가 그랬나」에 답해야 한다"""
    AuditEntry.objects.create(
        actor_id=actor.pk,
        actor_name=actor_name_of(actor),
        actor_role=actor_role_of(actor),
        action=action,
        detail=detail,
    )


class AccountListView(APIView):
    """
    GET  /users/accounts/ — 역할 부여 대상 목록.
    POST /users/accounts/ — 접속 계정 발급.

    **계정을 만드는 문은 여기 하나다.** 전에는 `/users/auth/register/` 가 따로
    있었는데 권한 축이 달랐고(`is_staff`) 부르는 화면도 없었다. 문이 둘이면
    규칙이 갈라진다.

    발급과 역할 부여를 한 번에 한다 — 따로 두면 **역할 없는 접속 계정**이
    쌓인다. 모든 사원이 이 사이트에 들어올 필요도, 들어와서도 안 된다.
    """
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = AccountSerializer

    def post(self, request: Request) -> Response:
        body = AccountCreateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        role = body.validated_data["role"]

        # 남에게 줄 수 없는 역할은 계정과 함께라도 줄 수 없다.
        # 역할 부여(`RoleAssignView`)와 같은 기준을 쓴다
        if role not in grantable_roles(request.user):
            raise PermissionDenied(f"「{role}」 역할을 부여할 권한이 없습니다.")

        employee = Employee.objects.filter(pk=body.validated_data["employee_id"]).first()
        if employee is None:
            raise NotFound("없는 직원입니다.")

        user, temp_password = provision.create_account(
            employee, login_id=body.validated_data["login_id"], role=role,
        )
        _audit(
            request.user, "접속 계정 발급",
            f"{user.username} → {employee.employee_name} · 역할 {role}",
        )
        return Response(
            {
                "success": True,
                "message": "",
                "meta": {"count": 1},
                "results": {
                    **AccountSerializer(user).data,
                    # **이 한 번뿐이다.** 목록·조회에는 실리지 않는다
                    "temp_password": temp_password,
                    "temp_password_days": provision.TEMP_PASSWORD_DAYS,
                },
            },
            status=status.HTTP_201_CREATED,
        )

    def get(self, request: Request) -> Response:
        accounts = self._visible_to(request.user)
        return success_response(
            AccountSerializer(accounts, many=True).data, many=True,
        )

    @staticmethod
    def _visible_to(user) -> QuerySet:
        # `profile` 만으로는 모자란다 — 직렬화가 줄마다 employee 를 따로 읽는다(N+1)
        qs = User.objects.select_related("profile__employee").order_by("username")
        # **전부 보여 준다.** 전에는 윗등급을 목록에서 뺐는데, 그러면 최고관리자
        # 화면에서 **마스터 계정이 통째로 사라진다** — 「그 자리가 누구인지」를
        # 알 수 없고, 사람은 계정이 지워진 줄로 읽는다 (2026-10-15 보고).
        #
        # 못 바꾸는 줄은 **칸마다** 그렇게 그린다(`canManageAccount`). 보이는
        # 것과 바꿀 수 있는 것은 다른 문제다.
        return qs


class AccountEmployeeView(APIView):
    """
    PATCH /users/accounts/{id}/employee/ — 이 계정이 **누구인지** 정한다.

    계정 생성(`register/`)과 다른 일이다. 계정은 관리자가 만들고, 그 계정이
    회사의 누구인지는 HR 쪽이 안다 — 역할을 줄 수 있는 사람이 함께 정한다.
    """
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = AccountEmployeeSerializer

    def patch(self, request: Request, pk: int) -> Response:
        body = AccountEmployeeSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        employee_id = body.validated_data["employee_id"]

        target = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        tier_svc.require_can_manage(request.user, target)
        self._guard_not_system(target)
        employee = self._employee(employee_id, target)

        UserProfile.objects.update_or_create(
            user=target, defaults={"employee": employee},
        )
        # `select_related` 로 떠온 profile 이 캐시에 남아 있다 —
        # 비우지 않으면 응답이 방금 바꾼 값 대신 바꾸기 전 값을 싣는다
        target.refresh_from_db()
        _audit(
            request.user,
            "계정 직원 연결" if employee else "계정 직원 연결 해제",
            f"{target.username} → {employee.employee_name if employee else '없음'}",
        )
        return success_response(AccountSerializer(target).data)

    @staticmethod
    def _guard_not_system(target) -> None:
        """
        **시스템 관리자 계정은 직원과 연결하지 않는다.** (2026-10-11 결정)

        이유가 둘이다.

        1. **전권은 결재 체계 바깥이다.** 역할도 못 붙이는 계정인데
           (`RoleAssignView._guard`) 사람 이름만 붙으면, 화면에는 그 직원이
           모든 일을 할 수 있는 것처럼 보인다. 실제로 전권을 가진 것은
           사람이 아니라 그 계정이다.
        2. **한 직원은 계정 하나다**(`_employee`). 관리자 계정을 누군가에게
           붙여 두면 그 사람의 **진짜 업무 계정을 만들 수 없다** — 붙이려는
           순간 「이미 연결된 계정이 있다」로 막힌다.

        감사 이력의 행위자는 이 계정의 경우 로그인 아이디로 남는다. 그래야
        맞다 — 전권으로 한 일과 사람이 자기 역할로 한 일은 다른 일이다.
        """
        # **시스템 관리자만** 그렇다. admin · super_admin 은 사원이 등급을 받은 것이라
        # 역할도 사원도 있다 — 거기까지 막으면 전권자가 누구인지 알 수 없다
        if tier_svc.is_master(target):
            raise Conflict(
                "시스템 관리자 계정은 직원과 연결하지 않습니다. "
                "그 사람의 업무 계정을 따로 만들어 연결해 주세요."
            )

    @staticmethod
    def _employee(employee_id, target):
        if employee_id is None:
            return None
        employee = Employee.objects.filter(pk=employee_id).first()
        if employee is None:
            raise NotFound("없는 직원입니다.")
        # 한 사람이 계정 둘을 들면 감사 이력이 갈라진다 — 같은 사람의 행위가
        # 두 아이디로 남아 「이 사람이 무엇을 했나」에 답할 수 없다
        taken = UserProfile.objects.filter(employee=employee).exclude(user=target).first()
        if taken is not None:
            raise Conflict(f"{taken.user.username} 계정이 이미 이 직원과 연결돼 있습니다.")
        return employee


class RoleAssignView(APIView):
    """
    PATCH /users/accounts/{id}/role/ — 역할 부여·회수.

    **화면은 회수를 안 보여 준다** (2026-10-16). 역할을 떼면 로그인은 되는데
    아무 화면도 안 열리는 상태가 되고, 그건 **계정 잠그기**가 하는 일이다 —
    같은 일을 두 자리에서 하면 어느 쪽으로 했는지가 흩어진다.
    여기는 열어 둔다. 잘못 준 역할을 뗄 길이 아예 없으면 안 되기 때문이고,
    화면이 서버보다 좁은 것은 **일부러 그런 것**이다.

    누가 어떤 역할을 줄 수 있는지는 users/roles.py 의 GRANTABLE 하나로 정해진다.
    """
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = RoleAssignSerializer

    def patch(self, request: Request, pk: int) -> Response:
        body = RoleAssignSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        role = body.validated_data["role"]

        target = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        self._guard(request.user, target, role)
        self._guard_is_a_person(target, role)

        profile, _ = UserProfile.objects.update_or_create(
            user=target, defaults={"role": role},
        )
        # `select_related` 로 떠온 profile 이 캐시에 남아 있다 — 비우지 않으면
        # 응답이 바꾸기 전 역할을 싣고, 화면은 그걸로 행을 갈아 끼운다
        target.refresh_from_db()

        # ★ **자기 역할을 바꾼 것은 남기지 않는다** (2026-11-02 결정).
        #
        # 머리글의 역할 칸이 이 API 를 부른다 — 화면을 갈아 끼우려고 하루에도
        # 여러 번 누르는 자리라, 남기면 「역할 부여」 줄이 처리 이력을 뒤덮어
        # **남의 역할을 바꾼 진짜 기록이 묻힌다.**
        #
        # 대가는 있다. 결재 이력의 행위자 역할은 그때그때 읽은 값이므로
        # (`actor_role_of`), **언제 자리를 옮겼는지는 추적되지 않는다.**
        # 남을 바꾼 것은 그대로 남으므로 「누가 누구를 세웠나」는 남는다.
        if target.pk != request.user.pk:
            _audit(
                request.user,
                "역할 부여" if role else "역할 회수",
                f"{target.username} → {profile.get_role_display() if role else '없음'}",
            )

        return success_response(AccountSerializer(target).data)

    @staticmethod
    def _guard_is_a_person(target, role: str | None) -> None:
        """
        **역할은 직원에게 준다.** 계정만 있고 직원 행이 없으면 감사 이력의
        행위자가 「누구인지 모르는 로그인 아이디」로 남는다.

        회수(`role=None`)는 막지 않는다 — 막으면 잘못 준 역할을 뗄 수 없다.
        """
        if role is None:
            return
        profile = getattr(target, "profile", None)
        if profile is None or profile.employee_id is None:
            raise Conflict(
                "직원과 연결되지 않은 계정입니다. 먼저 이 계정이 누구인지 정해 주세요."
            )

    @staticmethod
    def _guard(actor, target, role: str | None) -> None:
        allowed = grantable_roles(actor)

        # 회수(role=None)는 부여 권한이 있으면 할 수 있다. 줄 수 있는 것을 거둘 수도 있어야 한다
        if role is not None and role not in allowed:
            raise PermissionDenied(f"「{role}」 역할을 부여할 권한이 없습니다.")

        # ★ **아래 검사들 앞에 「전권이면 통과」를 두지 않는다.** 전에 그 줄이
        #   맨 위에 있어서 admin 이 마스터의 역할도, 자기 역할도 바꿀 수 있었다
        #   (실측 2026-10-15 · 전부 200). 전체 권한은 「모든 역할을 가진다」는
        #   뜻이지 「누구든 건드린다」가 아니다.

        # ★ **자기 역할은 자기가 바꾼다** (2026-10-30 결정).
        #
        # 전에는 개발자만 빼고 막았다. 「낮춰서 스스로 잠긴다」가 이유였는데,
        # **역할로는 잠기지 않는다** — 이 화면을 여는 자격이 `grantable_roles`
        # 이고 그건 **등급이 정한다**(`admin` 이상이면 전부). 역할을 무엇으로
        # 바꾸든 등급이 그대로라 되돌릴 길이 늘 남는다.
        #
        # 막아 두니 막다른 길이 생겼다 — 관리자가 하나뿐인 배포에서 그 사람의
        # 역할이 `hr` 로 박히면, **「다른 관리자에게 요청」할 다른 관리자가
        # 없다.** 자리를 옮겨 다른 화면을 봐야 하는데 볼 수가 없었다.
        #
        # **등급(`TierAssignView`)은 여전히 자기 것을 못 바꾼다.** 그쪽은
        # 내리면 진짜로 잠기고, 되돌릴 사람이 자기뿐이면 셸로만 복구된다.
        # 두 축은 위험이 다르다.

        # 윗등급은 못 건드린다. 등급을 세우는 규칙(`TierAssignView._guard`)과
        # 같은 결이다 — 관리자가 최고관리자를, 최고관리자가 마스터를 못 바꾼다
        tier_svc.require_can_manage(actor, target)

        # ★ **자격 검사 뒤에 온다.** 먼저 두면 관리자가 최고관리자를 건드릴 때
        #   「역할이 안 맞는다」가 나간다 — 진짜 이유는 「윗권한」이다.
        #
        # **받는 쪽 권한이 줄 수 있는 역할을 정한다.** 「전체」는 최고관리자 ·
        # 개발자 줄에만 붙고, 시스템 관리자 줄에는 **아무것도 안 붙는다**
        target_tier = tier_svc.tier_of(target)
        if role is not None and role not in assignable_roles(target_tier):
            # 빈 목록인 자리(시스템 관리자)는 **이유가 다르다** - 「이 역할이
            # 안 맞는다」가 아니라 「여기는 업무를 보는 자리가 아니다」다
            why = ("" if assignable_roles(target_tier)
                   else " 그 자리는 업무를 보는 자리가 아닙니다.")
            raise PermissionDenied(
                f"「{UserProfile.Role(role).label}」 역할은 "
                f"{_TIER_NAME[target_tier]} 권한에 줄 수 없습니다.{why}",
            )

        # **등급이 높다고 역할을 막지 않는다.** 전에는 「admin 이상은 모든
        # 역할을 가지니 붙여도 안 바뀐다」며 막았는데, 역할은 여전히 일을
        # 한다 — 감사 이력의 행위자 역할로 남고(`actor_role_of`), 등급을
        # 내리면 그게 남는 자리다. 두 축은 독립이다 (2026-10-16).


class TierAssignView(APIView):
    """
    PATCH /users/accounts/{id}/tier/ — 등급을 세운다.

    **등급은 역할이 아니다.** 역할은 결재선의 자리 하나(승인자 · 검토자 · HR ·
    보안 · 총무)이고, 등급은 그 자리들을 **전부 가지느냐**다. admin 이상이
    모든 역할을 가진다.

        시스템 관리자       Django admin(`/admin/`)까지 열린다. 하나만 둔다
        최고관리자 · 개발자  앱 안에서 모든 역할. **서열이 같다**
        관리자             앱 안에서 모든 역할
        일반사용자          받은 역할 하나만

    **자기보다 낮은 등급만 준다**(`CanGrantTier`). 같은 등급을 줄 수 있으면
    권한이 스스로 번식해서, 한 번 샌 뒤로 바깥에서 몇 개인지 셀 수 없고
    거두려 해도 어디서부터인지 모른다.

    `/admin/` 문은 `is_staff` 가 가르는 다른 축이다. 거기로 들어가면 업무
    규칙도 감사 기록도 지나지 않고 표를 직접 고치므로, **시스템 관리자
    하나만** 그 불리언을 받는다 (`tier.set_tier`).
    """
    permission_classes = [IsAuthenticated, CanGrantTier]
    serializer_class = TierAssignSerializer

    def patch(self, request: Request, pk: int) -> Response:
        body = TierAssignSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        tier = body.validated_data["tier"]

        target = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        self._guard(request.user, target, tier)

        before = tier_svc.tier_of(target)
        if before == tier:
            raise Conflict("이미 그 권한입니다.")

        tier_svc.set_tier(target, tier)

        _audit(
            request.user, "권한 변경",
            f"{target.username} · {_TIER_NAME[before]} → {_TIER_NAME[tier]}",
        )
        return success_response(AccountSerializer(target).data)

    @staticmethod
    def _guard(actor, target, tier: str) -> None:
        # 자기 것을 자기가 내리면 그 순간 스스로 잠긴다. 되돌릴 사람이 자기뿐이면
        # 셸로만 복구된다 — 역할 부여가 자기 역할을 막는 것과 같은 이유다
        if actor.pk == target.pk:
            raise PermissionDenied(
                "자기 권한은 바꿀 수 없습니다. 다른 관리자에게 요청해 주세요.",
            )

        # 자기보다 낮은 등급만. `CanGrantTier` 는 「줄 수 있는 게 하나라도
        # 있나」만 보므로, **어느 등급인지**는 여기서 본다
        allowed = tier_svc.grantable_tiers(actor)
        if tier not in allowed:
            raise PermissionDenied(
                f"「{_TIER_NAME[tier]}」 권한을 세울 자격이 없습니다. "
                "자기보다 낮은 권한만 줄 수 있습니다.",
            )

        # 윗단은 못 건드린다. 위 검사는 **주는 등급**만 보므로, super_admin 이
        # master 를 user 로 내리는 길이 거기서는 열려 있다.
        #
        # **같은 등급은 허용한다.** 막으면 잘못 세운 master 가 영영 안 내려간다 —
        # 위 검사가 「자기보다 낮은 등급만 준다」라 아무도 master 를 못 만들고,
        # 여기까지 막으면 아무도 못 지운다. 내리는 것은 권한을 **늘리지 않으므로**
        # 번식 걱정이 없다 (2026-10-15).
        tier_svc.require_can_manage(actor, target)

        # master 가 0 이 되면 **아무도 다시 세울 수 없다.** 위의 「자기 것은 못
        # 바꾼다」가 이미 막지만(마지막 하나는 자기 자신뿐이다) 그물로 남겨 둔다
        if (
            tier_svc.tier_of(target) == UserProfile.Tier.SYSTEM_ADMIN
            and UserProfile.objects.filter(
                tier=UserProfile.Tier.SYSTEM_ADMIN,
            ).count() <= 1
        ):
            raise Conflict(
                "마지막 시스템 관리자 계정입니다. "
                "먼저 다른 계정을 시스템 관리자로 세워 주세요.",
            )

        if tier != UserProfile.Tier.USER and not target.is_active:
            # 잠긴 계정을 올리면 「권한은 있는데 못 들어오는」 상태가 된다
            raise Conflict("잠긴 계정입니다. 먼저 계정을 열어 주세요.")


class PasswordResetView(APIView):
    """
    POST /users/accounts/{id}/password/reset/ — **남의 비밀번호를 다시 발급한다.**

    본인이 바꾸는 길(`PasswordChangeView`)과 반대 방향이다 — 현재 비밀번호를
    묻지 않는다. **잊어버린 사람을 구하는 길**이라 물으면 쓸 수가 없다.

    그래서 **누가 눌렀는지가 유일한 방어선**이다. 등급을 높게 잡는다 —
    최고관리자 · 개발자 · 시스템관리자(`super_admin` 이상). 역할은 안 본다.
    HR 이라고 남의 계정에 들어갈 수 있으면 안 된다.

    원문은 **이 응답 한 번뿐**이다. 이력에도 남기지 않는다 — 이력을 볼 수
    있는 사람이 곧 그 계정을 쓸 수 있게 되면 등급을 높인 보람이 없다.
    """
    permission_classes = [IsAuthenticated, CanResetPassword]

    def post(self, request: Request, pk: int) -> Response:
        user = User.objects.filter(pk=pk).first()
        if user is None:
            raise NotFound("없는 계정입니다.")
        tier_svc.require_can_manage(request.user, user)

        password = provision.reset_password(user, by=request.user)
        return success_response({
            "username": user.username,
            # **이 한 번뿐이다.** 목록·조회에는 실리지 않는다
            "temp_password": password,
            "temp_password_days": provision.TEMP_PASSWORD_DAYS,
        })


class AccountActiveView(APIView):
    """
    PATCH /users/accounts/{id}/active/ — 계정을 잠그거나 다시 연다.

    **지우지 않는다.** 퇴사·휴직은 「지우는 일」이 아니라 「잠그는 일」이다.
    잘못 잠갔으면 되돌릴 수 있어야 하고, 재입사하면 **같은 계정을 다시 연다** —
    재채용이 같은 `Employee` 행을 그대로 쓰는 것과 같은 이유다
    (PERMISSION_MATRIX 2.10).

    **직원 연결과 역할을 건드리지 않는다.** 끊으면 다시 열었을 때 「역할은
    있는데 누구인지 모르는 계정」이 된다 — 1.7 이 막으려던 바로 그 상태다.
    그래서 한 직원에게 둘째 계정을 새로 만드는 길은 여전히 막혀 있고, 그게 맞다.
    다시 여는 것이 답이기 때문이다.

    잠그면 **다음 요청부터** 막힌다. SimpleJWT 가 요청마다 사용자를 다시 읽어
    `is_active` 를 보므로, 남은 액세스 토큰 30분을 기다리지 않는다. 리프레시는
    여전히 돌지만 그렇게 받은 액세스 토큰도 같은 자리에서 거절된다.
    """
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = AccountActiveSerializer

    def patch(self, request: Request, pk: int) -> Response:
        body = AccountActiveSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        is_active = body.validated_data["is_active"]
        reason = body.validated_data["reason"].strip()
        if not reason:
            raise ValidationError({"reason": "사유를 적어 주세요."})

        target = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        self._guard(request.user, target)

        if target.is_active == is_active:
            raise Conflict("이미 그 상태입니다.")

        target.is_active = is_active
        target.save(update_fields=["is_active"])

        _audit(
            request.user,
            "계정 다시 열기" if is_active else "계정 잠금",
            f"{target.username} · {reason}",
        )
        return success_response(AccountSerializer(target).data)

    @staticmethod
    def _guard(actor, target) -> None:
        # 스스로 잠그면 아무도 못 푼다. 자기 역할을 자기가 못 바꾸는 것과 같은 이유
        if actor.pk == target.pk:
            raise PermissionDenied("자기 계정은 잠글 수 없습니다. 다른 관리자에게 요청해 주세요.")
        tier_svc.require_can_manage(actor, target)
        # **마지막 열쇠 하나만** 막는다. 전에는 전체 권한(admin 이상) 전부를
        # 막았는데, 그러면 퇴사한 관리자 계정도 못 잠근다 — 잠그는 일이 가장
        # 흔한 대상이 바로 그쪽이다. 윗등급은 `_guard` 위쪽이 이미 막는다
        if tier_svc.is_master(target):
            raise PermissionDenied("시스템 관리자 계정은 잠글 수 없습니다.")


class AccountDeleteView(APIView):
    """
    DELETE /users/accounts/{id}/ — 계정을 지운다.

    **치우는 자리다.** 퇴사·이직은 잠금이고(`AccountActiveView`), 여기는
    주소를 틀리게 적어 발급한 것처럼 **애초에 없었어야 할 계정**을 없앤다.

    사원은 그대로 남는다 — `User` 와 FK 가 없다. 역할·연결(`UserProfile`)만
    따라 사라진다. 무엇이 막고 무엇이 끊기는지는 `account_delete` 에 있다.
    """
    permission_classes = [IsAuthenticated, CanGrantRole]

    def delete(self, request: Request, pk: int) -> Response:
        target = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        # 지우기 전에 읽어 둔다 — 지운 뒤에는 누구였는지 물을 곳이 없다
        who = getattr(getattr(target, "profile", None), "employee", None)
        said = f"{target.username}{f' · {who}' if who else ''}"

        with transaction.atomic():
            cleared = account_delete.delete_account(request.user, target)
            _audit(request.user, "계정 삭제", f"{said} · 끊은 칸 {cleared}개")

        return success_response({"id": pk, "cleared": cleared}, "Deleted successfully.")
