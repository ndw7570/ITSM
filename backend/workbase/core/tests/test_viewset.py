from rest_framework.test import APITestCase

from workbase.accounts.models import UserProfile
from workbase.audit.models import AuditEntry
from workbase.core.tests.helpers import make_user
from testproject.sample.models import Note


class BaseCommonViewSetTests(APITestCase):
    def setUp(self):
        self.note = Note.objects.create(note_name="첫 메모")
        self.requester = make_user("req", role="requester")
        self.operator = make_user("op", role="operator", display_name="운영자 김")
        self.admin = make_user("adm", role="operator", tier=UserProfile.Tier.ADMIN)
        self.nobody = make_user("none")

    def test_account_without_role_is_denied(self):
        self.client.force_authenticate(self.nobody)
        self.assertEqual(self.client.get("/api/notes/").status_code, 403)

    def test_read_open_to_any_role_write_only_to_declared(self):
        self.client.force_authenticate(self.requester)
        self.assertEqual(self.client.get("/api/notes/").status_code, 200)
        self.assertEqual(self.client.post("/api/notes/", {"note_name": "x"}).status_code, 403)

    def test_unknown_query_param_rejected(self):
        self.client.force_authenticate(self.requester)
        self.assertEqual(self.client.get("/api/notes/?mystery=1").status_code, 400)

    def test_is_deleted_cannot_be_written_back(self):
        self.note.delete()
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            f"/api/notes/{self.note.pk}/?soft_delete_mode=all", {"is_deleted": False}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Note.objects.all_with_deleted().get(pk=self.note.pk).is_deleted)

    def test_deleted_rows_hidden_from_non_admin(self):
        self.client.force_authenticate(self.operator)
        self.assertEqual(self.client.get("/api/notes/?soft_delete_mode=all").status_code, 403)

    def test_deleted_flag_hidden_by_default(self):
        self.client.force_authenticate(self.operator)
        row = self.client.get("/api/notes/").json()["results"][0]
        self.assertNotIn("is_deleted", row)

    def test_destroy_soft_deletes_and_audits(self):
        self.client.force_authenticate(self.operator)
        response = self.client.delete(f"/api/notes/{self.note.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Note.objects.all_with_deleted().get(pk=self.note.pk).is_deleted)
        entry = AuditEntry.objects.get(action="메모 삭제")
        self.assertEqual(entry.actor_name, "운영자 김")
        self.assertEqual(entry.actor_role, "operator")
        self.assertEqual((entry.target_type, entry.target_id, entry.detail), ("note", str(self.note.pk), "첫 메모"))
