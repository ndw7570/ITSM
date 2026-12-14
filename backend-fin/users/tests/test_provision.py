"""
접속 계정 발급 — 이 사이트에 로그인할 수 있게 하는 자리.

**입사준비의 「계정 생성」과 다른 일이다.** 그쪽은 보안담당자가 구글·MS 등
사내 계정을 만드는 작업이고, 여기는 HR 이 사이트 접속 권한을 주는 일이다.
이어지는 곳은 하나뿐 — **로그인 ID 로 구글 계정을 갖다 쓴다.**

모든 사원이 들어올 필요도, 들어와서도 안 된다. 그래서 **역할을 필수로** 받는다 —
계정만 먼저 만들 수 있으면 역할 없는 접속 계정이 쌓인다.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from hr.models.employee.employee import Employee
from hr.models.employee.prep import PrepItem, PrepKind, PrepPart
from users import provision
from users.models import UserProfile

User = get_user_model()
GOOD = "Hr-ems!2026#pw"


def employee(name="홍길동") -> Employee:
    seq = Employee.objects.all_with_deleted().count() + 1
    return Employee.objects.create(
        employee_code=f"PV-{seq:04d}", employee_name=name, is_deleted=False,
    )


def granter(role=UserProfile.Role.APPROVER, tier=UserProfile.Tier.ADMIN) -> User:
    user = User.objects.create_user(username=f"granter-{role}-{tier}", password=GOOD)
    # 계정 발급·역할 부여는 **등급**이 정한다 (2026-10-15). 역할이 승인자여도
    # 등급이 `user` 면 못 주고, 보안담당이어도 admin 이면 준다
    UserProfile.objects.create(user=user, role=role, tier=tier)
    return user


def google(e: Employee, value: str) -> PrepPart:
    item = PrepItem.objects.create(
        employee=e, kind=PrepKind.ACCOUNT, owner_role="sec", label="계정 생성",
        status=PrepItem.Status.WAITING, due_days=0, remind_count=0, is_deleted=False,
    )
    return PrepPart.objects.create(
        prep_item=item, part_key="google", label="구글 계정",
        confirm_by="value", result_value=value, is_done=True, is_deleted=False,
    )


class GoogleAccountTest(APITestCase):
    """회사 메일이 사는 자리는 **하나**다 — 보안담당자가 적는 그 칸"""

    def test_reads_what_security_wrote(self):
        e = employee()
        google(e, "hong@interxlab.com")

        self.assertEqual(provision.google_account_of(e), "hong@interxlab.com")

    def test_empty_when_security_has_not_written_it_yet(self):
        self.assertEqual(provision.google_account_of(employee()), "")

    def test_the_employee_row_no_longer_carries_it(self):
        """읽는 곳만 넷이고 채우는 곳이 없던 칸이다 — 7명 전원 비어 있었다(`0028`)"""
        self.assertNotIn("company_email", {f.name for f in Employee._meta.fields})


class CreateTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(granter())
        self.who = employee()

    def create(self, **over):
        body = {
            "employee_id": self.who.employee_id,
            "login_id": "hong@interxlab.com",
            "role": UserProfile.Role.HR,
        }
        body.update(over)
        return self.client.post(reverse("accounts"), body, format="json")

    def test_makes_the_account_link_and_role_at_once(self):
        res = self.create()

        self.assertEqual(res.status_code, 201)
        profile = UserProfile.objects.get(user__username="hong@interxlab.com")
        self.assertEqual(profile.employee_id, self.who.employee_id)
        self.assertEqual(profile.role, UserProfile.Role.HR)

    def test_everyone_is_a_plain_user(self):
        """Django admin 접근과 이 앱의 권한은 다른 축이다 — 권한은 role 하나가 정한다"""
        self.create()

        user = User.objects.get(username="hong@interxlab.com")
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

        user = User.objects.get(username="hong@interxlab.com")
        self.assertNotEqual(user.password, res.data["results"]["temp_password"])
        self.assertTrue(user.check_password(res.data["results"]["temp_password"]))

    def test_a_role_is_required(self):
        """역할 없는 접속 계정이 쌓이면 안 된다"""
        res = self.create(role="")

        self.assertEqual(res.status_code, 400)
        self.assertFalse(User.objects.filter(username="hong@interxlab.com").exists())

    def test_an_admin_may_issue_with_any_role(self):
        """
        **등급이 admin 이면 모든 역할을 줄 수 있다** (2026-10-15).

        전에는 역할이 역할을 줬다 — 검토자는 승인자를 못 만들었다. 그러면
        역할 표 하나가 「결재선의 자리」와 「누가 누구를 세우나」 둘을 뜻하게
        되고, 승인자가 승인자를 임명하는 길이 열린다.
        """
        self.client.force_authenticate(granter(UserProfile.Role.REVIEWER))

        res = self.create(role=UserProfile.Role.APPROVER)

        self.assertEqual(res.status_code, 201, res.data)

    def test_a_plain_user_cannot_issue_whatever_their_role(self):
        """역할이 승인자여도 등급이 `user` 면 못 낸다 — 세우는 일은 등급의 일이다"""
        self.client.force_authenticate(
            granter(UserProfile.Role.APPROVER, tier=UserProfile.Tier.USER),
        )

        self.assertEqual(self.create().status_code, 403)

    def test_a_duplicate_login_id_is_refused(self):
        self.create()

        res = self.create(employee_id=employee("성춘향").employee_id)

        self.assertEqual(res.status_code, 400)

    def test_one_employee_one_account(self):
        """같은 사람의 행위가 두 아이디로 남으면 「누가 무엇을 했나」에 답할 수 없다"""
        self.create()

        res = self.create(login_id="hong2@interxlab.com")

        self.assertEqual(res.status_code, 400)

    def test_nothing_is_left_behind_when_it_fails(self):
        """한 트랜잭션이라 반쯤 만들어진 계정이 남으면 안 된다"""
        self.create()
        before = User.objects.count()

        self.create(login_id="hong2@interxlab.com")  # 한 직원 : 한 계정 위반

        self.assertEqual(User.objects.count(), before)

    def test_outsiders_cannot_issue(self):
        self.client.force_authenticate(
            granter(UserProfile.Role.SECURITY, tier=UserProfile.Tier.USER),
        )

        self.assertEqual(self.create().status_code, 403)


class PasswordChangeTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(granter())
        self.who = employee()
        res = self.client.post(reverse("accounts"), {
            "employee_id": self.who.employee_id,
            "login_id": "hong@interxlab.com",
            "role": UserProfile.Role.HR,
        }, format="json")
        self.temp = res.data["results"]["temp_password"]
        self.user = User.objects.get(username="hong@interxlab.com")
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
        who = employee()
        user, password = provision.create_account(
            who, login_id="hong@interxlab.com", role=UserProfile.Role.HR,
        )
        UserProfile.objects.filter(user=user).update(
            temp_password_expires_at=timezone.now() - timedelta(days=1),
        )

        res = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "hong@interxlab.com", "password": password}, format="json",
        )

        self.assertEqual(res.status_code, 400)

    def test_a_fresh_one_can(self):
        who = employee()
        _, password = provision.create_account(
            who, login_id="hong@interxlab.com", role=UserProfile.Role.HR,
        )

        res = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "hong@interxlab.com", "password": password}, format="json",
        )

        self.assertEqual(res.status_code, 200)

    def test_changing_it_clears_the_expiry(self):
        who = employee()
        user, password = provision.create_account(
            who, login_id="hong@interxlab.com", role=UserProfile.Role.HR,
        )

        provision.change_password(user, current=password, new=GOOD)

        profile = UserProfile.objects.get(user=user)
        self.assertFalse(profile.must_change_password)
        self.assertIsNone(profile.temp_password_expires_at)


class LockTest(APITestCase):
    """
    **지우지 않고 잠근다.** 퇴사·휴직은 「지우는 일」이 아니다.

    재입사하면 **같은 계정을 다시 연다** — 재채용이 같은 `Employee` 행을 그대로
    쓰는 것과 같은 이유다. 그래서 잠글 때 직원 연결과 역할을 건드리지 않는다.
    """

    def setUp(self):
        super().setUp()
        self.actor = granter()
        self.client.force_authenticate(self.actor)
        self.who = employee()
        self.user, self.password = provision.create_account(
            self.who, login_id="hong@interxlab.com", role=UserProfile.Role.HR,
        )

    def lock(self, user=None, **over):
        body = {"is_active": False, "reason": "퇴사"}
        body.update(over)
        return self.client.patch(
            reverse("account-active", args=[(user or self.user).pk]), body, format="json",
        )

    def test_locking_leaves_the_row_and_the_link(self):
        res = self.lock()

        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        profile = UserProfile.objects.get(user=self.user)
        self.assertFalse(self.user.is_active)
        self.assertEqual(profile.employee_id, self.who.employee_id)
        self.assertEqual(profile.role, UserProfile.Role.HR)

    def test_a_locked_account_cannot_log_in(self):
        self.lock()

        res = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "hong@interxlab.com", "password": self.password}, format="json",
        )

        self.assertEqual(res.status_code, 401)

    def test_a_live_token_stops_working_at_once(self):
        """
        이 시험이 중요하다. 액세스 토큰 30분을 기다리지 않는다 — SimpleJWT 가
        요청마다 사용자를 다시 읽어 `is_active` 를 본다.
        """
        tokens = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "hong@interxlab.com", "password": self.password}, format="json",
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
        self.assertEqual(UserProfile.objects.get(user=self.user).role, UserProfile.Role.HR)

    def test_a_second_account_is_still_refused(self):
        """다시 여는 것이 답이라 둘째 계정을 만들 길은 열지 않는다"""
        self.lock()

        res = self.client.post(reverse("accounts"), {
            "employee_id": self.who.employee_id,
            "login_id": "hong2@interxlab.com",
            "role": UserProfile.Role.HR,
        }, format="json")

        self.assertEqual(res.status_code, 400)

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
        top = granter(UserProfile.Role.HR, tier=UserProfile.Tier.SYSTEM_ADMIN)

        self.assertEqual(self.lock(user=top).status_code, 403)

    def test_a_plain_admin_can_be_locked(self):
        """
        **등급을 먼저 내리지 않아도 된다** (2026-10-16).

        전에는 전체 권한 전부를 막았다. 그러면 **퇴사한 관리자 계정을 못
        잠근다** — 잠그는 일이 가장 흔한 대상이 바로 그쪽이다.
        """
        boss = granter(UserProfile.Role.REVIEWER, tier=UserProfile.Tier.ADMIN)

        self.assertEqual(self.lock(user=boss).status_code, 200)

    def test_outsiders_cannot_lock(self):
        self.client.force_authenticate(
            granter(UserProfile.Role.SECURITY, tier=UserProfile.Tier.USER),
        )

        self.assertEqual(self.lock().status_code, 403)

    def test_the_reason_is_written_down(self):
        from hr.models.common.audit import AuditEntry

        self.lock(reason="2026-10-31 퇴사")

        entry = AuditEntry.objects.get(action="계정 잠금")
        self.assertIn("2026-10-31 퇴사", entry.detail)
