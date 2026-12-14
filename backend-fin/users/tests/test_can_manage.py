from rest_framework.test import APITestCase

from users import tier as tier_svc
from users.models import UserProfile
from users.tests.test_tier import who

Tier = UserProfile.Tier


class HigherTierIsUntouchableTest(APITestCase):

    def setUp(self):
        self.master = who("m-master", Tier.SYSTEM_ADMIN)
        self.super_admin = who("m-super", Tier.SUPER_ADMIN)
        self.admin = who("m-admin", Tier.ADMIN)
        self.peer_admin = who("m-admin2", Tier.ADMIN)

    def as_actor(self, actor):
        self.client.force_authenticate(actor)
        return self.client

    def test_super_admin_cannot_reset_master_password(self):
        res = self.as_actor(self.super_admin).post(f"/users/accounts/{self.master.pk}/password/reset/")
        self.assertEqual(res.status_code, 403)

    def test_admin_cannot_lock_super_admin(self):
        res = self.as_actor(self.admin).patch(
            f"/users/accounts/{self.super_admin.pk}/active/",
            {"is_active": False, "reason": "x"}, format="json",
        )
        self.assertEqual(res.status_code, 403)
        self.super_admin.refresh_from_db()
        self.assertTrue(self.super_admin.is_active)

    def test_admin_cannot_delete_super_admin(self):
        res = self.as_actor(self.admin).delete(f"/users/accounts/{self.super_admin.pk}/")
        self.assertEqual(res.status_code, 403)

    def test_admin_cannot_relink_super_admin_employee(self):
        before = self.super_admin.profile.employee_id
        res = self.as_actor(self.admin).patch(
            f"/users/accounts/{self.super_admin.pk}/employee/",
            {"employee_id": None}, format="json",
        )
        self.assertEqual(res.status_code, 403)
        self.assertEqual(UserProfile.objects.get(user=self.super_admin).employee_id, before)

    def test_same_tier_is_still_allowed(self):
        res = self.as_actor(self.admin).patch(
            f"/users/accounts/{self.peer_admin.pk}/active/",
            {"is_active": False, "reason": "x"}, format="json",
        )
        self.assertEqual(res.status_code, 200)

    def test_one_function_decides(self):
        self.assertTrue(tier_svc.can_manage(self.admin, self.peer_admin))
        self.assertTrue(tier_svc.can_manage(self.master, self.admin))
        self.assertFalse(tier_svc.can_manage(self.admin, self.super_admin))
