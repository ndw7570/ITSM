"""
계정과 직원을 잇는다.

**역할은 직원에게 준다.** 검토자·승인자는 회사의 사람이지 계정이 아니다.
계정만 있고 직원 행이 없는 사람에게 역할을 주면, 감사 이력의 행위자가
「누구인지 모르는 로그인 아이디」로 남는다.

계정 생성(`register/`)과 직원 연결은 다른 일이라 자리를 나눈다 — 계정은
관리자가 만들고, 누구인지는 HR 이 안다.
"""
from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APITestCase

from hr.models.employee.employee import Employee
from users.models import UserProfile

User = get_user_model()


def account(username="staff", **over) -> User:
    user = User.objects.create_user(username=username, password="x", **over)
    return user


def granter(role=UserProfile.Role.APPROVER) -> User:
    user = account(f"granter-{role}")
    UserProfile.objects.create(user=user, role=role, tier=UserProfile.Tier.ADMIN)
    return user


def employee(name="홍길동") -> Employee:
    seq = Employee.objects.all_with_deleted().count() + 1
    return Employee.objects.create(
        employee_code=f"AC-{seq:04d}", employee_name=name, is_deleted=False,
    )


class LinkTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(granter())
        self.target = account()
        self.who = employee()

    def link(self, user_id, employee_id):
        return self.client.patch(
            f"/users/accounts/{user_id}/employee/", {"employee_id": employee_id},
            format="json",
        )

    def test_links_an_account_to_a_person(self):
        res = self.link(self.target.pk, self.who.employee_id)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["results"]["employee"]["name"], "홍길동")

    def test_the_system_account_is_never_linked(self):
        """
        **시스템 관리자 계정은 직원과 연결하지 않는다** (2026-10-11 결정).

        역할도 못 붙이는 계정인데 사람 이름만 붙으면, 화면에는 그 직원이 모든
        일을 할 수 있는 것처럼 보인다. 전권을 가진 것은 사람이 아니라 계정이다.
        """
        root = account("interx_admin", is_superuser=True, is_staff=True)
        self.client.force_authenticate(account("interx_admin2", is_superuser=True, is_staff=True))

        res = self.link(root.pk, self.who.employee_id)

        self.assertEqual(res.status_code, 409)
        self.assertFalse(UserProfile.objects.filter(user=root).exists())

    def test_the_system_account_does_not_block_a_real_one(self):
        """
        이 시험이 위 규칙의 이유다. 한 직원은 계정 하나이므로, 관리자 계정에
        붙여 두면 **그 사람의 진짜 업무 계정을 만들 수 없다**
        """
        account("interx_admin", is_superuser=True, is_staff=True)

        res = self.link(self.target.pk, self.who.employee_id)

        self.assertEqual(res.status_code, 200)

    def test_unlink_with_null(self):
        self.link(self.target.pk, self.who.employee_id)

        res = self.link(self.target.pk, None)

        self.assertIsNone(res.data["results"]["employee"])

    def test_unknown_employee_is_404(self):
        self.assertEqual(self.link(self.target.pk, 999999).status_code, 404)

    def test_one_person_one_account(self):
        """
        한 사람이 계정 둘을 들면 감사 이력이 갈라진다 — 같은 사람의 행위가
        두 아이디로 남아 「이 사람이 무엇을 했나」에 답할 수 없다.
        """
        self.link(self.target.pk, self.who.employee_id)
        other = account("another")

        res = self.link(other.pk, self.who.employee_id)

        self.assertEqual(res.status_code, 409)

    def test_only_granters_may_link(self):
        """역할을 줄 수 없는 사람이 누구인지를 정할 수도 없다"""
        plain = account("plain")
        UserProfile.objects.create(user=plain, role=UserProfile.Role.HR)
        self.client.force_authenticate(plain)

        self.assertEqual(self.link(self.target.pk, self.who.employee_id).status_code, 403)

    def test_leaves_an_audit_entry(self):
        from hr.models.common.audit import AuditEntry

        self.link(self.target.pk, self.who.employee_id)

        self.assertTrue(AuditEntry.objects.filter(action__contains="직원 연결").exists())


class RoleNeedsAPersonTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(granter())
        self.target = account()

    def grant(self, role="hr"):
        return self.client.patch(
            f"/users/accounts/{self.target.pk}/role/", {"role": role}, format="json",
        )

    def test_unlinked_account_cannot_get_a_role(self):
        """이 테스트가 이 파일의 이유다. 직원이 아닌 사람은 역할을 못 받는다"""
        res = self.grant()

        self.assertEqual(res.status_code, 409)
        self.assertIn("직원", str(res.data))

    def test_linked_account_can(self):
        self.client.patch(
            f"/users/accounts/{self.target.pk}/employee/",
            {"employee_id": employee().employee_id}, format="json",
        )

        res = self.grant()
        self.assertEqual(res.status_code, 200)
        # 응답이 방금 준 역할을 실어야 한다 — 캐시된 profile 을 읽으면 null 이 나간다
        self.assertEqual(res.data["results"]["role"], "hr")

    def test_revoking_needs_no_person(self):
        """회수는 언제나 된다 — 막으면 잘못 준 역할을 뗄 수 없다"""
        self.assertEqual(self.grant(role=None).status_code, 200)

    def test_superuser_is_exempt(self):
        """개발자 계정은 직원이 아니다. 행위는 감사 이력에 system 으로 남는다"""
        su = account("root", is_superuser=True, is_staff=True)
        self.client.force_authenticate(su)
        res = self.client.patch(
            f"/users/accounts/{self.target.pk}/role/", {"role": "hr"}, format="json",
        )
        self.assertEqual(res.status_code, 409)  # 대상이 직원이 아닌 것은 그대로 막힌다


class AccountListTest(APITestCase):
    def test_list_says_who_each_account_is(self):
        """누구인지 모르면 역할을 줄 수 없다 — 화면이 그 칸을 보여 줘야 한다"""
        self.client.force_authenticate(granter())
        target = account()
        self.client.patch(
            f"/users/accounts/{target.pk}/employee/",
            {"employee_id": employee("김철수").employee_id}, format="json",
        )

        res = self.client.get("/users/accounts/")
        row = next(r for r in res.data["results"] if r["id"] == target.pk)

        self.assertEqual(row["employee"]["name"], "김철수")


class ListQueryCountTest(APITestCase):
    """
    계정이 늘어도 쿼리 수가 늘면 안 된다. 직렬화가 줄마다 `profile.employee` 를
    읽는 구조였는데, 화면에서 사람 이름을 보여 주기 시작하면서 드러났다.
    """

    def test_does_not_grow_with_the_number_of_accounts(self):
        self.client.force_authenticate(granter())

        def hit():
            with CaptureQueriesContext(connection) as q:
                self.client.get("/users/accounts/")
            return len(q)

        before = hit()
        for i in range(5):
            user = account(f"bulk-{i}")
            UserProfile.objects.create(
                user=user, employee=Employee.objects.create(
                    employee_name=f"벌크{i}", employee_code=f"BK-{i}", is_deleted=False,
                ),
            )

        self.assertEqual(hit(), before)
