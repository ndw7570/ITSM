import uuid
from pathlib import PurePath

from django.db import models

from basis.models import SoftDeleteModel


def stored_path(instance, filename: str) -> str:
    suffix = PurePath(filename).suffix.lower()
    return f"attachments/{uuid.uuid4().hex}{suffix}"


class Attachment(SoftDeleteModel):
    target_type = models.CharField(max_length=100)
    target_id = models.CharField(max_length=64)
    file = models.FileField(upload_to=stored_path)
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=20)
    size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)

    class Meta:
        indexes = [models.Index(fields=["target_type", "target_id"])]
