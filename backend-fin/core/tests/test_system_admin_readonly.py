"""
시스템 계정은 **업무를 고치지 않는다** (2026-11-02).

정책은 전부터 있었는데 **막는 코드가 없었다.** `has_role()` 이 `admin` 이상을
통과시키므로 시스템 관리자도 링크 발급 · 승인 · 확정이 그대로 됐다 —
실제로 입사 예정자 관리에서 링크 발급이 눌렸다.

여기서 보는 것은 **길목 하나가 전부 막는가** 다. 뷰마다 가드를 다는 방식은
하나 빠뜨리면 그 자리만 열린 채 남고 그 줄은 눈에 안 띈다.
"""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from hr.models.employee.employee import Employee
from users import tier as tier_svc
from users.models import UserProfile

User = get_user_model()
Tier = UserProfile.Tier


#: 업무 쓰기 주소 하나. **있는 주소여야** 「막혔다」와 「없다」가 안 섞인다
BUSINESS = "/api/hr/employee/"


def who(name: str, tier: str, role=None) -> User:
    user = User.objects.create_user(username=name, password="x")
    UserProfile.objects.create(
        user=user, role=role,
        employee=Employee.objects.create(employee_name=name, is_deleted=False),
    )
    tier_svc.set_tier(user, tier)
    user.refresh_from_db()
    return user


def detail_of(res) -> str:
    """미들웨어는 `JsonResponse` 라 `.data` 가 없다 - 본문을 직접 읽는다"""
    import json
    return json.loads(res.content or b"{}").get("detail", "")


class SystemAdminWriteTest(APITestCase):
    def setUp(self):
        self.sys = who("ro-sys", Tier.SYSTEM_ADMIN)
        # ★ `force_authenticate` 는 **DRF 요청에만** 사용자를 심는다. 미들웨어는
        #   그보다 먼저 돌아 `request.user` 가 비어 있어 **아무것도 안 막힌다** -
        #   실제로 이 시험이 404 로 통과할 뻔했다. 진짜 토큰을 박는다
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(self.sys)}",
        )

    def test_a_business_write_is_refused(self):
        """있는 주소든 없는 주소든 **쓰기면 길목에서 막힌다**"""
        res = self.client.post(BUSINESS, {}, format="json")

        self.assertEqual(res.status_code, 403, res.content)
        self.assertIn("권한 부여와 조회만", detail_of(res))

    def test_every_unsafe_method_is_refused(self):
        for call in (self.client.post, self.client.patch,
                     self.client.put, self.client.delete):
            res = call(f"{BUSINESS}1/", {}, format="json")

            self.assertEqual(res.status_code, 403, call.__name__)

    def test_reading_is_open(self):
        """**절차를 볼 수는 있어야** 운영이 된다. 403 이 아니면 통과다"""
        res = self.client.get(BUSINESS)

        self.assertEqual(res.status_code, 200, res.content)

    def test_granting_a_role_is_open(self):
        """이 계정이 **하라고 있는 일**이다"""
        target = who("ro-target", Tier.USER)

        res = self.client.patch(
            f"/users/accounts/{target.pk}/role/",
            {"role": UserProfile.Role.HR}, format="json",
        )

        self.assertEqual(res.status_code, 200, res.content)

    def test_setting_a_tier_is_open(self):
        target = who("ro-target2", Tier.USER, role=UserProfile.Role.HR)

        res = self.client.patch(
            f"/users/accounts/{target.pk}/tier/",
            {"tier": Tier.ADMIN}, format="json",
        )

        self.assertEqual(res.status_code, 200, res.content)

    def test_changing_my_own_password_is_open(self):
        """막으면 임시 비밀번호를 못 바꿔 **로그인 자체가 막힌다**"""
        res = self.client.post(
            "/users/password/",
            {"current_password": "x", "new_password": "Str0ng!pass9"},
            format="json",
        )

        self.assertNotEqual(res.status_code, 403, res.content)


class OtherTiersAreUntouchedTest(APITestCase):
    """★ **막는 것은 시스템 관리자 하나뿐이다.** 넓게 잡으면 앱이 죽는다"""

    def test_a_super_admin_still_writes(self):
        boss = who("ro-sup", Tier.SUPER_ADMIN, role=UserProfile.Role.HR)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(boss)}")

        res = self.client.post(BUSINESS, {}, format="json")

        # 400(값이 틀림)이어도 상관없다. **403 이 아니면** 길목은 안 막았다
        self.assertNotEqual(res.status_code, 403, res.content)

    def test_an_anonymous_write_is_not_mistaken_for_a_system_admin(self):
        """토큰이 없으면 **401 이 나가야** 한다 - 403 이면 다시 로그인하란 말이 안 나간다"""
        res = self.client.post(BUSINESS, {}, format="json")

        self.assertEqual(res.status_code, 401, res.content)
