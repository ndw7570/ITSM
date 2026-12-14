from rest_framework import serializers

from basis import policy
from basis.attachments.service import allow
from basis.commands import Command, CrudCommands
from notes.models import Note
from notes.serializers import NoteSerializer


def _own(actor, note) -> bool:
    return note.created_by_id == actor.pk


def _readable(actor, rows):
    if "reviewer" in actor.roles:
        return rows
    return rows.filter(created_by=actor)


policy.register("note.read", roles=("writer", "reviewer"), scope=_readable)
policy.register("note.create", roles=("writer",))
policy.register("note.update", roles=("writer",), object_check=_own)
policy.register("note.delete", roles=("writer",), object_check=_own)
policy.register("note.submit", roles=("writer",), object_check=_own)
policy.register("note.approve", roles=("reviewer",))
policy.register("note.attach", roles=("writer",), object_check=_own)
policy.register("note.detach", roles=("writer",), object_check=_own)
allow(Note, "note")

crud = CrudCommands(Note, ["title", "rrn"], "note", output=NoteSerializer)


class VersionInput(serializers.Serializer):
    version = serializers.IntegerField()


class SubmitNote(Command):
    action = "note.submit"
    model = Note
    scope_action = "note.read"
    input = VersionInput
    output = NoteSerializer

    def run(self, actor, target, data):
        target.transition("submitted", by=actor, expected_version=data["version"])
        return target


class ApproveNote(Command):
    action = "note.approve"
    model = Note
    scope_action = "note.read"
    input = VersionInput
    output = NoteSerializer

    def run(self, actor, target, data):
        target.transition("approved", by=actor, expected_version=data["version"])
        return target
