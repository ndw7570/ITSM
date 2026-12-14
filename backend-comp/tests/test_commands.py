import pytest
from django.core.exceptions import ImproperlyConfigured
from rest_framework import serializers

from basis.audit.models import AuditEntry
from basis.commands import Command, CrudCommands, execute
from basis.errors import Conflict, Denied
from notes.models import Note

pytestmark = pytest.mark.django_db


class Boom(Exception):
    pass


class RenameInput(serializers.Serializer):
    title = serializers.CharField()


class Rename(Command):
    action = "t.rename"
    model = Note
    input = RenameInput

    def run(self, actor, target, data):
        target.title = data["title"]
        target.save(update_fields=["title"])
        return target


class Explode(Command):
    action = "t.explode"

    def run(self, actor, target, data):
        Note.objects.create(title="half")
        raise Boom()


@pytest.fixture
def writer(make_user, isolated_policies):
    isolated_policies.register("t.rename", roles=("writer",))
    isolated_policies.register("t.explode", roles=("writer",))
    return make_user("w", roles=["writer"])


def test_execute_checks_policy_before_run(make_user, isolated_policies):
    isolated_policies.register("t.rename", roles=("writer",))
    note = Note.objects.create(title="a")
    with pytest.raises(Denied):
        execute(Rename, make_user("r", roles=["reviewer"]), target_id=note.pk, payload={"title": "b"})
    note.refresh_from_db()
    assert note.title == "a"


def test_execute_rolls_back_on_error(writer):
    with pytest.raises(Boom):
        execute(Explode, writer)
    assert Note.all_objects.count() == 0
    assert AuditEntry.objects.count() == 0


def test_execute_writes_audit_with_diff(writer):
    note = Note.objects.create(title="a")
    execute(Rename, writer, target_id=note.pk, payload={"title": "b"})
    entry = AuditEntry.objects.get(action="t.rename")
    assert entry.before["title"] == "a"
    assert entry.after["title"] == "b"
    assert entry.target_id == str(note.pk)


def test_missing_target_is_not_found(writer):
    from basis.errors import NotFound

    with pytest.raises(NotFound):
        execute(Rename, writer, target_id=999, payload={"title": "b"})


def test_deleted_target_is_not_found(writer):
    from basis.errors import NotFound

    note = Note.objects.create(title="a")
    note.delete()
    with pytest.raises(NotFound):
        execute(Rename, writer, target_id=note.pk, payload={"title": "b"})


def test_input_with_protected_field_rejected_at_definition():
    class Sneaky(serializers.Serializer):
        deleted_at = serializers.DateTimeField()

    with pytest.raises(ImproperlyConfigured):
        type("Bad", (Command,), {"action": "t.bad", "input": Sneaky, "run": lambda *a: None})


def test_command_without_action_rejected_at_definition():
    with pytest.raises(ImproperlyConfigured):
        type("NoAction", (Command,), {"run": lambda *a: None})


def test_crud_requires_explicit_fields():
    with pytest.raises(ImproperlyConfigured):
        CrudCommands(Note, [], "t")
    with pytest.raises(ImproperlyConfigured):
        CrudCommands(Note, "__all__", "t")
    with pytest.raises(ImproperlyConfigured):
        CrudCommands(Note, ["title", "deleted_at"], "t")


def test_crud_rejects_status_field_of_transition_model():
    with pytest.raises(ImproperlyConfigured):
        CrudCommands(Note, ["title", "status"], "t")


def test_crud_update_with_stale_version_conflicts(make_user, isolated_policies):
    crud = CrudCommands(Note, ["title"], "t")
    isolated_policies.register("t.read", roles=("writer",))
    isolated_policies.register("t.update", roles=("writer",))
    note = Note.objects.create(title="a")
    with pytest.raises(Conflict) as caught:
        execute(crud["update"], make_user("w", roles=["writer"]), target_id=note.pk, payload={"title": "b", "version": 99})
    assert caught.value.code == "stale"


def test_crud_create_update_delete_flow(make_user, isolated_policies):
    crud = CrudCommands(Note, ["title"], "t")
    for verb in ("read", "create", "update", "delete"):
        isolated_policies.register(f"t.{verb}", roles=("writer",))
    actor = make_user("w", roles=["writer"])
    note = execute(crud["create"], actor, payload={"title": "a"})
    assert note.created_by == actor
    note = execute(crud["update"], actor, target_id=note.pk, payload={"title": "b", "version": note.version})
    assert note.title == "b" and note.version == 2
    execute(crud["delete"], actor, target_id=note.pk, payload={"version": note.version})
    assert not Note.objects.filter(pk=note.pk).exists()
    assert list(AuditEntry.objects.values_list("action", flat=True).order_by("id")) == ["t.create", "t.update", "t.delete"]


def test_unregistered_command_action_denied(make_user):
    with pytest.raises(Denied):
        execute(Explode, make_user("w", roles=["writer"]))
