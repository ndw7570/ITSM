from django.db import models

from core.models.common import SoftDeleteModel


class Decision(SoftDeleteModel):
    title = models.CharField(max_length=50, default="")
    approved_by = models.IntegerField(null=True, blank=True)
    updated_by = models.IntegerField(null=True, blank=True)
