"""
접속 계정 발급 · 비밀번호 변경 · 재발급.

**전부 기본 유저다.** `is_staff` · `is_superuser` 를 주지 않는다. Django admin
접근과 이 앱의 권한은 다른 축이고, 권한은 `UserProfile` 의 등급과 역할이 정한다.
"""
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from core import audit
from core.models.audit import AuditEntry
from users.models import UserProfile

User = get_user_model()

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
TEMP_PASSWORD_LENGTH = 12
# 전달이 늦어져 떠도는 값이 되면 안 된다. 지나면 로그인 자체를 거절한다
TEMP_PASSWORD_DAYS = 7


def make_temp_password() -> str:
    """서버가 만든다. 사람이 정하면 `1234` 같은 값이 돌아다닌다"""
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(TEMP_PASSWORD_LENGTH))


def _guard_login_id(login_id: str) -> str:
    login_id = (login_id or "").strip()
    if not login_id:
        raise ValidationError({"login_id": "로그인 ID(회사 메일)를 입력해 주세요."})
    if User.objects.filter(username__iexact=login_id).exists():
        raise ValidationError({"login_id": "이미 있는 로그인 ID 입니다."})
    return login_id


def _guard_password(password: str, user: User) -> None:
    """
    settings 의 `AUTH_PASSWORD_VALIDATORS` 를 실제로 태운다.

    전에는 이 호출이 없어 **검증기 넷이 돌지 않았다** — `min_length=8` 만 걸려
    `12345678` 이 통과했다.
    """
    try:
        validate_password(password, user)
    except DjangoValidationError as exc:
        raise ValidationError({"password": list(exc.messages)})


@transaction.atomic
def create_account(*, login_id: str, role: str) -> tuple[User, str]:
    """
    계정과 역할을 **한 트랜잭션**으로 만든다.

    나눠 부르면 중간에 실패했을 때 역할 없는 계정이 남는다.
    임시 비밀번호 원문을 함께 돌려주는데, **이 한 번뿐이다.**
    """
    login_id = _guard_login_id(login_id)

    password = make_temp_password()
    # 전부 기본 유저다. Django admin 접근(`is_staff`)과 전권(`is_superuser`)은
    # 이 앱의 권한 축이 아니다 — 권한은 `UserProfile.role` 이 정한다
    user = User.objects.create_user(
        username=login_id, email=login_id, password=password,
        is_staff=False, is_superuser=False,
    )
    _guard_password(password, user)

    UserProfile.objects.create(
        user=user,
        role=role,
        must_change_password=True,
        temp_password_expires_at=timezone.now() + timedelta(days=TEMP_PASSWORD_DAYS),
    )
    return user, password


@transaction.atomic
def change_password(user: User, *, current: str, new: str) -> None:
    """
    본인이 바꾼다. 바꾸고 나면 임시 비밀번호 표식을 뗀다.

    현재 비밀번호를 받는 이유 — 자리를 비운 사이 남이 와서 바꾸는 것을 막는다.
    """
    if not user.check_password(current):
        raise ValidationError({"current_password": "현재 비밀번호가 맞지 않습니다."})
    if current == new:
        raise ValidationError({"new_password": "지금 쓰는 비밀번호와 다르게 정해 주세요."})

    _guard_password(new, user)
    user.set_password(new)
    user.save(update_fields=["password"])

    profile = getattr(user, "profile", None)
    if profile is not None:
        profile.must_change_password = False
        profile.temp_password_expires_at = None
        profile.save(update_fields=["must_change_password", "temp_password_expires_at"])


@transaction.atomic
def reset_password(user: User, *, by: User) -> str:
    """
    **이미 있는 계정의 비밀번호를 다시 발급한다.** 돌려주는 원문은 이 한 번뿐이다.

    `change_password`(본인이 바꾸는 것)와 반대 방향이다 — 현재 비밀번호를 묻지
    않는다. 잊어버린 사람을 구하는 길이라 물으면 쓸 수가 없다. 그래서
    **누가 눌렀는지가 유일한 방어선**이고, 등급을 높게 잡고 이력을 남긴다.

    만든 계정과 **같은 상태**로 되돌린다 — 임시 표식과 기한을 다시 세운다.
    그래야 받은 사람이 들어와서 반드시 자기 것으로 바꾼다.

    **자기 비밀번호는 여기서 못 바꾼다.** 본인이 바꾸는 길이 따로 있고
    (`change_password`), 거기는 현재 비밀번호를 묻는다. 이 길로 자기 것을
    바꾸면 그 검사를 건너뛰는 셈이다.
    """
    if user.pk == by.pk:
        raise ValidationError({
            "detail": "자기 비밀번호는 이 길로 바꾸지 않습니다. 비밀번호 변경을 쓰세요.",
        })

    password = make_temp_password()
    _guard_password(password, user)
    user.set_password(password)
    user.save(update_fields=["password"])

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.must_change_password = True
    profile.temp_password_expires_at = timezone.now() + timedelta(days=TEMP_PASSWORD_DAYS)
    profile.save(update_fields=["must_change_password", "temp_password_expires_at"])

    # 원문은 남기지 않는다 — 이력을 볼 수 있는 사람이 곧 그 계정을 쓸 수 있게 된다
    audit.record(
        by, "비밀번호 재발급", f"{user.username} — 임시 비밀번호 {TEMP_PASSWORD_DAYS}일",
        target=user, default_role=AuditEntry.SYSTEM_ROLE,
    )
    return password


def temp_password_expired(user) -> bool:
    """임시 비밀번호가 기한을 넘겼나. 넘겼으면 로그인시키지 않는다"""
    profile = getattr(user, "profile", None)
    if profile is None or not profile.must_change_password:
        return False
    due = profile.temp_password_expires_at
    return due is not None and due < timezone.now()
