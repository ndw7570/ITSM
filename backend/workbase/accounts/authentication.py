from django.db import transaction
from django.db.models import F
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from workbase.accounts.models import UserProfile

VERSION_CLAIM = "cv"


def credentials_version_of(user) -> int:
    profile = getattr(user, "profile", None)
    return profile.credentials_version if profile else 0


class PlatformJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if validated_token.get(VERSION_CLAIM, 0) != credentials_version_of(user):
            raise AuthenticationFailed("다시 로그인해 주세요.", code="credentials_changed")
        return user


@transaction.atomic
def revoke_sessions(user) -> None:
    profile, _ = UserProfile.objects.get_or_create(user=user)
    UserProfile.objects.filter(pk=profile.pk).update(credentials_version=F("credentials_version") + 1)
    profile.refresh_from_db(fields=["credentials_version"])
    if hasattr(user, "profile"):
        user.profile.credentials_version = profile.credentials_version
    outstanding = OutstandingToken.objects.filter(user=user).exclude(blacklistedtoken__isnull=False)
    BlacklistedToken.objects.bulk_create(
        [BlacklistedToken(token=token) for token in outstanding], ignore_conflicts=True,
    )
