from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from workbase.accounts.models import UserProfile
from workbase.audit.models import AuditEntry
from workbase.core.tests.helpers import bearer, login, make_user
from testproject.sample.models import Note

Tier = UserProfile.Tier
User = get_user_model()


class AccountGuardTests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin", role="operator", tier=Tier.ADMIN)
        self.boss = make_user("boss", tier=Tier.SUPER_ADMIN)
        self.agent = make_user("agent", role="agent")
        bearer(self.client, login(self.client, "admin")["access"])

    def test_admin_cannot_lock_higher_account(self):
        response = self.client.patch(f"/users/accounts/{self.boss.pk}/active/",
                                     {"is_active": False, "reason": "퇴사"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_delete_higher_account(self):
        self.assertEqual(self.client.delete(f"/users/accounts/{self.boss.pk}/").status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.boss.pk).exists())

    def test_admin_cannot_rename_higher_account(self):
        response = self.client.patch(f"/users/accounts/{self.boss.pk}/profile/",
                                     {"display_name": "가짜"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_lock_cuts_sessions(self):
        agent_tokens = login(self.client, "agent")
        bearer(self.client, login(self.client, "admin")["access"])
        response = self.client.patch(f"/users/accounts/{self.agent.pk}/active/",
                                     {"is_active": False, "reason": "퇴사"}, format="json")
        self.assertEqual(response.status_code, 200)
        bearer(self.client, agent_tokens["access"])
        self.assertEqual(self.client.get("/users/me/").status_code, 401)

    def test_create_account_returns_temp_password_once(self):
        response = self.client.post("/users/accounts/", {
            "login_id": "new@interx.test", "display_name": "새사람", "role": "requester",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        body = response.json()["results"]
        created = User.objects.get(username="new@interx.test")
        self.assertTrue(created.check_password(body["temp_password"]))
        self.assertTrue(created.profile.must_change_password)
        self.assertEqual(AuditEntry.objects.filter(action="접속 계정 발급").count(), 1)
        listed = self.client.get("/users/accounts/").json()["results"]
        self.assertTrue(all("temp_password" not in row for row in listed))

    def test_unknown_role_rejected(self):
        response = self.client.post("/users/accounts/", {
            "login_id": "x@interx.test", "display_name": "x", "role": "hr",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_plain_user_cannot_manage_accounts(self):
        bearer(self.client, login(self.client, "agent")["access"])
        self.assertEqual(self.client.get("/users/accounts/").status_code, 403)


class TierAssignTests(APITestCase):
    def test_createsuperuser_account_counts_as_a_system_admin(self):
        User.objects.create_superuser("root", password="Strong-pass-2026!")
        peer = make_user("peer", tier=Tier.SYSTEM_ADMIN)
        bearer(self.client, login(self.client, "root", "Strong-pass-2026!")["access"])
        response = self.client.patch(f"/users/accounts/{peer.pk}/tier/", {"tier": "user"}, format="json")
        self.assertEqual(response.status_code, 200)

    def test_last_system_admin_cannot_be_demoted(self):
        root = make_user("root", tier=Tier.SYSTEM_ADMIN)
        bearer(self.client, login(self.client, "root")["access"])
        response = self.client.patch(f"/users/accounts/{root.pk}/tier/", {"tier": "user"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_cannot_grant_own_tier(self):
        make_user("boss", tier=Tier.SUPER_ADMIN)
        target = make_user("t")
        bearer(self.client, login(self.client, "boss")["access"])
        response = self.client.patch(f"/users/accounts/{target.pk}/tier/", {"tier": "super_admin"}, format="json")
        self.assertEqual(response.status_code, 403)


class AccountDeleteTests(APITestCase):
    def setUp(self):
        make_user("admin", role="operator", tier=Tier.ADMIN)
        self.target = make_user("gone", role="agent")
        bearer(self.client, login(self.client, "admin")["access"])

    def test_decision_record_blocks_delete(self):
        Note.objects.create(note_name="n", approved_by=self.target.pk)
        response = self.client.delete(f"/users/accounts/{self.target.pk}/")
        self.assertEqual(response.status_code, 409)

    def test_incidental_columns_are_cleared(self):
        note = Note.objects.create(note_name="n", created_by=self.target.pk)
        response = self.client.delete(f"/users/accounts/{self.target.pk}/")
        self.assertEqual(response.status_code, 200)
        note.refresh_from_db()
        self.assertIsNone(note.created_by)
        self.assertFalse(User.objects.filter(pk=self.target.pk).exists())
