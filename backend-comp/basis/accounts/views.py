from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from basis.accounts.auth import GenerationRefreshSerializer, LoginSerializer
from basis.accounts.models import User
from basis.errors import ok
from basis.views import ReadViewSet


class _TokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = None

    def get_authenticate_header(self, request):
        return 'Bearer realm="api"'

    def post(self, request):
        serializer = self.serializer_class(data=request.data, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as error:
            raise InvalidToken(str(error)) from error
        return ok(serializer.validated_data)


class LoginUsernameThrottle(SimpleRateThrottle):
    scope = "login_user"

    def get_cache_key(self, request, view):
        username = str(request.data.get("username", "")).strip().lower()
        return self.cache_format % {"scope": self.scope, "ident": username or self.get_ident(request)}


class LoginView(_TokenView):
    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle, LoginUsernameThrottle]
    throttle_scope = "login"


class RefreshView(_TokenView):
    serializer_class = GenerationRefreshSerializer


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "tier", "roles", "is_active", "last_login"]


class AccountViewSet(ReadViewSet):
    model = User
    read_action = "account.read"
    serializer_class = AccountSerializer
    filters = {"username": "username__icontains", "tier": "tier"}
