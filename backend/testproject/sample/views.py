from workbase.core.permissions import ANY_ROLE
from workbase.core.serializers import SoftDeleteSerializer
from workbase.core.views import BaseCommonViewSet
from testproject.sample.models import Note


class NoteSerializer(SoftDeleteSerializer):
    class Meta:
        model = Note
        fields = ("id", "note_name", "is_deleted")


class NoteViewSet(BaseCommonViewSet):
    queryset = Note.objects.all()
    serializer_class = NoteSerializer
    FILTER_FIELDS = {"note_name": "note_name__icontains"}
    default_ordering = ("id",)
    allowed_roles = {"list": ANY_ROLE, "retrieve": ANY_ROLE, "*": ("operator",)}
