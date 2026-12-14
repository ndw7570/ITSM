"""
접속 계정 발급 — 이 사이트에 로그인할 수 있게 하는 자리.

**입사준비의 「계정 생성」과 다른 일이다.** 그쪽은 보안담당자가 구글·MS·
닥스웨이브 **사내 계정**을 만드는 작업이고, 여기는 HR 이 **이 사이트 접속
권한**을 주는 일이다. 서로 건드리지 않는다.

이어지는 곳은 하나뿐이다 — **로그인 ID 로 구글 계정을 갖다 쓴다.**
그 값이 사는 자리는 `PrepPart(part_key="google")` 하나다 (2026-10-11 결정).

**계정과 역할을 함께 만든다.** 따로 두면 역할 없는 접속 계정이 쌓인다.
모든 사원이 이 사이트에 들어올 필요도, 들어와서도 안 된다 — 역할을 필수로
받으면 그 선을 구조가 지킨다.

**전부 기본 유저다.** `is_staff` · `is_superuser` 를 주지 않는다. Django admin
접근과 이 앱의 권한은 다른 축이고, 권한은 `UserProfile.role` 하나가 정한다
(PERMISSION_MATRIX 1.2 · 1.4).
"""
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from hr.models.common.audit import AuditEntry
from hr.models.employee.employee import Employee
from hr.models.employee.prep import PrepKind, PrepPart
from hr.services.portal_link import CODE_ALPHABET
from users.models import UserProfile
from users.roles import actor_name_of, actor_role_of

User = get_user_model()

# 글자집합은 포털 비밀번호와 같은 것을 쓴다 — `0/O`, `1/l/I` 를 뺀 집합이다.
# 사람이 받아 적고 손으로 치는 값이라 틀리기 쉬운 글자를 남겨 두면 안 된다
TEMP_PASSWORD_LENGTH = 12
# 전달이 늦어져 떠도는 값이 되면 안 된다. 지나면 로그인 자체를 거절한다
TEMP_PASSWORD_DAYS = 7

# 입사준비에서 보안담당자가 구글 계정을 적는 칸
GOOGLE_PART_KEY = "google"


def google_account_of(employee: Employee) -> str:
    """
    보안담당자가 적어 둔 구글 계정. 없으면 빈 문자열.

    **여기서만 읽는다.** 직원 행에 같은 값을 두지 않는다 — 읽는 곳만 넷이고
    채우는 곳이 없는 칸이 돼 7명 전원 비어 있던 전례가 있다(`0028`).
    """
    part = (
        PrepPart.objects
        .filter(
            prep_item__employee=employee,
            prep_item__kind=PrepKind.ACCOUNT,
            part_key=GOOGLE_PART_KEY,
        )
        .order_by("-prep_part_id")
        .first()
    )
    return (part.result_value or "").strip() if part else ""


def make_temp_password() -> str:
    """서버가 만든다. 사람이 정하면 `1234` 같은 값이 돌아다닌다"""
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(TEMP_PASSWORD_LENGTH))


def _guard_login_id(login_id: str, employee: Employee) -> str:
    login_id = (login_id or "").strip()
    if not login_id:
        raise ValidationError({"login_id": "로그인 ID(회사 메일)를 입력해 주세요."})
    if User.objects.filter(username__iexact=login_id).exists():
        raise ValidationError({"login_id": "이미 있는 로그인 ID 입니다."})

    # 한 직원이 계정 둘을 들면 감사 이력이 갈라진다 — 같은 사람의 행위가 두
    # 아이디로 남아 「이 사람이 무엇을 했나」에 답할 수 없다
    taken = UserProfile.objects.filter(employee=employee).first()
    if taken is not None:
        raise ValidationError({
            "employee_id": f"{taken.user.username} 계정이 이미 이 직원과 연결돼 있습니다."
        })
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
def create_account(employee: Employee, *, login_id: str, role: str) -> tuple[User, str]:
    """
    계정 · 직원 연결 · 역할을 **한 트랜잭션**으로 만든다.

    나눠 부르면 중간에 실패했을 때 역할 없는 계정이나 연결 없는 계정이 남는다.
    임시 비밀번호 원문을 함께 돌려주는데, **이 한 번뿐이다.**
    """
    login_id = _guard_login_id(login_id, employee)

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
        employee=employee,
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
    AuditEntry.objects.create(
        actor_id=by.pk,
        actor_name=actor_name_of(by),
        actor_role=actor_role_of(by, default=AuditEntry.ActorRole.SYSTEM),
        employee=getattr(profile, "employee", None),
        action="비밀번호 재발급",
        detail=f"{user.username} — 임시 비밀번호 {TEMP_PASSWORD_DAYS}일",
    )
    return password


def temp_password_expired(user) -> bool:
    """임시 비밀번호가 기한을 넘겼나. 넘겼으면 로그인시키지 않는다"""
    profile = getattr(user, "profile", None)
    if profile is None or not profile.must_change_password:
        return False
    due = profile.temp_password_expires_at
    return due is not None and due < timezone.now()
