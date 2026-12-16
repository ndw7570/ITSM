from django.utils.module_loading import import_string

from workbase import conf
from workbase.accounts import tier
from workbase.accounts.models import UserProfile
from workbase.audit.models import ACTOR_SYSTEM


class RoleMissing(Exception):
    pass


def role_of(user) -> str | None:
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    profile = getattr(user, "profile", None)
    return profile.role if profile else None


def has_role(user, allowed) -> bool:
    if tier.has_full_power(user):
        return True
    return role_of(user) in tuple(allowed)


def is_known_role(code: str | None) -> bool:
    return code is None or code in conf.role_codes()


def assignable_roles(target_tier: str) -> tuple[str, ...]:
    if target_tier == UserProfile.Tier.SYSTEM_ADMIN:
        return ()
    return conf.role_codes()


def grantable_roles(user) -> tuple[str, ...]:
    return conf.role_codes() if tier.has_full_power(user) else ()


def holds_every_role(user) -> bool:
    return tier.tier_of(user) in (UserProfile.Tier.SYSTEM_ADMIN, UserProfile.Tier.SUPER_ADMIN)


def actor_name_of(user) -> str:
    resolver = conf.setting("ACTOR_NAME_RESOLVER")
    if resolver:
        name = import_string(resolver)(user)
        if name:
            return name
    profile = getattr(user, "profile", None)
    if profile and profile.display_name:
        return profile.display_name
    return getattr(user, "username", "") or ACTOR_SYSTEM


def actor_role_of(user, *, default: str | None = None) -> str:
    if holds_every_role(user):
        return ACTOR_SYSTEM
    role = role_of(user)
    if tier.has_full_power(user) and role is None:
        return ACTOR_SYSTEM
    if role is None:
        if default is not None:
            return default
        raise RoleMissing("역할이 없는 계정의 행위는 기록할 수 없습니다.")
    return role
