from basis.views import ReadViewSet
from notes.models import Note
from notes.serializers import NoteSerializer


class NoteViewSet(ReadViewSet):
    model = Note
    read_action = "note.read"
    serializer_class = NoteSerializer
    filters = {"title": "title__icontains", "status": "status"}
