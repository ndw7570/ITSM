from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import TestCase, TransactionTestCase

from workbase.attachments import service
from workbase.attachments.models import Attachment
from workbase.core.tests.helpers import make_user


def pdf(name: str = "홍길동_서류.pdf", size: int = 10) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, b"x" * size, content_type="text/plain")


class UploadRuleTests(TestCase):
    def test_rejects_unknown_extension(self):
        with self.assertRaises(service.UploadRejected) as caught:
            service.check(SimpleUploadedFile("a.zip", b"x"))
        self.assertEqual(caught.exception.status, 415)

    def test_rejects_empty_file(self):
        with self.assertRaises(service.UploadRejected):
            service.check(SimpleUploadedFile("a.pdf", b""))

    def test_unknown_folder_rejected(self):
        with self.assertRaises(service.UploadRejected):
            service.folder_of("payroll")

    def test_save_uses_server_key_and_type(self):
        user = make_user("u", role="agent")
        saved = service.save(pdf(), folder=service.upload_folder("ticket", user), uploaded_by=user.pk)
        self.assertTrue(saved.object_key.startswith(f"ticket/account/{user.pk}/"))
        self.assertNotIn("홍길동", saved.object_key)
        self.assertEqual(saved.content_type, "application/pdf")


class DiscardTests(TransactionTestCase):
    def test_storage_object_kept_when_transaction_rolls_back(self):
        saved = service.save(pdf(), folder="ticket/account/1")
        try:
            with transaction.atomic():
                service.discard(saved)
                raise RuntimeError("뒤 칸에서 실패")
        except RuntimeError:
            pass
        self.assertTrue(default_storage.exists(saved.object_key))
        self.assertFalse(Attachment.objects.all_with_deleted().get(pk=saved.pk).is_deleted)

    def test_storage_object_removed_after_commit(self):
        saved = service.save(pdf(), folder="ticket/account/1")
        with transaction.atomic():
            service.discard(saved)
        self.assertFalse(default_storage.exists(saved.object_key))
        self.assertTrue(Attachment.objects.all_with_deleted().get(pk=saved.pk).is_deleted)
