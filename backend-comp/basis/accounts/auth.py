from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from basis.accounts.passwords import temp_expired

GENERATION_CLAIM = "gen"


class GenerationJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if validated_token.get(GENERATION_CLAIM) != user.token_generation:
            raise AuthenticationFailed("토큰이 폐기되었습니다. 다시 로그인해 주세요.", code="token_revoked")
        return user


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token[GENERATION_CLAIM] = user.token_generation
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        if temp_expired(self.user):
            raise AuthenticationFailed("임시 비밀번호 기한이 지났습니다. 관리자에게 재발급을 요청하세요.", code="temp_expired")
        return data


class GenerationRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        from basis.accounts.models import User

        try:
            refresh = RefreshToken(attrs["refresh"])
        except TokenError as error:
            raise InvalidToken(str(error)) from error
        user = User.objects.filter(pk=refresh.get("user_id"), is_active=True).first()
        if user is None or refresh.get(GENERATION_CLAIM) != user.token_generation:
            raise InvalidToken("토큰이 폐기되었습니다. 다시 로그인해 주세요.")
        try:
            return super().validate(attrs)
        except TokenError as error:
            raise InvalidToken(str(error)) from error
