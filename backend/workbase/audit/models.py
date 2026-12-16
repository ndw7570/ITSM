from django.db import models


class AuditImmutable(Exception):
    pass


ACTOR_SYSTEM = "system"
ACTOR_SELF = "self"


class AuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise AuditImmutable("감사 기록은 고칠 수 없습니다.")

    def delete(self):
        raise AuditImmutable("감사 기록은 지울 수 없습니다.")


class AuditEntry(models.Model):
    audit_entry_id = models.BigAutoField(primary_key=True, db_comment="이력ID")
    occurred_at = models.DateTimeField(auto_now_add=True, db_comment="발생일시")
    actor_id = models.IntegerField(null=True, blank=True, db_comment="행위자ID")
    actor_name = models.CharField(max_length=100, db_comment="행위자명")
    actor_role = models.CharField(max_length=20, db_comment="행위자역할")
    target_type = models.CharField(max_length=50, blank=True, default="", db_comment="대상종류")
    target_id = models.CharField(max_length=64, blank=True, default="", db_comment="대상ID")
    action = models.CharField(max_length=100, db_comment="행위")
    detail = models.TextField(blank=True, default="", db_comment="상세")

    objects = AuditQuerySet.as_manager()

    class Meta:
        db_table = "audit_entries"
        ordering = ("-occurred_at", "-audit_entry_id")
        indexes = [
            models.Index(fields=["target_type", "target_id", "-occurred_at"], name="ix_audit_target_time"),
            models.Index(fields=["-occurred_at"], name="ix_audit_time"),
        ]

    def save(self, *args, **kwargs):
        if self.pk is not None and not self._state.adding:
            raise AuditImmutable("감사 기록은 고칠 수 없습니다.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AuditImmutable("감사 기록은 지울 수 없습니다.")

    def __str__(self):
        return f"{self.actor_name} {self.action}"
