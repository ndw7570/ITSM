from dataclasses import dataclass
from typing import Callable

from django.core.exceptions import ImproperlyConfigured

from basis.conf import setting
from basis.errors import Denied

TIER_RANK = {"member": 0, "admin": 1, "owner": 2, "system": 3}


@dataclass(frozen=True)
class Rule:
    action: str
    roles: tuple[str, ...]
    tiers: tuple[str, ...]
    object_check: Callable | None
    scope: Callable | None
    business: bool
    password_exempt: bool


registry: dict[str, Rule] = {}


def register(
    action: str,
    *,
    roles: tuple[str, ...] = (),
    tiers: tuple[str, ...] = (),
    object_check: Callable | None = None,
    scope: Callable | None = None,
    business: bool = True,
    password_exempt: bool = False,
) -> Rule:
    if not roles and not tiers:
        raise ImproperlyConfigured(f"정책 {action}: roles 나 tiers 중 하나는 적어야 합니다.")
    unknown_roles = set(roles) - set(setting("ROLES"))
    if unknown_roles:
        raise ImproperlyConfigured(f"정책 {action}: BASIS['ROLES'] 에 없는 역할 {sorted(unknown_roles)}")
    unknown_tiers = set(tiers) - set(TIER_RANK)
    if unknown_tiers:
        raise ImproperlyConfigured(f"정책 {action}: 모르는 등급 {sorted(unknown_tiers)}")
    rule = Rule(action, tuple(roles), tuple(tiers), object_check, scope, business, password_exempt)
    registry[action] = rule
    return rule


def rank_of(user) -> int:
    return TIER_RANK[user.tier]


def can_manage(actor, target) -> bool:
    return actor.pk != target.pk and rank_of(actor) > rank_of(target)


def _password_block(actor, rule: Rule) -> Denied | None:
    if rule.password_exempt:
        return None
    if getattr(actor, "temp_password_until", None) is not None:
        return Denied("password_change_required", "임시 비밀번호를 먼저 바꿔 주세요.")
    from basis.accounts.passwords import is_stale

    if is_stale(actor):
        return Denied("password_expired", "비밀번호를 바꾼 지 오래되었습니다. 먼저 바꿔 주세요.")
    return None


def require(actor, action: str) -> Rule:
    if actor is None or not getattr(actor, "is_authenticated", False) or not actor.is_active:
        raise Denied("unauthenticated", "로그인이 필요합니다.", status=401)
    rule = registry.get(action)
    if rule is None:
        raise Denied("unregistered_action", f"정책이 없는 동작입니다: {action}")
    blocked = _password_block(actor, rule)
    if blocked:
        raise blocked
    if rule.business and actor.tier == "system":
        raise Denied("system_account", "시스템 계정은 업무 동작을 할 수 없습니다.")
    if rule.roles and not set(actor.roles or ()) & set(rule.roles):
        raise Denied()
    if rule.tiers and actor.tier not in rule.tiers:
        raise Denied()
    return rule


def check_object(actor, rule: Rule, target) -> None:
    if rule.object_check is not None and target is not None and not rule.object_check(actor, target):
        raise Denied()


def check(actor, action: str, target=None) -> None:
    check_object(actor, require(actor, action), target)


def scope(actor, action: str, queryset):
    rule = require(actor, action)
    if rule.scope is None:
        return queryset
    return rule.scope(actor, queryset)
