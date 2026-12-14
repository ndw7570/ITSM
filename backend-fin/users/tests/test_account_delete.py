"""
계정 삭제 (2026-10-15 요청).

**잘못 발급한 계정을 치우는 자리다.** 퇴사·이직은 잠금이고, 그쪽은 되돌릴 수
있다. 여기는 되돌릴 수 없으므로 무엇이 남고 무엇이 사라지는지가 전부다.

    사원(Employee)          **남는다** — 이게 요청의 핵심이다
    역할·연결(UserProfile)   사라진다 — 계정에 딸린 것이다
    처리 이력(AuditEntry)    남는다 — `actor_name` 을 복사해 둔다
    결정 기록(`*_by`)        있으면 **막는다**
    마지막 수정자(`*_by`)     끊고 지운다
"""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from hr.models.common.audit import AuditEntry
from hr.models.employee.employee import Employee
from hr.models.employee.personnel_order import PersonnelOrder
from hr.models.employee.prep import PrepItem
from users import account_delete
from users.models import UserProfile

User = get_user_model()


def plain(name: str, role=UserProfile.Role.APPROVER, employee=None,
          tier=UserProfile.Tier.USER) -> User:
    """**지워지는 쪽이 기본이다** — 전체 권한 계정은 등급을 내려야 지워진다"""
    user = User.objects.create_user(username=name, password="x")
    UserProfile.objects.create(user=user, role=role, employee=employee, tier=tier)
    return user


def boss(name: str) -> User:
    """지우는 쪽. 계정을 지우는 것은 계정을 주는 것과 같은 문이다"""
    return plain(name, tier=UserProfile.Tier.ADMIN)


def root(name: str) -> User:
    return User.objects.create_superuser(username=name, password="x")


class DeleteTest(APITestCase):
    def setUp(self):
        self.hr = boss("del-boss")
        self.person = Employee.objects.create(employee_name="주재홍", is_deleted=False)
        self.target = plain("del-target", role=UserProfile.Role.REVIEWER,
                            employee=self.person)

    def remove(self, actor, target):
        self.client.force_authenticate(actor)
        return self.client.delete(f"/users/accounts/{target.pk}/")

    def test_a_clean_account_is_removed(self):
        res = self.remove(self.hr, self.target)

        self.assertEqual(res.status_code, 200, res.data)
        self.assertFalse(User.objects.filter(pk=self.target.pk).exists())

    def test_the_employee_stays(self):
        """요청의 핵심이다 — 계정을 지워도 그 사람은 회사에 남아 있다"""
        self.remove(self.hr, self.target)

        self.person.refresh_from_db()
        self.assertEqual(self.person.employee_name, "주재홍")
        self.assertFalse(self.person.is_deleted)

    def test_the_role_and_the_link_go_with_it(self):
        """역할은 계정에 붙는다. 계정이 없는데 역할만 남으면 주인 없는 권한이다"""
        pk = self.target.pk

        self.remove(self.hr, self.target)

        self.assertFalse(UserProfile.objects.filter(user_id=pk).exists())

    def test_the_same_address_can_be_issued_again(self):
        """치우는 일의 목적이다 — 잘못 적은 주소를 비워 다시 발급한다"""
        name = self.target.username

        self.remove(self.hr, self.target)

        User.objects.create_user(username=name, password="x")  # 터지지 않아야 한다

    def test_the_history_keeps_who_did_it(self):
        """`AuditEntry` 는 행위자명을 **복사**해 둔다 — 그래서 지워도 남는다"""
        AuditEntry.objects.create(
            actor_id=self.target.pk, actor_name="주재홍",
            actor_role=AuditEntry.ActorRole.REVIEWER, action="인사카드 검토",
        )

        self.remove(self.hr, self.target)

        row = AuditEntry.objects.get(action="인사카드 검토")
        self.assertEqual(row.actor_name, "주재홍")

    def test_removing_is_itself_recorded(self):
        self.remove(self.hr, self.target)

        self.assertTrue(
            AuditEntry.objects.filter(action="계정 삭제",
                                      detail__contains="주재홍").exists(),
        )


class DecisionGuardTest(APITestCase):
    """**누가 결정했나는 책임의 기록이다.** 지우면 알 수 없게 된다"""

    def setUp(self):
        self.hr = boss("guard-boss")
        self.target = plain("guard-target", role=UserProfile.Role.HR)

    def remove(self):
        self.client.force_authenticate(self.hr)
        return self.client.delete(f"/users/accounts/{self.target.pk}/")

    def test_an_approver_of_an_order_cannot_be_removed(self):
        PersonnelOrder.objects.create(approved_by=self.target.pk, is_deleted=False)

        res = self.remove()

        self.assertEqual(res.status_code, 409)
        self.assertTrue(User.objects.filter(pk=self.target.pk).exists())

    def test_the_refusal_says_what_and_how_many(self):
        """무엇이 걸렸는지 없으면 받는 쪽은 무엇을 해야 할지 모른다"""
        PersonnelOrder.objects.create(approved_by=self.target.pk, is_deleted=False)
        PersonnelOrder.objects.create(approved_by=self.target.pk, is_deleted=False)

        said = self.remove().data["detail"]

        self.assertIn("발령 승인", said)
        self.assertIn("2건", said)
        self.assertIn("잠가", said)      # 대신 무엇을 하면 되는지

    def test_a_decision_on_a_deleted_row_still_counts(self):
        """지운 발령도 되살릴 수 있다. 되살리면 승인자가 필요하다"""
        order = PersonnelOrder.objects.create(approved_by=self.target.pk,
                                              is_deleted=False)
        order.delete()

        self.assertEqual(self.remove().status_code, 409)

    def test_being_only_the_last_editor_does_not_block(self):
        """같은 사실이 처리 이력에 행위자명까지 남아 있다"""
        PrepItem.objects.create(
            employee=Employee.objects.create(employee_name="누구", is_deleted=False),
            kind="asset", owner_role="ga", label="자산 지급",
            updated_by=self.target.pk, is_deleted=False,
        )

        self.assertEqual(self.remove().status_code, 200)

    def test_the_last_editor_column_is_cut_not_left_dangling(self):
        """끊지 않으면 없는 계정을 가리킨 채 남는다 — FK 가 아니라 DB 가 안 막는다"""
        item = PrepItem.objects.create(
            employee=Employee.objects.create(employee_name="누구", is_deleted=False),
            kind="asset", owner_role="ga", label="자산 지급",
            updated_by=self.target.pk, is_deleted=False,
        )

        self.remove()

        item.refresh_from_db()
        self.assertIsNone(item.updated_by)


class WhoMayRemoveTest(APITestCase):
    def setUp(self):
        self.hr = boss("who-boss")
        self.target = plain("who-target")

    def remove(self, actor, target):
        self.client.force_authenticate(actor)
        return self.client.delete(f"/users/accounts/{target.pk}/")

    def test_nobody_removes_their_own_account(self):
        """스스로 지우면 되돌릴 사람이 없다 — 자기 역할을 못 바꾸는 것과 같은 이유"""
        res = self.remove(self.hr, self.hr)

        self.assertEqual(res.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.hr.pk).exists())

    def test_the_system_admin_is_never_removed(self):
        """마지막 열쇠다. 지우면 복구할 수단이 남지 않는다"""
        top = plain("who-sysadmin", tier=UserProfile.Tier.SYSTEM_ADMIN)

        res = self.remove(self.hr, top)

        self.assertEqual(res.status_code, 403)
        self.assertTrue(User.objects.filter(pk=top.pk).exists())

    def test_a_peer_admin_can_be_removed(self):
        """
        **등급을 먼저 내리지 않아도 된다** (2026-10-16).

        전에는 전체 권한 전부를 막았는데, 그러면 잘못 발급한 관리자 계정을
        치우는 데 한 단계가 더 붙는다. 실제로 지키는 것은 다른 셋이다 —
        자기 계정 · 윗등급 · 결정 기록.
        """
        peer = plain("who-admin", tier=UserProfile.Tier.ADMIN)

        self.assertEqual(self.remove(self.hr, peer).status_code, 200)

    def test_a_tier_without_granting_power_is_refused(self):
        """계정을 지우는 것은 계정을 주는 것과 같은 무게다 — 등급이 정한다"""
        general = plain("who-ga", role=UserProfile.Role.GENERAL_AFFAIRS)

        res = self.remove(general, self.target)

        self.assertEqual(res.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.target.pk).exists())


class ColumnMapTest(APITestCase):
    """
    **칸이 새로 생기면 여기서 운다.**

    `*_by` 칸은 FK 가 아니라 DB 가 막아 주지 않는다. 새 칸을 결정으로 볼지
    부수로 볼지는 **사람이 정해야 하는데**, 안 정하면 조용히 부수가 되어
    지워진다. 그래서 목록을 못 박아 둔다.
    """

    EXPECTED = {
        ("hr.DeptLevel1", "updated_by"),
        ("hr.DeptLevel2", "updated_by"),
        ("hr.DeptLevel3", "updated_by"),
        ("hr.Position", "updated_by"),
        ("hr.Attachment", "uploaded_by"),
        ("hr.EmploymentEvent", "updated_by"),
        ("hr.PrepItem", "updated_by"),
        ("hr.PersonnelOrder", "created_by"),
        ("hr.PersonnelOrder", "reviewed_by"),
        ("hr.PersonnelOrder", "approved_by"),
        ("hr.PersonnelOrder", "updated_by"),
        ("hr.AppointmentRequest", "updated_by"),
        ("hr.RecruitmentCandidate", "reviewed_by"),
        ("hr.RecruitmentCandidate", "confirmed_by"),
        ("hr.RecruitmentCandidate", "updated_by"),
        ("hr.PortalLink", "updated_by"),
    }

    def test_the_known_columns_have_not_changed(self):
        found = {(m._meta.label, f) for m, f in account_delete.by_columns()}

        self.assertEqual(found, self.EXPECTED)

    def test_every_decision_column_is_a_real_column(self):
        """오타가 나면 그 칸은 **세지 않은 채** 통과한다 — 가드가 조용히 빈다"""
        found = {(m._meta.label, f) for m, f in account_delete.by_columns()}

        self.assertTrue(set(account_delete.DECISIONS) <= found)

    def test_every_incidental_column_may_be_emptied(self):
        """null 을 못 받는 칸이 있으면 끊는 순간 터진다"""
        for model, name in account_delete.incidental_columns():
            with self.subTest(column=f"{model._meta.label}.{name}"):
                self.assertTrue(model._meta.get_field(name).null)
