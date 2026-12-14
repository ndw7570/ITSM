from django.db import models

from basis.crypto import BlindIndexField, EncryptedField
from basis.models import SoftDeleteModel, alive_unique
from basis.transitions import TransitionMixin


class Note(TransitionMixin, SoftDeleteModel):
    TRANSITIONS = {"draft": {"submitted"}, "submitted": {"approved", "draft"}, "approved": set()}

    title = models.CharField(max_length=200)
    status = models.CharField(max_length=20, default="draft")
    rrn = EncryptedField(null=True, blank=True)
    rrn_index = BlindIndexField(source="rrn", normalize="digits")

    soft_cascade = ("comments",)

    class Meta:
        constraints = [
            alive_unique("title", name="uq_note_title_alive"),
            alive_unique("rrn_index", name="uq_note_rrn_alive"),
        ]


class Comment(SoftDeleteModel):
    note = models.ForeignKey(Note, on_delete=models.PROTECT, related_name="comments")
    body = models.TextField()


class Reference(SoftDeleteModel):
    note = models.ForeignKey(Note, on_delete=models.PROTECT, related_name="references")
    url = models.URLField()
