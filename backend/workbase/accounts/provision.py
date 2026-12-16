import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from workbase import conf
from workbase.accounts import tier
from workbase.accounts.authentication import revoke_sessions
from workbase.accounts.models import UserProfile
from workbase.accounts.roles import is_known_role
from workbase.audit.models import ACTOR_SELF, ACTOR_SYSTEM
from workbase.audit.service import record

User = get_user_model()

UNAMBIGUOUS_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"


def temp_password_days() -> int:
    return conf.setting("TEMP_PASSWORD_DAYS")


def make_temp_password() -> str:
    length = conf.setting("TEMP_PASSWORD_LENGTH")
    return "".join(secrets.choice(UNAMBIGUOUS_ALPHABET) for _ in range(length))


def temp_password_deadline():
    return timezone.now() + timedelta(days=temp_password_days())


def guard_login_id(login_id: str) -> str:
    login_id = (login_id or "").strip()
    if not login_id:
        raise ValidationError({"login_id": "로그인 ID 를 입력해 주세요."})
    if User.objects.filter(username__iexact=login_id).exists():
        raise ValidationError({"login_id": "이미 있는 로그인 ID 입니다."})
    return login_id


def guard_password(password: str, user) -> None:
    try:
        validate_password(password, user)
    except DjangoValidationError as exc:
        raise ValidationError({"password": list(exc.messages)})


def guard_role(role: str | None) -> None:
    if not is_known_role(role):
        raise ValidationError({"role": f"없는 역할입니다: {role}"})


@transaction.atomic
def create_account(*, login_id: str, display_name: str, role: str | None,
                   email: str = "") -> tuple[User, str]:
    login_id = guard_login_id(login_id)
    guard_role(role)
    password = make_temp_password()
    user = User.objects.create_user(
        username=login_id, email=email or "", password=password,
        is_staff=False, is_superuser=False,
    )
    guard_password(password, user)
    UserProfile.objects.create(
        user=user,
        display_name=(display_name or "").strip(),
        role=role,
        must_change_password=True,
        temp_password_expires_at=temp_password_deadline(),
    )
    return user, password


@transaction.atomic
def change_password(user, *, current: str, new: str) -> None:
    if not user.check_password(current):
        raise ValidationError({"current_password": "현재 비밀번호가 맞지 않습니다."})
    if current == new:
        raise ValidationError({"new_password": "지금 쓰는 비밀번호와 다르게 정해 주세요."})
    guard_password(new, user)
    user.set_password(new)
    user.save(update_fields=["password"])
    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.must_change_password = False
    profile.temp_password_expires_at = None
    profile.save(update_fields=["must_change_password", "temp_password_expires_at"])
    revoke_sessions(user)
    record(user, "비밀번호 변경", default_role=ACTOR_SELF)


@transaction.atomic
def reset_password(target, *, by) -> str:
    if target.pk == by.pk:
        raise ValidationError({"detail": "자기 비밀번호는 비밀번호 변경으로 바꿔 주세요."})
    if tier.same_or_higher(target, by):
        raise PermissionDenied("자기와 같거나 높은 권한의 계정은 비밀번호를 재발급할 수 없습니다.")
    password = make_temp_password()
    guard_password(password, target)
    target.set_password(password)
    target.save(update_fields=["password"])
    profile, _ = UserProfile.objects.get_or_create(user=target)
    profile.must_change_password = True
    profile.temp_password_expires_at = temp_password_deadline()
    profile.save(update_fields=["must_change_password", "temp_password_expires_at"])
    revoke_sessions(target)
    record(
        by, "비밀번호 재발급", f"{target.username} - 임시 비밀번호 {temp_password_days()}일",
        target_type="account", target_id=target.pk, default_role=ACTOR_SYSTEM,
    )
    return password


def temp_password_expired(user) -> bool:
    profile = getattr(user, "profile", None)
    if profile is None or not profile.must_change_password:
        return False
    due = profile.temp_password_expires_at
    return due is not None and due < timezone.now()
