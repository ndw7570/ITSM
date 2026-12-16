from django.db import models

from workbase.core.models import SoftDeleteModel


class Attachment(SoftDeleteModel):
    attachment_id = models.BigAutoField(primary_key=True, db_comment="첨부ID")
    object_key = models.CharField(max_length=500, db_comment="저장소 객체키")
    original_name = models.CharField(max_length=255, db_comment="원본 파일명")
    content_type = models.CharField(max_length=100, db_comment="MIME 타입")
    byte_size = models.BigIntegerField(db_comment="파일 크기(byte)")
    uploaded_at = models.DateTimeField(auto_now_add=True, db_comment="업로드일시")
    uploaded_by = models.IntegerField(null=True, blank=True, db_comment="업로드자ID")

    class Meta:
        db_table = "attachments"

    def __str__(self):
        return self.original_name
