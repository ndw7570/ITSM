import pytest

from basis.audit.models import AuditEntry
from basis.audit.service import record, snapshot
from basis.errors import Denied
from notes.models import Note

pytestmark = pytest.mark.django_db


def entry(make_user):
    return record(make_user("actor"), "note.create", Note.objects.create(title="t"), after={"title": "t"})


def test_record_fills_target_and_actor(make_user):
    saved = entry(make_user)
    assert saved.target_type == "notes.note"
    assert saved.actor_label == "actor"
    assert saved.after == {"title": "t"}


def test_audit_cannot_be_updated(make_user):
    saved = entry(make_user)
    saved.note = "changed"
    with pytest.raises(Denied):
        saved.save()


def test_audit_queryset_update_denied(make_user):
    entry(make_user)
    with pytest.raises(Denied):
        AuditEntry.objects.all().update(note="x")


def test_audit_queryset_delete_denied(make_user):
    entry(make_user)
    with pytest.raises(Denied):
        AuditEntry.objects.all().delete()
    assert AuditEntry.objects.count() == 1


def test_audit_instance_delete_denied(make_user):
    saved = entry(make_user)
    with pytest.raises(Denied):
        saved.delete()


def test_snapshot_hides_encrypted():
    note = Note(title="t", rrn="9001011234567")
    shot = snapshot(note)
    assert shot["rrn"] == "***"
    assert shot["title"] == "t"
    assert "rrn_index" not in shot


def test_snapshot_never_includes_password_hash(make_user):
    assert "password" not in snapshot(make_user("p"))
