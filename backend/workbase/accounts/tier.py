from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q

from workbase.accounts.models import UserProfile

Tier = UserProfile.Tier

RANK: dict[str, int] = {
    Tier.USER: 0,
    Tier.ADMIN: 1,
    Tier.SUPER_ADMIN: 2,
    Tier.DEVELOPER: 2,
    Tier.SYSTEM_ADMIN: 3,
}

DJANGO_FLAGS: dict[str, tuple[bool, bool]] = {
    Tier.SYSTEM_ADMIN: (True, True),
}

TIER_LABEL = dict(Tier.choices)


def tier_from_flags(user) -> str:
    if getattr(user, "is_superuser", False) and getattr(user, "is_staff", False):
        return Tier.SYSTEM_ADMIN
    return Tier.USER


def tier_of(user) -> str:
    if user is None or not getattr(user, "is_authenticated", False):
        return Tier.USER
    profile = getattr(user, "profile", None)
    stored = getattr(profile, "tier", None) or Tier.USER
    derived = tier_from_flags(user)
    return stored if RANK[stored] >= RANK[derived] else derived


def rank_of(user) -> int:
    return RANK[tier_of(user)]


def at_least(user, tier: str) -> bool:
    return rank_of(user) >= RANK[tier]


def is_master(user) -> bool:
    return tier_of(user) == Tier.SYSTEM_ADMIN


def has_full_power(user) -> bool:
    return at_least(user, Tier.ADMIN)


def outranks(target, actor) -> bool:
    return rank_of(target) > rank_of(actor)


def same_or_higher(target, actor) -> bool:
    return rank_of(target) >= rank_of(actor)


def system_admin_count() -> int:
    return get_user_model().objects.filter(
        Q(profile__tier=Tier.SYSTEM_ADMIN) | Q(is_superuser=True, is_staff=True),
    ).distinct().count()


@transaction.atomic
def set_tier(target, tier: str) -> None:
    if tier not in RANK:
        raise ValueError(f"없는 등급입니다: {tier}")
    profile, _ = UserProfile.objects.get_or_create(user=target)
    profile.tier = tier
    profile.save(update_fields=["tier"])
    is_superuser, is_staff = DJANGO_FLAGS.get(tier, (False, False))
    target.is_superuser = is_superuser
    target.is_staff = is_staff
    target.save(update_fields=["is_superuser", "is_staff"])


def grantable_tiers(actor) -> tuple[str, ...]:
    mine = rank_of(actor)
    return tuple(t for t, rank in RANK.items() if rank < mine)
