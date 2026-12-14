import pytest

from basis.errors import Conflict
from notes.models import Note

pytestmark = pytest.mark.django_db


def test_transition_table_enforced():
    note = Note.objects.create(title="a")
    with pytest.raises(Conflict) as caught:
        note.transition("approved", by=None, expected_version=note.version)
    assert caught.value.code == "bad_transition"


def test_transition_moves_and_bumps_version():
    note = Note.objects.create(title="a")
    note.transition("submitted", by=None, expected_version=1)
    note.refresh_from_db()
    assert note.status == "submitted"
    assert note.version == 2


def test_transition_with_stale_version_conflicts():
    note = Note.objects.create(title="a")
    with pytest.raises(Conflict) as caught:
        note.transition("submitted", by=None, expected_version=5)
    assert caught.value.code == "stale"
