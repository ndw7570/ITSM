"""
남의 비밀번호를 다시 발급한다.

본인이 바꾸는 길(`PasswordChangeView`)과 **반대 방향**이다 — 현재 비밀번호를
묻지 않는다. 잊어버린 사람을 구하는 길이라 물으면 쓸 수가 없다.

그래서 **누가 눌렀는지가 유일한 방어선**이다. 등급 서열(`users/tier.py` 의
`RANK`)에서 2 이상인 셋만 통과한다 — 최고관리자 · 개발자 · 시스템관리자.
**관리자(`admin`, 1)는 못 한다.**
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from hr.models.common.audit import AuditEntry
from users.models import UserProfile
from users.provision import TEMP_PASSWORD_DAYS

User = get_user_model()


def actor(name, tier=UserProfile.Tier.USER, role=None):
    user = User.objects.create_user(username=f"pw-{name}", password="OldPass!2026x")
    UserProfile.objects.create(user=user, tier=tier, role=role)
    return user


def client_as(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def url(user):
    return f"/users/accounts/{user.pk}/password/reset/"


class WhoMayResetTest(TestCase):
    """★ 이 시험이 이 기능의 경계다"""

    def setUp(self):
        super().setUp()
        self.target = actor("target", role=UserProfile.Role.HR)

    def ok(self, tier):
        return client_as(actor(f"a{tier}", tier=tier)).post(url(self.target)).status_code

    def test_system_admin_may(self):
        self.assertEqual(self.ok(UserProfile.Tier.SYSTEM_ADMIN), 200)

    def test_developer_may(self):
        self.assertEqual(self.ok(UserProfile.Tier.DEVELOPER), 200)

    def test_super_admin_may(self):
        self.assertEqual(self.ok(UserProfile.Tier.SUPER_ADMIN), 200)

    def test_admin_may_not(self):
        """관리자는 역할을 줄 수 있지만 **남의 계정에 들어갈 수는 없다**"""
        self.assertEqual(self.ok(UserProfile.Tier.ADMIN), 403)

    def test_a_plain_user_may_not(self):
        self.assertEqual(self.ok(UserProfile.Tier.USER), 403)

    def test_a_strong_role_does_not_help(self):
        """
        역할은 보지 않는다. 비밀번호 재발급은 **그 계정으로 들어갈 수 있게 되는
        일**이라 결재선의 어느 자리냐와 무관하다.
        """
        hr = actor("hr-only", tier=UserProfile.Tier.USER, role=UserProfile.Role.HR)
        self.assertEqual(client_as(hr).post(url(self.target)).status_code, 403)

    def test_anonymous_may_not(self):
        self.assertIn(APIClient().post(url(self.target)).status_code, (401, 403))


class ResetTest(TestCase):
    def setUp(self):
        super().setUp()
        self.boss = actor("boss", tier=UserProfile.Tier.SYSTEM_ADMIN)
        self.target = actor("t", role=UserProfile.Role.HR)

    def reset(self):
        return client_as(self.boss).post(url(self.target))

    def test_the_password_actually_changes(self):
        res = self.reset()

        self.target.refresh_from_db()
        self.assertFalse(self.target.check_password("OldPass!2026x"))
        self.assertTrue(self.target.check_password(res.data["results"]["temp_password"]))

    def test_the_plaintext_comes_back_once(self):
        """목록·조회에는 안 실린다. 여기 한 번뿐이다"""
        got = self.reset().data["results"]

        self.assertTrue(got["temp_password"])
        self.assertEqual(got["temp_password_days"], TEMP_PASSWORD_DAYS)

    def test_it_is_marked_temporary_again(self):
        """
        만든 계정과 **같은 상태**로 되돌린다. 안 그러면 받은 사람이 임시
        비밀번호를 그대로 쓰고 산다.
        """
        self.reset()

        p = UserProfile.objects.get(user=self.target)
        self.assertTrue(p.must_change_password)
        self.assertIsNotNone(p.temp_password_expires_at)

    def test_it_leaves_a_trail(self):
        self.reset()

        row = AuditEntry.objects.filter(action="비밀번호 재발급").first()
        self.assertIsNotNone(row)
        self.assertEqual(row.actor_id, self.boss.pk)
        self.assertIn(self.target.username, row.detail)

    def test_the_trail_does_not_leak_the_password(self):
        """★ 이력을 볼 수 있는 사람이 곧 그 계정을 쓸 수 있게 되면 안 된다"""
        password = self.reset().data["results"]["temp_password"]

        row = AuditEntry.objects.get(action="비밀번호 재발급")
        self.assertNotIn(password, row.detail or "")

    def test_two_resets_give_different_passwords(self):
        first = self.reset().data["results"]["temp_password"]
        second = self.reset().data["results"]["temp_password"]

        self.assertNotEqual(first, second)

    def test_resetting_your_own_is_refused(self):
        """
        자기 것은 본인이 바꾸는 길로 간다 — 거기는 **현재 비밀번호를 묻는다.**
        이 길로 바꾸면 그 검사를 건너뛰는 셈이다.
        """
        res = client_as(self.boss).post(url(self.boss))

        self.assertEqual(res.status_code, 400)
        self.boss.refresh_from_db()
        self.assertTrue(self.boss.check_password("OldPass!2026x"))

    def test_a_missing_account_is_404(self):
        self.assertEqual(
            client_as(self.boss).post("/users/accounts/999999/password/reset/").status_code,
            404,
        )
