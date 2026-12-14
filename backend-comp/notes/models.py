from django.db import models

from basis.models import SoftDeleteModel, alive_unique


class Note(SoftDeleteModel):
    title = models.CharField(max_length=200)
    status = models.CharField(max_length=20, default="draft")

    soft_cascade = ("comments",)

    class Meta:
        constraints = [alive_unique("title", name="uq_note_title_alive")]


class Comment(SoftDeleteModel):
    note = models.ForeignKey(Note, on_delete=models.PROTECT, related_name="comments")
    body = models.TextField()


class Reference(SoftDeleteModel):
    note = models.ForeignKey(Note, on_delete=models.PROTECT, related_name="references")
    url = models.URLField()
