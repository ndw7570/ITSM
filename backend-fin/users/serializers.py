from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from users.models import UserProfile
from users import tier as tier_svc
from users.roles import grantable_roles, role_of


User = get_user_model()

class MeSerializer(serializers.ModelSerializer):
    """
    화면 분기의 근거가 되는 최소 정보만 내린다.
    역할을 클라이언트가 정하면 승인자 화면을 아무나 열 수 있다 — 서버가 정한다.
    """
    role = serializers.SerializerMethodField()
    grantable_roles = serializers.SerializerMethodField()
    tier = serializers.SerializerMethodField()
    # 임시 비밀번호를 아직 안 바꿨다. 화면이 비밀번호 변경으로 보낸다
    must_change_password = serializers.SerializerMethodField()

    class Meta:
        model = User
        # superuser 는 역할이 없지만 모든 메뉴를 봐야 한다. 프론트가 판단하게 같이 내린다
        fields = (
            "id", "username", "email", "role", "is_superuser",
            # 등급은 역할과 다른 축이다(`users/tier.py`). 화면이 **누를 수
            # 없는 버튼을 안 그리려면** 둘을 구분할 수 있어야 한다 —
            # 서버가 403 으로 막지만, 눌러 본 뒤에야 알면 왜 막혔는지 모른다
            "tier",
            "grantable_roles", "must_change_password",
        )

    def get_tier(self, obj) -> str:
        """권한 등급. 판정은 `tier.tier_of` 하나다"""
        return tier_svc.tier_of(obj)

    def get_must_change_password(self, obj) -> bool:
        profile = getattr(obj, "profile", None)
        return bool(profile and profile.must_change_password)

    def get_role(self, obj) -> str | None:
        """역할이 없으면 null 이다. 프론트는 「역할 미지정」 화면을 띄운다"""
        return role_of(obj)

    def get_grantable_roles(self, obj) -> list[str]:
        """
        남에게 줄 수 있는 역할.

        화면이 부여 메뉴를 보일지, 어떤 선택지를 띄울지를 이 값으로 정한다.
        프론트가 규칙을 따로 들고 있으면 서버와 어긋난다.
        """
        return list(grantable_roles(obj))


class AccountCreateSerializer(serializers.Serializer):
    """
    접속 계정 발급. **계정 · 직원 연결 · 역할을 한 번에 받는다.**

    역할을 필수로 받는 이유 — 따로 두면 역할 없는 접속 계정이 쌓인다.
    모든 사원이 이 사이트에 들어올 필요도, 들어와서도 안 된다.

    비밀번호는 받지 않는다. **서버가 임시 비밀번호를 만들어 한 번만 보여 준다.**
    """

    employee_id = serializers.IntegerField()
    # 보안담당자가 입사준비에 적어 둔 구글 계정을 화면이 미리 채워 보낸다
    login_id = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(choices=UserProfile.Role.choices)


class AccountSerializer(serializers.ModelSerializer):
    """역할 부여 화면의 대상자 한 줄"""
    role = serializers.SerializerMethodField()
    # **누구인지**. 이게 비어 있으면 역할을 줄 수 없다 —
    # 역할은 계정이 아니라 회사의 사람에게 준다
    employee = serializers.SerializerMethodField()
    # 전권 중에서도 윗자리인가. 화면이 **못 거두는 줄에 버튼을 안 그리려면**
    # 줄마다 알아야 한다 (`users/tier.py`)
    tier = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "role", "employee",
            "is_superuser", "tier", "is_active",
        )

    def get_tier(self, obj) -> str:
        return tier_svc.tier_of(obj)

    def get_role(self, obj) -> str | None:
        profile = getattr(obj, "profile", None)
        return profile.role if profile else None

    def get_employee(self, obj) -> dict | None:
        profile = getattr(obj, "profile", None)
        if profile is None or profile.employee_id is None:
            return None
        return {
            "id": profile.employee_id,
            "name": profile.employee.employee_name,
            "employee_code": profile.employee.employee_code,
        }


class AccountEmployeeSerializer(serializers.Serializer):
    """
    계정이 누구인지 정한다. `null` 이면 연결을 끊는다 —
    사람이 바뀌었는데 못 끊으면 남의 이름으로 기록이 남는다.
    """
    employee_id = serializers.IntegerField(allow_null=True)


class TierAssignSerializer(serializers.Serializer):
    """
    등급 세우기.

    역할과 달리 **빈 값이 없다** — 등급은 모든 계정이 하나씩 갖는다.
    「등급 없음」을 허용하면 판정하는 자리마다 그걸 어느 쪽으로 볼지 갈린다.
    내리는 것은 `user` 로 세우는 것이다.
    """
    tier = serializers.ChoiceField(choices=UserProfile.Tier.choices)


class RoleAssignSerializer(serializers.Serializer):
    """
    역할 부여 요청.

    선택지를 고정 목록으로 두지 않는다 — 부를 수 있는 역할은 요청자마다 다르고,
    그 판정은 뷰가 grantable_roles() 로 한다. 여기서는 형식만 본다.
    """
    # 역할을 비우는 것(회수)도 허용한다. null 이면 아무것도 못 하는 계정이 된다
    role = serializers.ChoiceField(
        choices=UserProfile.Role.choices, allow_null=True,
    )



class PasswordChangeSerializer(serializers.Serializer):
    """
    본인이 자기 비밀번호를 바꾼다.

    현재 비밀번호를 받는 이유 — 자리를 비운 사이 남이 와서 바꾸는 것을 막는다.
    새 비밀번호의 형식은 여기서 보지 않는다. `AUTH_PASSWORD_VALIDATORS` 가
    유일한 기준이고, 서비스가 그것을 태운다(`provision._guard_password`) —
    두 곳에서 각자 보면 규칙이 갈라진다.
    """

    current_password = serializers.CharField()
    new_password = serializers.CharField()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class LoginSerializer(TokenObtainPairSerializer):
    """
    로그인. **기한이 지난 임시 비밀번호는 받지 않는다.**

    비밀번호가 맞아도 거절한다 — 전달이 늦어져 떠도는 값이 되면 안 된다.
    기한은 발급 때 정해진다(`provision.TEMP_PASSWORD_DAYS`).
    """

    def validate(self, attrs):
        data = super().validate(attrs)

        from users import provision

        if provision.temp_password_expired(self.user):
            raise serializers.ValidationError(
                "임시 비밀번호 사용 기한이 지났습니다. 담당자에게 재발급을 요청해 주세요."
            )
        return data


class AccountActiveSerializer(serializers.Serializer):
    """
    계정 잠금 · 다시 열기.

    사유를 **양쪽 다** 받는다. 왜 잠갔는지만큼 왜 다시 열었는지도 나중에
    물어볼 수 있어야 한다 — 그 답은 감사 이력에만 남는다.
    """

    is_active = serializers.BooleanField()
    reason = serializers.CharField()
