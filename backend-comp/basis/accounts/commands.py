from rest_framework import serializers
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from basis import policy
from basis.accounts.models import Tier, User
from basis.accounts.passwords import make_temp_password, set_password
from basis.commands import Command
from basis.conf import setting
from basis.errors import Conflict, Denied, Invalid
from basis.policy import TIER_RANK, can_manage, rank_of

ALL_TIERS = tuple(TIER_RANK)
MANAGERS = ("admin", "owner", "system")
ACCOUNT_AUDIT_FIELDS = ("username", "tier", "roles", "is_active", "temp_password_until", "token_generation")


def _manageable(actor, target) -> bool:
    return can_manage(actor, target)


policy.register("account.read", tiers=MANAGERS, business=False)
policy.register("account.create", tiers=MANAGERS, business=False)
for _action in ("reset_password", "lock", "unlock", "set_tier", "set_roles"):
    policy.register(f"account.{_action}", tiers=MANAGERS, business=False, object_check=_manageable)
for _action in ("change_password", "logout", "logout_all"):
    policy.register(f"account.{_action}", tiers=ALL_TIERS, business=False, password_exempt=True)


class AccountOutput(serializers.ModelSerializer):
    temp_password = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "tier", "roles", "is_active", "temp_password"]

    def get_temp_password(self, user) -> str | None:
        return getattr(user, "issued_temp_password", None)


def _known_roles(roles: list[str]) -> list[str]:
    unknown = set(roles) - set(setting("ROLES"))
    if unknown:
        raise Invalid("unknown_role", "없는 역할입니다.", fields={"roles": sorted(unknown)})
    return list(roles)


def _below_actor(actor, tier: str) -> str:
    if TIER_RANK[tier] >= rank_of(actor):
        raise Denied("tier_too_high", "자기 등급 이상은 줄 수 없습니다.")
    return tier


class AccountCommand(Command):
    abstract = True
    model = User
    output = AccountOutput
    scope_action = "account.read"
    audit_fields = ACCOUNT_AUDIT_FIELDS


class CreateInput(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    tier = serializers.ChoiceField(choices=Tier.choices, default=Tier.MEMBER)
    roles = serializers.ListField(child=serializers.CharField(), default=list)


class CreateAccount(AccountCommand):
    action = "account.create"
    model = None
    creates = True
    input = CreateInput

    def run(self, actor, target, data):
        tier = _below_actor(actor, data["tier"])
        roles = _known_roles(data["roles"])
        if User.objects.filter(username=data["username"]).exists():
            raise Conflict("username_taken", "이미 있는 아이디입니다.")
        user = User(username=data["username"], tier=tier, roles=roles)
        user.set_unusable_password()
        user.save()
        temp = make_temp_password()
        set_password(user, temp, temporary=True)
        user.issued_temp_password = temp
        return user


class ResetPassword(AccountCommand):
    action = "account.reset_password"

    def run(self, actor, target, data):
        temp = make_temp_password()
        set_password(target, temp, temporary=True)
        target.issued_temp_password = temp
        return target


class ReasonInput(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class LockAccount(AccountCommand):
    action = "account.lock"
    input = ReasonInput

    def run(self, actor, target, data):
        target.is_active = False
        target.token_generation += 1
        target.save(update_fields=["is_active", "token_generation"])
        self.audit_note = data["reason"]
        return target


class UnlockAccount(AccountCommand):
    action = "account.unlock"
    input = ReasonInput

    def run(self, actor, target, data):
        target.is_active = True
        target.save(update_fields=["is_active"])
        self.audit_note = data["reason"]
        return target


class TierInput(serializers.Serializer):
    tier = serializers.ChoiceField(choices=Tier.choices)


class SetTier(AccountCommand):
    action = "account.set_tier"
    input = TierInput

    def run(self, actor, target, data):
        target.tier = _below_actor(actor, data["tier"])
        target.save(update_fields=["tier"])
        return target


class RolesInput(serializers.Serializer):
    roles = serializers.ListField(child=serializers.CharField())


class SetRoles(AccountCommand):
    action = "account.set_roles"
    input = RolesInput

    def run(self, actor, target, data):
        target.roles = _known_roles(data["roles"])
        target.save(update_fields=["roles"])
        return target


class ChangePasswordInput(serializers.Serializer):
    current = serializers.CharField()
    new = serializers.CharField()


class ChangePassword(AccountCommand):
    action = "account.change_password"
    model = None
    input = ChangePasswordInput

    def run(self, actor, target, data):
        if not actor.check_password(data["current"]):
            raise Invalid("wrong_password", "현재 비밀번호가 맞지 않습니다.", fields={"current": ["맞지 않습니다."]})
        set_password(actor, data["new"], temporary=False)
        return actor


class LogoutInput(serializers.Serializer):
    refresh = serializers.CharField()


class Logout(AccountCommand):
    action = "account.logout"
    model = None
    input = LogoutInput

    def run(self, actor, target, data):
        try:
            token = RefreshToken(data["refresh"])
        except TokenError as error:
            raise Invalid("bad_token", "토큰이 올바르지 않습니다.") from error
        if str(token.get("user_id")) != str(actor.pk):
            raise Denied("not_your_token", "본인 토큰만 폐기할 수 있습니다.")
        token.blacklist()
        return actor


class LogoutAll(AccountCommand):
    action = "account.logout_all"
    model = None

    def run(self, actor, target, data):
        actor.bump_generation()
        return actor
