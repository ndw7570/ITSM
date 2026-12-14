"""
권한 등급 — **역할과 다른 축이다.**

    등급   무엇을 할 수 있나        역할   결재선의 어느 자리인가

    시스템 관리자  Django admin 까지. 하나만 둔다          (저장값 master)
    최고관리자 · 개발자  앱 안에서 모든 역할. **서열이 같다**
    관리자        앱 안에서 모든 역할. 여기까지가 「전체 권한」이다
    일반사용자     받은 역할 하나만

**한 단 위가 아랫단을 세운다.** 자기 등급은 못 준다 — 권한이 스스로 번식하면
한 번 샌 뒤로 바깥에서 몇 개인지 셀 수 없다 (2026-10-15 결정).

최고관리자와 개발자는 권한이 같고 이름만 다르다. 업무 총괄과 개발을
**이력에서 가르려고** 둘로 뒀다. 서열이 같으므로 서로를 세우지 못한다 —
그 층을 세우는 것은 시스템 관리자뿐이다 (2026-10-16).

**값의 단일 진실은 `UserProfile.tier` 다.** `User.is_superuser` · `is_staff` 는
Django 쪽 축(`/admin/` 문과 Django 자체 퍼미션)이라 없앨 수 없어서, 등급을
바꾸는 유일한 자리인 `set_tier()` 가 **함께 쓴다.** 두 벌이 되는 것이 아니라
한 벌이 둘을 쓴다 — 어긋나면 `test_tier` 가 운다.
"""
from django.db import transaction
from rest_framework.exceptions import PermissionDenied

from users.models import UserProfile

Tier = UserProfile.Tier

#: 등급의 높낮이. 이름만으로는 비교할 수 없어서 숫자를 둔다.
#:
#: **최고관리자와 개발자는 같은 숫자다.** 권한이 같으므로 서로를 세우지
#: 못하고(`grantable_tiers` 는 자기보다 **낮은** 것만 준다), 서로를 내릴 수는
#: 있다(같은 서열은 허용 — 안 그러면 잘못 세운 계정이 영영 안 내려간다).
RANK: dict[str, int] = {
    Tier.USER: 0,
    Tier.ADMIN: 1,
    Tier.SUPER_ADMIN: 2,
    Tier.DEVELOPER: 2,
    Tier.SYSTEM_ADMIN: 3,
}

#: 등급이 세우는 Django 불리언. 여기 없는 등급은 둘 다 거짓이다.
#:
#: **마스터만 받는다.** `is_superuser` 는 Django 의 퍼미션 축이라
#: `user.has_perm()` 을 전부 참으로 만든다 — 앱의 등급과 **다른 체계**다.
#: super_admin 에게도 주면 둘이 겹쳐서, 나중에 Django 퍼미션을 보는 코드가
#: 생기는 순간 거기로 새어 나간다. `/admin/` 을 `is_staff` 로 막아 둔 것만으로는
#: 모자라다 (2026-10-15 결정).
_FLAGS: dict[str, tuple[bool, bool]] = {
    Tier.SYSTEM_ADMIN: (True, True),        # is_superuser, is_staff
}


def _from_flags(user) -> str:
    """
    Django 불리언이 말하는 등급.

    **`manage.py createsuperuser` 가 이 길로 들어온다.** 그 명령은
    `UserProfile` 을 모르므로 등급 칸이 `user` 인 채로 계정이 만들어진다 —
    바닥값으로 읽지 않으면 **부팅용 계정이 앱에서 아무것도 못 한다.**
    그 명령은 둘 다 참으로 세우므로 여기서 마스터가 된다.

    **둘 다 참일 때만 본다.** `is_superuser` 만 참인 계정은 등급 체계가
    만들지 않는다(`_FLAGS`) — 누가 DB 를 직접 만진 자국이고, 그걸 권한으로
    읽어 주면 등급을 우회하는 뒷문이 된다.
    """
    return (
        Tier.SYSTEM_ADMIN
        if getattr(user, "is_superuser", False) and getattr(user, "is_staff", False)
        else Tier.USER
    )


def tier_of(user) -> str:
    """
    이 계정의 등급. 로그인하지 않았으면 `user` 다.

    **기본값을 지어내지 않는다** — `user` 는 「받은 역할만」이라는 뜻이라
    모르는 계정에 주기에 안전한 쪽이다. 역할(`role_of`)이 `None` 을 돌려주는
    것과 같은 이유다.

    ★ 칸과 Django 불리언 중 **높은 쪽**을 쓴다. 쓰는 자리는 `set_tier()` 하나뿐이라
      평소에는 둘이 같지만, `createsuperuser` 로 만든 계정은 칸이 `user` 인 채
      불리언만 서 있다. 낮은 쪽을 따르면 그 계정이 앱에서 죽는다.

      반대 방향(칸이 높고 불리언이 낮음)은 생기지 않는다 — `set_tier` 가 둘을
      함께 쓰기 때문이고, 어긋나면 `test_tier` 가 운다.
    """
    if user is None or not getattr(user, "is_authenticated", False):
        return Tier.USER
    profile = getattr(user, "profile", None)
    stored = getattr(profile, "tier", None) or Tier.USER
    derived = _from_flags(user)
    return stored if RANK[stored] >= RANK[derived] else derived


def rank_of(user) -> int:
    return RANK[tier_of(user)]


def at_least(user, tier: str) -> bool:
    """이 계정이 그 등급 이상인가"""
    return rank_of(user) >= RANK[tier]


def can_manage(actor, target) -> bool:
    return rank_of(target) <= rank_of(actor)


def require_can_manage(actor, target) -> None:
    if not can_manage(actor, target):
        raise PermissionDenied("자기보다 높은 권한의 계정은 바꿀 수 없습니다.")


def is_master(user) -> bool:
    """**하나만 있는 등급.** Django admin(`/admin/`)이 열리는 유일한 자리다"""
    return tier_of(user) == Tier.SYSTEM_ADMIN


def has_full_power(user) -> bool:
    """
    **모든 역할을 가지는가** (admin 이상).

    역할 검사를 지나간다는 뜻이 아니라 **모든 역할을 동시에 가진다**는 뜻이다 —
    결과는 같지만 읽는 사람에게는 다르다. 「검사를 건너뛴다」는 예외처럼
    들리고, 「모든 역할을 가진다」는 등급이 그렇게 정의됐다는 뜻이다.
    """
    return at_least(user, Tier.ADMIN)


@transaction.atomic
def set_tier(target, tier: str) -> None:
    """
    등급을 바꾼다. **Django 불리언도 여기서 함께 쓴다.**

    따로 쓰면 반드시 갈라진다 — 앱은 전권인데 `/admin/` 은 닫혀 있거나, 그
    반대가 된다. 바꾸는 자리를 하나로 두는 것이 그걸 막는 유일한 방법이다.
    """
    if tier not in RANK:
        raise ValueError(f"없는 등급입니다: {tier}")

    profile, _ = UserProfile.objects.get_or_create(user=target)
    profile.tier = tier
    profile.save(update_fields=["tier"])

    is_superuser, is_staff = _FLAGS.get(tier, (False, False))
    target.is_superuser = is_superuser
    target.is_staff = is_staff
    target.save(update_fields=["is_superuser", "is_staff"])


def grantable_tiers(actor) -> tuple[str, ...]:
    """
    이 계정이 남에게 줄 수 있는 등급.

    **자기보다 낮은 것만** 준다. 같은 등급을 줄 수 있으면 권한이 스스로
    번식하고, 높은 등급을 줄 수 있으면 등급 체계가 뜻을 잃는다.

    빈 튜플이면 등급을 줄 권한이 없다 — `user` 가 그렇다.
    """
    mine = rank_of(actor)
    return tuple(t for t, rank in RANK.items() if rank < mine)
