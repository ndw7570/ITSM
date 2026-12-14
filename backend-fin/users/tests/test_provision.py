"""
접속 계정 발급 · 비밀번호 변경 · 임시 비밀번호 기한 · 잠금.

역할을 **필수로** 받는다 — 계정만 먼저 만들 수 있으면 역할 없는 접속 계정이 쌓인다.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from users import provision
from users.models import UserProfile

User = get_user_model()
GOOD = "Hr-ems!2026#pw"


def granter(role="apr", tier=UserProfile.Tier.ADMIN) -> User:
    user = User.objects.create_user(username=f"granter-{role}-{tier}", password=GOOD)
    # 계정 발급·역할 부여는 **등급**이 정한다 (2026-10-15). 역할이 승인자여도
    # 등급이 `user` 면 못 주고, 보안담당이어도 admin 이면 준다
    UserProfile.objects.create(user=user, role=role, tier=tier)
    return user


class CreateTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(granter())

    def create(self, **over):
        body = {
            "login_id": "user1@example.com",
            "role": "hr",
        }
        body.update(over)
        return self.client.post(reverse("accounts"), body, format="json")

    def test_makes_the_account_and_role_at_once(self):
        res = self.create()

        self.assertEqual(res.status_code, 201)
        profile = UserProfile.objects.get(user__username="user1@example.com")
        self.assertEqual(profile.role, "hr")

    def test_everyone_is_a_plain_user(self):
        """Django admin 접근과 이 앱의 권한은 다른 축이다 — 권한은 role 하나가 정한다"""
        self.create()

        user = User.objects.get(username="user1@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_the_temp_password_comes_back_once(self):
        res = self.create()

        self.assertIn("temp_password", res.data["results"])
        self.assertEqual(len(res.data["results"]["temp_password"]), provision.TEMP_PASSWORD_LENGTH)

    def test_the_temp_password_is_never_in_the_list(self):
        """이 단언이 중요하다 — 목록에 한 번 실리면 아무나 남의 것을 본다"""
        self.create()

        rows = self.client.get(reverse("accounts")).data["results"]
        for row in rows:
            self.assertNotIn("temp_password", row)

    def test_it_is_only_a_hash_on_disk(self):
        res = self.create()

        user = User.objects.get(username="user1@example.com")
        self.assertNotEqual(user.password, res.data["results"]["temp_password"])
        self.assertTrue(user.check_password(res.data["results"]["temp_password"]))

    def test_a_role_is_required(self):
        """역할 없는 접속 계정이 쌓이면 안 된다"""
        res = self.create(role="")

        self.assertEqual(res.status_code, 400)
        self.assertFalse(User.objects.filter(username="user1@example.com").exists())

    def test_an_admin_may_issue_with_any_role(self):
        """
        **등급이 admin 이면 모든 역할을 줄 수 있다** (2026-10-15).

        전에는 역할이 역할을 줬다 — 검토자는 승인자를 못 만들었다. 그러면
        역할 표 하나가 「결재선의 자리」와 「누가 누구를 세우나」 둘을 뜻하게
        되고, 승인자가 승인자를 임명하는 길이 열린다.
        """
        self.client.force_authenticate(granter("rev"))

        res = self.create(role="apr")

        self.assertEqual(res.status_code, 201, res.data)

    def test_a_plain_user_cannot_issue_whatever_their_role(self):
        """역할이 승인자여도 등급이 `user` 면 못 낸다 — 세우는 일은 등급의 일이다"""
        self.client.force_authenticate(
            granter("apr", tier=UserProfile.Tier.USER),
        )

        self.assertEqual(self.create().status_code, 403)

    def test_a_duplicate_login_id_is_refused(self):
        self.create()

        res = self.create()

        self.assertEqual(res.status_code, 400)

    def test_outsiders_cannot_issue(self):
        self.client.force_authenticate(
            granter("sec", tier=UserProfile.Tier.USER),
        )

        self.assertEqual(self.create().status_code, 403)


class PasswordChangeTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(granter())
        res = self.client.post(reverse("accounts"), {
            "login_id": "user1@example.com",
            "role": "hr",
        }, format="json")
        self.temp = res.data["results"]["temp_password"]
        self.user = User.objects.get(username="user1@example.com")
        self.client.force_authenticate(self.user)

    def change(self, **over):
        body = {"current_password": self.temp, "new_password": GOOD}
        body.update(over)
        return self.client.post(reverse("password-change"), body, format="json")

    def test_the_flag_is_on_until_they_change_it(self):
        me = self.client.get(reverse("me")).data["results"]
        self.assertTrue(me["must_change_password"])

        self.change()

        self.assertFalse(self.client.get(reverse("me")).data["results"]["must_change_password"])

    def test_the_new_password_works(self):
        self.change()

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(GOOD))

    def test_the_current_password_must_match(self):
        """자리를 비운 사이 남이 와서 바꾸는 것을 막는다"""
        res = self.change(current_password="아무거나")

        self.assertEqual(res.status_code, 400)

    def test_a_weak_password_is_refused(self):
        """
        이 시험이 중요하다. 전에는 `validate_password()` 를 아무도 부르지 않아
        settings 의 검증기 넷이 **돌지 않았다** — `12345678` 이 통과했다.
        """
        res = self.change(new_password="12345678")

        self.assertEqual(res.status_code, 400)

    def test_the_same_password_is_refused(self):
        self.assertEqual(self.change(new_password=self.temp).status_code, 400)

    def test_a_role_less_account_may_still_change_it(self):
        """막으면 바꿀 길이 없어진다"""
        UserProfile.objects.filter(user=self.user).update(role=None)

        self.assertEqual(self.change().status_code, 200)


class ExpiryTest(APITestCase):
    def test_an_expired_temp_password_cannot_log_in(self):
        """비밀번호가 맞아도 거절한다 — 떠도는 값이 되면 안 된다"""
        user, password = provision.create_account(
            login_id="user1@example.com", role="hr",
        )
        UserProfile.objects.filter(user=user).update(
            temp_password_expires_at=timezone.now() - timedelta(days=1),
        )

        res = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "user1@example.com", "password": password}, format="json",
        )

        self.assertEqual(res.status_code, 400)

    def test_a_fresh_one_can(self):
        _, password = provision.create_account(
            login_id="user1@example.com", role="hr",
        )

        res = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "user1@example.com", "password": password}, format="json",
        )

        self.assertEqual(res.status_code, 200)

    def test_changing_it_clears_the_expiry(self):
        user, password = provision.create_account(
            login_id="user1@example.com", role="hr",
        )

        provision.change_password(user, current=password, new=GOOD)

        profile = UserProfile.objects.get(user=user)
        self.assertFalse(profile.must_change_password)
        self.assertIsNone(profile.temp_password_expires_at)


class LockTest(APITestCase):
    """
    **지우지 않고 잠근다.** 퇴사·휴직은 「지우는 일」이 아니다.

    돌아오면 **같은 계정을 다시 연다.** 그래서 잠글 때 역할을 건드리지 않는다.
    """

    def setUp(self):
        super().setUp()
        self.actor = granter()
        self.client.force_authenticate(self.actor)
        self.user, self.password = provision.create_account(
            login_id="user1@example.com", role="hr",
        )

    def lock(self, user=None, **over):
        body = {"is_active": False, "reason": "퇴사"}
        body.update(over)
        return self.client.patch(
            reverse("account-active", args=[(user or self.user).pk]), body, format="json",
        )

    def test_locking_keeps_the_row_and_the_role(self):
        res = self.lock()

        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        profile = UserProfile.objects.get(user=self.user)
        self.assertFalse(self.user.is_active)
        self.assertEqual(profile.role, "hr")

    def test_a_locked_account_cannot_log_in(self):
        self.lock()

        res = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "user1@example.com", "password": self.password}, format="json",
        )

        self.assertEqual(res.status_code, 401)

    def test_a_live_token_stops_working_at_once(self):
        """
        이 시험이 중요하다. 액세스 토큰 30분을 기다리지 않는다 — SimpleJWT 가
        요청마다 사용자를 다시 읽어 `is_active` 를 본다.
        """
        tokens = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "user1@example.com", "password": self.password}, format="json",
        ).data
        self.client.force_authenticate(self.actor)
        self.lock()

        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        res = self.client.get(reverse("me"))

        self.assertEqual(res.status_code, 401)

    def test_reopening_brings_the_same_account_back(self):
        """재입사자는 새 계정이 아니라 그 계정을 다시 연다"""
        self.lock()

        res = self.client.patch(
            reverse("account-active", args=[self.user.pk]),
            {"is_active": True, "reason": "재입사"}, format="json",
        )

        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertEqual(UserProfile.objects.get(user=self.user).role, "hr")

    def test_a_reason_is_required(self):
        self.assertEqual(self.lock(reason="  ").status_code, 400)

    def test_the_same_state_twice_is_refused(self):
        """뜻 없는 이력만 늘어난다"""
        self.lock()

        self.assertEqual(self.lock().status_code, 409)

    def test_you_cannot_lock_yourself_out(self):
        res = self.lock(user=self.actor)

        self.assertEqual(res.status_code, 403)

    def test_the_system_admin_cannot_be_locked(self):
        """
        마지막 열쇠다. 잠그면 복구할 수단이 남지 않는다.

        **`is_superuser` 로 만들지 않는다** — 그 불리언은 Django 퍼미션 축이고
        이제 시스템 관리자만 갖는다. 앱의 전권은 등급이다 (2026-10-15).
        """
        # setUp 의 행위자와 이름이 겹치지 않게 역할을 달리 준다
        top = granter("hr", tier=UserProfile.Tier.SYSTEM_ADMIN)

        self.assertEqual(self.lock(user=top).status_code, 403)

    def test_a_plain_admin_can_be_locked(self):
        """
        **등급을 먼저 내리지 않아도 된다** (2026-10-16).

        전에는 전체 권한 전부를 막았다. 그러면 **퇴사한 관리자 계정을 못
        잠근다** — 잠그는 일이 가장 흔한 대상이 바로 그쪽이다.
        """
        boss = granter("rev", tier=UserProfile.Tier.ADMIN)

        self.assertEqual(self.lock(user=boss).status_code, 200)

    def test_outsiders_cannot_lock(self):
        self.client.force_authenticate(
            granter("sec", tier=UserProfile.Tier.USER),
        )

        self.assertEqual(self.lock().status_code, 403)

    def test_the_reason_is_written_down(self):
        from core.models.audit import AuditEntry

        self.lock(reason="2026-10-31 퇴사")

        entry = AuditEntry.objects.get(action="계정 잠금")
        self.assertIn("2026-10-31 퇴사", entry.detail)
