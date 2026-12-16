from django.test import TestCase

from testproject.sample.models import Note


class SoftDeleteQuerySetTests(TestCase):
    def setUp(self):
        self.first = Note.objects.create(note_name="a")
        self.second = Note.objects.create(note_name="b")

    def test_queryset_delete_marks_rows_instead_of_removing(self):
        count, _ = Note.objects.filter(pk=self.first.pk).delete()
        self.assertEqual(count, 1)
        self.assertFalse(Note.objects.filter(pk=self.first.pk).exists())
        self.assertTrue(Note.objects.all_with_deleted().get(pk=self.first.pk).is_deleted)

    def test_instance_delete_marks_row(self):
        self.second.delete()
        self.assertTrue(Note.objects.deleted_only().filter(pk=self.second.pk).exists())

    def test_hard_delete_removes_row(self):
        Note.objects.all_with_deleted().filter(pk=self.first.pk).hard_delete()
        self.assertFalse(Note.objects.all_with_deleted().filter(pk=self.first.pk).exists())

    def test_modes(self):
        self.first.delete()
        self.assertEqual(list(Note.objects.for_mode(None)), [self.second])
        self.assertEqual(list(Note.objects.for_mode("deleted")), [self.first])
        self.assertEqual(Note.objects.for_mode("all").count(), 2)
