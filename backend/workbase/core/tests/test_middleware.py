from rest_framework.test import APITestCase

from workbase.accounts.models import UserProfile
from workbase.core.tests.helpers import bearer, login, make_user


class AccountGuardMiddlewareTests(APITestCase):
    def test_system_admin_cannot_write_business_data(self):
        make_user("root", tier=UserProfile.Tier.SYSTEM_ADMIN)
        bearer(self.client, login(self.client, "root")["access"])
        response = self.client.post("/api/notes/", {"note_name": "x"}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertIn("시스템 관리자", response.json()["detail"])

    def test_system_admin_can_still_read(self):
        make_user("root", tier=UserProfile.Tier.SYSTEM_ADMIN)
        bearer(self.client, login(self.client, "root")["access"])
        self.assertEqual(self.client.get("/api/notes/").status_code, 200)

    def test_temp_password_blocks_everything_but_password_change(self):
        user = make_user("fresh", role="operator")
        UserProfile.objects.filter(user=user).update(must_change_password=True)
        bearer(self.client, login(self.client, "fresh")["access"])
        blocked = self.client.get("/api/notes/")
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.json()["code"], "password_change_required")
        self.assertEqual(self.client.get("/users/me/").status_code, 200)

    def test_broken_token_left_to_drf(self):
        bearer(self.client, "not-a-token")
        self.assertEqual(self.client.get("/api/notes/").status_code, 401)
