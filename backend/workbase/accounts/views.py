from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from workbase import conf
from workbase.accounts import deletion, provision
from workbase.accounts import tier as tier_svc
from workbase.accounts.authentication import revoke_sessions
from workbase.accounts.models import UserProfile
from workbase.accounts.roles import assignable_roles, grantable_roles
from workbase.accounts.serializers import (
    AccountActiveSerializer,
    AccountCreateSerializer,
    AccountProfileSerializer,
    AccountSerializer,
    LoginSerializer,
    MeSerializer,
    PasswordChangeSerializer,
    RoleAssignSerializer,
    TierAssignSerializer,
)
from workbase.accounts.throttles import LoginRateThrottle
from workbase.audit.service import record
from workbase.core.responses import success_response

User = get_user_model()


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT


class CanGrantRole(BasePermission):
    message = "계정을 관리할 권한이 없습니다."

    def has_permission(self, request, view) -> bool:
        return bool(grantable_roles(request.user))


class CanResetPassword(BasePermission):
    message = "비밀번호를 재발급할 권한이 없습니다."

    def has_permission(self, request, view) -> bool:
        return tier_svc.at_least(request.user, UserProfile.Tier.SUPER_ADMIN)


class CanGrantTier(BasePermission):
    message = "권한을 세울 자격이 없습니다."

    def has_permission(self, request, view) -> bool:
        return bool(tier_svc.grantable_tiers(request.user))


def account_target(pk: int):
    return get_object_or_404(User.objects.select_related("profile"), pk=pk)


def guard_not_higher(actor, target, what: str) -> None:
    if tier_svc.outranks(target, actor):
        raise PermissionDenied(f"자기보다 높은 권한의 계정은 {what} 수 없습니다.")


def fresh_tokens(user) -> dict:
    refresh = LoginSerializer.get_token(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


class LoginView(TokenObtainPairView):
    throttle_classes = [LoginRateThrottle]
    serializer_class = LoginSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = MeSerializer

    def get(self, request):
        return success_response(MeSerializer(request.user).data)


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PasswordChangeSerializer

    def post(self, request):
        body = PasswordChangeSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        provision.change_password(
            request.user,
            current=body.validated_data["current_password"],
            new=body.validated_data["new_password"],
        )
        request.user.refresh_from_db()
        return success_response({"must_change_password": False, "tokens": fresh_tokens(request.user)})


class AccountListView(APIView):
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = AccountSerializer

    def get(self, request):
        accounts = User.objects.select_related("profile").order_by("username")
        return success_response(AccountSerializer(accounts, many=True).data, many=True)

    def post(self, request):
        body = AccountCreateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        if data["role"] not in grantable_roles(request.user):
            raise PermissionDenied(f"「{conf.role_label(data['role'])}」 역할을 부여할 권한이 없습니다.")
        with transaction.atomic():
            user, temp_password = provision.create_account(
                login_id=data["login_id"], display_name=data["display_name"],
                role=data["role"], email=data.get("email", ""),
            )
            record(request.user, "접속 계정 발급", f"{user.username} · 역할 {data['role']}",
                   target_type="account", target_id=user.pk)
        return success_response(
            {**AccountSerializer(user).data, "temp_password": temp_password,
             "temp_password_days": provision.temp_password_days()},
            status=status.HTTP_201_CREATED,
        )


class AccountProfileView(APIView):
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = AccountProfileSerializer

    def patch(self, request, pk: int):
        body = AccountProfileSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        target = account_target(pk)
        guard_not_higher(request.user, target, "고칠")
        name = body.validated_data["display_name"].strip()
        with transaction.atomic():
            UserProfile.objects.update_or_create(user=target, defaults={"display_name": name})
            record(request.user, "계정 실명 변경", f"{target.username} → {name}",
                   target_type="account", target_id=target.pk)
        target.refresh_from_db()
        return success_response(AccountSerializer(target).data)


class RoleAssignView(APIView):
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = RoleAssignSerializer

    def patch(self, request, pk: int):
        body = RoleAssignSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        role = body.validated_data["role"]
        target = account_target(pk)
        self.guard(request.user, target, role)
        with transaction.atomic():
            UserProfile.objects.update_or_create(user=target, defaults={"role": role})
            if target.pk != request.user.pk:
                record(request.user, "역할 부여" if role else "역할 회수",
                       f"{target.username} → {conf.role_label(role) if role else '없음'}",
                       target_type="account", target_id=target.pk)
        target.refresh_from_db()
        return success_response(AccountSerializer(target).data)

    @staticmethod
    def guard(actor, target, role: str | None) -> None:
        if role is not None and role not in grantable_roles(actor):
            raise PermissionDenied(f"「{conf.role_label(role)}」 역할을 부여할 권한이 없습니다.")
        guard_not_higher(actor, target, "바꿀")
        target_tier = tier_svc.tier_of(target)
        if role is not None and role not in assignable_roles(target_tier):
            raise PermissionDenied(
                f"{tier_svc.TIER_LABEL[target_tier]} 계정에는 역할을 줄 수 없습니다.",
            )


class TierAssignView(APIView):
    permission_classes = [IsAuthenticated, CanGrantTier]
    serializer_class = TierAssignSerializer

    def patch(self, request, pk: int):
        body = TierAssignSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        tier = body.validated_data["tier"]
        target = account_target(pk)
        self.guard(request.user, target, tier)
        before = tier_svc.tier_of(target)
        if before == tier:
            raise Conflict("이미 그 권한입니다.")
        with transaction.atomic():
            tier_svc.set_tier(target, tier)
            record(request.user, "권한 변경",
                   f"{target.username} · {tier_svc.TIER_LABEL[before]} → {tier_svc.TIER_LABEL[tier]}",
                   target_type="account", target_id=target.pk)
        target.refresh_from_db()
        return success_response(AccountSerializer(target).data)

    @staticmethod
    def guard(actor, target, tier: str) -> None:
        if actor.pk == target.pk:
            raise PermissionDenied("자기 권한은 바꿀 수 없습니다. 다른 관리자에게 요청해 주세요.")
        if tier not in tier_svc.grantable_tiers(actor):
            raise PermissionDenied(
                f"「{tier_svc.TIER_LABEL[tier]}」 권한을 세울 자격이 없습니다. 자기보다 낮은 권한만 줄 수 있습니다.",
            )
        guard_not_higher(actor, target, "바꿀")
        if tier_svc.is_master(target) and tier_svc.system_admin_count() <= 1:
            raise Conflict("마지막 시스템 관리자 계정입니다. 먼저 다른 계정을 시스템 관리자로 세워 주세요.")
        if tier != UserProfile.Tier.USER and not target.is_active:
            raise Conflict("잠긴 계정입니다. 먼저 계정을 열어 주세요.")


class PasswordResetView(APIView):
    permission_classes = [IsAuthenticated, CanResetPassword]

    def post(self, request, pk: int):
        target = account_target(pk)
        password = provision.reset_password(target, by=request.user)
        return success_response({
            "username": target.username,
            "temp_password": password,
            "temp_password_days": provision.temp_password_days(),
        })


class AccountActiveView(APIView):
    permission_classes = [IsAuthenticated, CanGrantRole]
    serializer_class = AccountActiveSerializer

    def patch(self, request, pk: int):
        body = AccountActiveSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        is_active = body.validated_data["is_active"]
        reason = body.validated_data["reason"].strip()
        if not reason:
            raise ValidationError({"reason": "사유를 적어 주세요."})
        target = account_target(pk)
        self.guard(request.user, target)
        if target.is_active == is_active:
            raise Conflict("이미 그 상태입니다.")
        with transaction.atomic():
            target.is_active = is_active
            target.save(update_fields=["is_active"])
            if not is_active:
                revoke_sessions(target)
            record(request.user, "계정 다시 열기" if is_active else "계정 잠금",
                   f"{target.username} · {reason}", target_type="account", target_id=target.pk)
        return success_response(AccountSerializer(target).data)

    @staticmethod
    def guard(actor, target) -> None:
        if actor.pk == target.pk:
            raise PermissionDenied("자기 계정은 잠글 수 없습니다. 다른 관리자에게 요청해 주세요.")
        if tier_svc.is_master(target):
            raise PermissionDenied("시스템 관리자 계정은 잠글 수 없습니다.")
        guard_not_higher(actor, target, "잠글")


class AccountDeleteView(APIView):
    permission_classes = [IsAuthenticated, CanGrantRole]

    def delete(self, request, pk: int):
        target = account_target(pk)
        said = target.username
        with transaction.atomic():
            cleared = deletion.delete_account(request.user, target)
            record(request.user, "계정 삭제", f"{said} · 끊은 칸 {cleared}개",
                   target_type="account", target_id=pk)
        return success_response({"id": pk, "cleared": cleared}, "Deleted successfully.")
