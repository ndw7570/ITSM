from django.db import models


class AuditEntry(models.Model):
    SYSTEM_ROLE = "system"
    SELF_ROLE = "self"

    occurred_at = models.DateTimeField(auto_now_add=True)
    actor_id = models.IntegerField(null=True, blank=True)
    actor_name = models.CharField(max_length=150)
    actor_role = models.CharField(max_length=20)
    action = models.CharField(max_length=100)
    detail = models.TextField(blank=True, default="")
    target_type = models.CharField(max_length=100, blank=True, default="")
    target_id = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "audit_entries"
        indexes = [
            models.Index(fields=["-occurred_at"], name="ix_audit_time"),
            models.Index(fields=["target_type", "target_id", "-occurred_at"], name="ix_audit_target_time"),
        ]

    def __str__(self):
        return f"{self.actor_name} {self.action}"
