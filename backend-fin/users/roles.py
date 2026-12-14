"""
역할 판정과 역할 부여 규칙의 유일한 자리.

두 곳에 따로 두면 기본값이 갈라진다 — 실제로 갈라져 있었다.
MeSerializer 는 역할 없는 계정을 「본인」으로, _actor_role 은 「인사담당」으로 봤다.
"""
from django.conf import settings

from core.models.audit import AuditEntry
from users import tier

ROLE_ALL = "all"

#: **결재선의 자리**만. `ROLE_ALL`(전체)은 자리가 아니라 「화면을 안 가린다」는
#: 뜻이라 여기 넣지 않는다 — 뷰의 `allowed_roles` 가 이 값을 「아무 자리나」로
#: 읽으므로, 자리 아닌 값이 섞이면 뜻이 흐려진다.
SEAT_ROLES = tuple(settings.ROLES)
ALL_ROLES = SEAT_ROLES


def assignable_roles(target_tier: str) -> tuple[str, ...]:
    """
    **그 계정에 줄 수 있는 역할.** 받는 쪽 권한이 정한다 — 주는 쪽이 아니다.

        시스템 관리자        **없음** — 업무를 보는 자리가 아니다
        최고관리자 · 개발자   전체 + 자리 다섯
        관리자 · 일반사용자   자리 다섯

    「전체」는 **자리를 고르지 않는다**는 뜻이다. 관리자는 전권이지만 주지
    않는다 — 화면을 한 역할씩 보게 해서 **직무분리를 눈으로 유지**하려는
    것이다. (2026-10-16 결정)

    ★ **시스템 관리자만 빈 목록이다** (2026-11-02 정리). 한때 최고관리자까지
      빈 목록이었는데, 그러면 그 등급은 역할을 영영 못 바꾼다 — 머리글의
      역할 칸이 역할 부여와 같은 기능이 되면서 드러났다. 최고관리자는
      **업무를 보는 자리**라 열었다.

      시스템 관리자는 **닫은 채로 둔다.** 체계를 운영하는 자리(Django admin ·
      등급 세우기)이지 결재선에 서는 자리가 아니다. 업무용 계정과 운영용
      계정을 가르는 것은 이 저장소만의 규칙이 아니라 일반 원칙이다
      (AWS 루트 · AD Domain Admin · Linux root 와 같은 모양).
      → `docs/PERMISSION_TIERS.md` 4-1
    """
    from users.models import UserProfile as _P

    if target_tier == _P.Tier.SYSTEM_ADMIN:
        return ()
    # **「전체」가 맨 앞이다.** 화면이 이 차례 그대로 드롭다운을 그리므로
    # (`lib/roles.ts` 의 `assignableRoles`) 한쪽만 바꾸면 두 목록이 갈린다
    if target_tier in (_P.Tier.SUPER_ADMIN, _P.Tier.DEVELOPER):
        return (ROLE_ALL, *SEAT_ROLES)
    return SEAT_ROLES


def holds_every_role(user) -> bool:
    """
    **자리를 고르지 않고 늘 전체인가** — 시스템 관리자 · 최고관리자.

    화면이 그 두 줄의 역할 칸에 「전체 권한」을 **고정으로** 그리므로, 감사
    이력도 같은 말을 해야 한다. 옛 역할값이 칸에 남아 있어도 그 자리로 읽지
    않는다 — 화면은 「전체 권한」이라는데 이력만 「검토자」면 어긋난다.
    """
    from users.models import UserProfile as _P

    return tier.tier_of(user) in (_P.Tier.SYSTEM_ADMIN, _P.Tier.SUPER_ADMIN)

# 역할을 줄 수 있는 것은 **등급이 정한다** — admin 이상이면 전부, 그 아래는
# 아무것도. 전에는 역할이 역할을 줬다(승인자가 HR 을 주는 식). 그러면 역할 표
# 하나가 「결재선의 자리」와 「누가 누구를 세우나」 둘을 뜻하게 되어, 승인자가
# 승인자를 임명하는 길이 열렸다 (2026-10-15 등급 도입).
#
# **전권 역할은 두지 않는다.** 한때 「전체 권한」(`Role.ADMIN`)이 있었는데,
# 모든 검사를 통과하다 보니 **같은 발령을 혼자 검토하고 승인**할 수 있었다.
# 역할은 결재선의 자리 하나이고, 그 자리가 전부를 뜻하면 자리가 아니다.
# 전부가 필요하면 역할이 아니라 **등급**(`users/tier.py`)을 올린다.


def role_of(user) -> str | None:
    """역할. 없으면 None — 기본값을 지어내지 않는다"""
    if user is None or not user.is_authenticated:
        return None
    profile = getattr(user, "profile", None)
    return profile.role if profile else None


def has_role(user, allowed) -> bool:
    """
    **역할 판정의 유일한 자리.**

    등급(`UserProfile.tier`)과 역할(`UserProfile.role`)은 다른 축이다. 등급은
    「모든 역할을 가지느냐」이고 역할은 「결재선의 어느 자리냐」다. 둘을 겹쳐
    읽는 규칙이 여덟 벌로 복사돼 있었고 그중 하나는 다른 예외를 던졌다.
    규칙이 하나면 갈라질 자리가 없다.

    **admin 이상은 모든 역할을 가진다.** 검사를 건너뛰는 예외가 아니라 등급이
    그렇게 정의된 것이다. 막고 싶으면 여기서 가르지 말고 그 계정의 등급을
    내려야 한다 — 권한을 코드 조건으로 깎으면 어디서 깎였는지 찾을 수 없다.
    """
    if tier.has_full_power(user):
        return True
    return role_of(user) in allowed


def actor_name_of(user) -> str:
    full_name = user.get_full_name() if hasattr(user, "get_full_name") else ""
    return full_name or getattr(user, "username", "") or "system"


def actor_role_of(user, *, default: str | None = None) -> str:
    """
    감사 이력에 남길 역할.

    superuser 는 역할이 없지만 권한 검사는 통과한다. 여기서 막으면
    동작은 되고 기록에서 터진다 — 개발자가 운영 데이터를 고치는 순간이
    정확히 이력이 필요한 순간이다.

    **결재 행위는 역할 없이 기록하지 않는다.** 「누가」 없는 결재 이력은
    나중에 아무것도 답해 주지 않기 때문이다.

    `default` 는 **결재가 아닌 일**을 위한 문이다. 비밀번호 변경처럼 역할을
    받기 전에도 해야 하는 본인 작업은 `AuditEntry.SELF_ROLE`(본인)로 남긴다.
    부르는 쪽이 적어 넣어야 하므로, 실수로 결재 이력이 역할 없이 남지 않는다.
    """
    # 적을 자리 이름이 없으면 전권으로 한 일로 남긴다 — 늘 전체인 자리이거나,
    # 역할이 비었거나, 「전체」를 고른 경우다
    if holds_every_role(user):
        return AuditEntry.SYSTEM_ROLE
    if tier.has_full_power(user) and role_of(user) in (None, ROLE_ALL):
        return AuditEntry.SYSTEM_ROLE
    role = role_of(user)
    if role is None:
        if default is not None:
            return default
        raise ValueError("역할이 없는 계정의 행위는 기록할 수 없습니다")
    return role


def grantable_roles(user) -> tuple[str, ...]:
    """
    이 사용자가 남에게 줄 수 있는 역할.

    **등급이 정한다** — admin 이상이면 전부, 그 아래는 아무것도.
    빈 튜플이면 부여 권한이 없다는 뜻이고, 화면 접근과 API 허용을 같은
    함수로 판정해야 둘이 어긋나지 않는다.

    ★ 이것은 **주는 쪽의 자격**이다. 「그 계정이 그 역할을 받을 수 있나」는
      `assignable_roles(받는쪽 등급)` 가 따로 본다. 둘을 한 함수로 합치면
      주는 사람과 받는 사람의 조건이 섞여서 어느 쪽 때문에 막혔는지 모른다.
    """
    return (*SEAT_ROLES, ROLE_ALL) if tier.has_full_power(user) else ()


def role_choices() -> list[tuple[str, str]]:
    return [*settings.ROLES.items(), (ROLE_ALL, "전체")]


def role_label(role: str | None) -> str:
    return dict(role_choices()).get(role, role or "")
