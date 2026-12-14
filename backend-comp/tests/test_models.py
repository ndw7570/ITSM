import pytest
from django.db import IntegrityError, transaction
from django.test import override_settings

from basis.errors import Conflict, Denied
from notes.models import Comment, Note, Reference

pytestmark = pytest.mark.django_db


def test_queryset_delete_is_soft():
    note = Note.objects.create(title="a")
    removed = Note.objects.filter(pk=note.pk).delete()
    assert removed == 1
    assert not Note.objects.filter(pk=note.pk).exists()
    kept = Note.all_objects.get(pk=note.pk)
    assert kept.deleted_at is not None


def test_instance_delete_is_soft():
    note = Note.objects.create(title="a")
    note.delete()
    assert Note.all_objects.filter(pk=note.pk).exists()


def test_hard_delete_denied_by_default():
    Note.objects.create(title="a")
    with pytest.raises(Denied):
        Note.all_objects.all().hard_delete()
    assert Note.all_objects.count() == 1


@override_settings(BASIS={"ALLOW_HARD_DELETE": True})
def test_hard_delete_when_allowed():
    Note.objects.create(title="a")
    Note.all_objects.all().hard_delete()
    assert Note.all_objects.count() == 0


def test_alive_unique_allows_reuse_after_delete():
    first = Note.objects.create(title="same")
    with pytest.raises(IntegrityError), transaction.atomic():
        Note.objects.create(title="same")
    first.delete()
    Note.objects.create(title="same")
    assert Note.all_objects.filter(title="same").count() == 2


def test_delete_blocked_by_live_children():
    note = Note.objects.create(title="a")
    Reference.objects.create(note=note, url="https://example.invalid")
    with pytest.raises(Conflict) as caught:
        note.delete()
    assert caught.value.code == "has_children"
    assert Note.objects.filter(pk=note.pk).exists()


def test_queryset_delete_also_blocked_by_live_children():
    note = Note.objects.create(title="a")
    Reference.objects.create(note=note, url="https://example.invalid")
    with pytest.raises(Conflict):
        Note.objects.all().delete()
    assert Note.objects.filter(pk=note.pk).exists()


def test_soft_cascade_marks_declared_children():
    note = Note.objects.create(title="a")
    Comment.objects.create(note=note, body="b")
    note.delete()
    assert Comment.objects.count() == 0
    assert Comment.all_objects.get().deleted_at is not None


def test_fk_to_deleted_row_still_resolves():
    note = Note.objects.create(title="a")
    Comment.objects.create(note=note, body="b")
    note.delete()
    assert Comment.all_objects.get().note.title == "a"


def test_restore_clears_deleted_at():
    note = Note.objects.create(title="a")
    note.delete()
    note.restore(by=None)
    assert Note.objects.filter(pk=note.pk).exists()
