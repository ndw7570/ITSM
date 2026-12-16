from django.db import models

from workbase.core.models import SoftDeleteModel


class Note(SoftDeleteModel):
    note_name = models.CharField(max_length=50)
    created_by = models.IntegerField(null=True, blank=True)
    approved_by = models.IntegerField(null=True, blank=True)
