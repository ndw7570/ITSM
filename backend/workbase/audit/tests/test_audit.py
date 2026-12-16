from django.test import TestCase

from workbase.audit.models import AuditEntry, AuditImmutable
from workbase.audit.service import record
from workbase.core.tests.helpers import make_user


class AuditImmutabilityTests(TestCase):
    def setUp(self):
        self.entry = record(make_user("op", role="operator", display_name="운영자"), "테스트", "상세")

    def test_entry_records_actor(self):
        self.assertEqual((self.entry.actor_name, self.entry.actor_role), ("운영자", "operator"))

    def test_cannot_edit_entry(self):
        self.entry.detail = "바꿈"
        with self.assertRaises(AuditImmutable):
            self.entry.save()

    def test_cannot_delete_entry(self):
        with self.assertRaises(AuditImmutable):
            self.entry.delete()
        with self.assertRaises(AuditImmutable):
            AuditEntry.objects.all().delete()
        with self.assertRaises(AuditImmutable):
            AuditEntry.objects.all().update(detail="x")
        self.assertEqual(AuditEntry.objects.get(pk=self.entry.pk).detail, "상세")
