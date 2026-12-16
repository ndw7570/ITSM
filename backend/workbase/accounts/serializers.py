from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from workbase.accounts import tier as tier_svc
from workbase.accounts.authentication import VERSION_CLAIM, credentials_version_of
from workbase.accounts.models import UserProfile
from workbase.accounts.roles import grantable_roles, is_known_role, role_of

User = get_user_model()


def validate_role_code(value):
    if not is_known_role(value):
        raise serializers.ValidationError(f"없는 역할입니다: {value}")
    return value


class MeSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    tier = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()
    grantable_roles = serializers.SerializerMethodField()
    must_change_password = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "display_name", "role", "tier",
                  "grantable_roles", "must_change_password")

    def get_role(self, obj) -> str | None:
        return role_of(obj)

    def get_tier(self, obj) -> str:
        return tier_svc.tier_of(obj)

    def get_display_name(self, obj) -> str:
        profile = getattr(obj, "profile", None)
        return profile.display_name if profile else ""

    def get_grantable_roles(self, obj) -> list[str]:
        return list(grantable_roles(obj))

    def get_must_change_password(self, obj) -> bool:
        profile = getattr(obj, "profile", None)
        return bool(profile and profile.must_change_password)


class AccountSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    tier = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "display_name", "role", "tier", "is_active")

    def get_role(self, obj) -> str | None:
        profile = getattr(obj, "profile", None)
        return profile.role if profile else None

    def get_tier(self, obj) -> str:
        return tier_svc.tier_of(obj)

    def get_display_name(self, obj) -> str:
        profile = getattr(obj, "profile", None)
        return profile.display_name if profile else ""


class AccountCreateSerializer(serializers.Serializer):
    login_id = serializers.CharField(max_length=150)
    display_name = serializers.CharField(max_length=50)
    email = serializers.EmailField(required=False, allow_blank=True)
    role = serializers.CharField(max_length=20, validators=[validate_role_code])


class AccountProfileSerializer(serializers.Serializer):
    display_name = serializers.CharField(max_length=50)


class RoleAssignSerializer(serializers.Serializer):
    role = serializers.CharField(max_length=20, allow_null=True, validators=[validate_role_code])


class TierAssignSerializer(serializers.Serializer):
    tier = serializers.ChoiceField(choices=UserProfile.Tier.choices)


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField()
    new_password = serializers.CharField()


class AccountActiveSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()
    reason = serializers.CharField()


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token[VERSION_CLAIM] = credentials_version_of(user)
        return token

    def validate(self, attrs):
        from workbase.accounts.provision import temp_password_expired

        data = super().validate(attrs)
        if temp_password_expired(self.user):
            raise serializers.ValidationError(
                "임시 비밀번호 사용 기한이 지났습니다. 담당자에게 재발급을 요청해 주세요."
            )
        return data
