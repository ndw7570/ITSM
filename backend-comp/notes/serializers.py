from rest_framework import serializers

from basis.crypto import mask
from notes.models import Note


class NoteSerializer(serializers.ModelSerializer):
    rrn = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = ["id", "version", "title", "status", "rrn", "created_at"]

    def get_rrn(self, note) -> str | None:
        return mask("rrn", note.rrn)
