from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from basis import clock
from basis.errors import Denied

_APPEND_ONLY = "감사 기록은 추가만 됩니다. 고치거나 지울 수 없습니다."


class AppendOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise Denied("audit_append_only", _APPEND_ONLY)

    def delete(self):
        raise Denied("audit_append_only", _APPEND_ONLY)

    def bulk_update(self, *args, **kwargs):
        raise Denied("audit_append_only", _APPEND_ONLY)

    def _raw_delete(self, using):
        raise Denied("audit_append_only", _APPEND_ONLY)


class AuditEntry(models.Model):
    at = models.DateTimeField(default=clock.now, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    actor_label = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    before = models.JSONField(null=True, encoder=DjangoJSONEncoder)
    after = models.JSONField(null=True, encoder=DjangoJSONEncoder)
    note = models.TextField(blank=True)

    objects = AppendOnlyQuerySet.as_manager()

    class Meta:
        ordering = ["-at", "-id"]
        base_manager_name = "objects"
        indexes = [models.Index(fields=["target_type", "target_id"]), models.Index(fields=["action"])]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise Denied("audit_append_only", _APPEND_ONLY)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise Denied("audit_append_only", _APPEND_ONLY)
