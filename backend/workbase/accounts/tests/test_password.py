from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from workbase.accounts.models import UserProfile
from workbase.audit.models import AuditEntry
from workbase.core.tests.helpers import PASSWORD, bearer, login, make_user

Tier = UserProfile.Tier


class PasswordResetTests(APITestCase):
    def setUp(self):
        self.boss = make_user("boss", role="operator", tier=Tier.SUPER_ADMIN)
        bearer(self.client, login(self.client, "boss")["access"])

    def reset(self, user):
        return self.client.post(f"/users/accounts/{user.pk}/password/reset/")

    def test_cannot_take_over_system_admin(self):
        root = make_user("root", tier=Tier.SYSTEM_ADMIN)
        self.assertEqual(self.reset(root).status_code, 403)
        self.assertTrue(root.check_password(PASSWORD))

    def test_cannot_take_over_peer(self):
        dev = make_user("dev", tier=Tier.DEVELOPER)
        self.assertEqual(self.reset(dev).status_code, 403)

    def test_cannot_reset_self(self):
        self.assertEqual(self.reset(self.boss).status_code, 400)

    def test_resets_lower_account_and_cuts_its_sessions(self):
        agent = make_user("agent", role="agent")
        old = login(self.client, "agent")
        bearer(self.client, login(self.client, "boss")["access"])
        response = self.reset(agent)
        self.assertEqual(response.status_code, 200)
        temp = response.json()["results"]["temp_password"]
        agent.refresh_from_db()
        self.assertTrue(agent.check_password(temp))
        self.assertTrue(agent.profile.must_change_password)
        self.assertNotIn(temp, AuditEntry.objects.get(action="비밀번호 재발급").detail)

        bearer(self.client, old["access"])
        self.assertEqual(self.client.get("/users/me/").status_code, 401)
        refreshed = self.client.post("/users/auth/refresh/", {"refresh": old["refresh"]}, format="json")
        self.assertEqual(refreshed.status_code, 401)


class PasswordChangeTests(APITestCase):
    def test_change_clears_temp_flag_and_returns_new_tokens(self):
        user = make_user("fresh", role="agent")
        UserProfile.objects.filter(user=user).update(must_change_password=True)
        old = login(self.client, "fresh")
        bearer(self.client, old["access"])
        response = self.client.post(
            "/users/password/", {"current_password": PASSWORD, "new_password": "Another-strong-2026!"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        tokens = response.json()["results"]["tokens"]
        self.assertEqual(self.client.get("/users/me/").status_code, 401)
        bearer(self.client, tokens["access"])
        me = self.client.get("/users/me/")
        self.assertEqual(me.status_code, 200)
        self.assertFalse(me.json()["results"]["must_change_password"])
        self.assertEqual(self.client.get("/api/notes/").status_code, 200)

    def test_weak_password_rejected(self):
        make_user("weak", role="agent")
        bearer(self.client, login(self.client, "weak")["access"])
        response = self.client.post(
            "/users/password/", {"current_password": PASSWORD, "new_password": "12345678"}, format="json",
        )
        self.assertEqual(response.status_code, 400)


class TempPasswordLoginTests(APITestCase):
    def test_expired_temp_password_cannot_log_in(self):
        user = make_user("late", role="agent")
        UserProfile.objects.filter(user=user).update(
            must_change_password=True, temp_password_expires_at=timezone.now() - timedelta(minutes=1),
        )
        response = self.client.post("/users/auth/login/", {"username": "late", "password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 400)
