import base64

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, connection, transaction
from django.test import override_settings

from basis.crypto import encrypt, index_of, mask
from notes.models import Note

pytestmark = pytest.mark.django_db

RRN = "9001011234567"


def raw_rrn(pk):
    with connection.cursor() as cursor:
        cursor.execute("select rrn from notes_note where id = %s", [pk])
        return cursor.fetchone()[0]


def test_db_stores_ciphertext():
    note = Note.objects.create(title="a", rrn=RRN)
    stored = raw_rrn(note.pk)
    assert stored.startswith("v1:")
    assert RRN not in stored


def test_roundtrip():
    note = Note.objects.create(title="a", rrn=RRN)
    assert Note.objects.get(pk=note.pk).rrn == RRN


def test_same_value_different_ciphertext():
    assert encrypt(RRN) != encrypt(RRN)


def test_old_key_version_still_decrypts(settings):
    note = Note.objects.create(title="a", rrn=RRN)
    keys = dict(settings.BASIS["ENCRYPTION_KEYS"])
    keys["2"] = base64.b64encode(b"k" * 32).decode()
    settings.BASIS = {**settings.BASIS, "ENCRYPTION_KEYS": keys, "ENCRYPTION_KEY_VERSION": "2"}
    assert Note.objects.get(pk=note.pk).rrn == RRN
    other = Note.objects.create(title="b", rrn="8001011234567")
    assert raw_rrn(other.pk).startswith("v2:")


def test_index_lookup_finds_row():
    note = Note.objects.create(title="a", rrn=RRN)
    assert Note.objects.get(rrn_index=index_of(RRN)).pk == note.pk


def test_index_blocks_duplicate_among_alive():
    Note.objects.create(title="a", rrn=RRN)
    with pytest.raises(IntegrityError), transaction.atomic():
        Note.objects.create(title="b", rrn=RRN)


def test_mask_rrn_with_hyphen():
    assert mask("rrn", "900101-1234567") == "900101-1******"


def test_mask_rrn_without_hyphen():
    assert mask("rrn", RRN) == "900101-1******"


def test_mask_passport():
    assert mask("passport", "M12345678") == "M********"


def test_mask_account():
    assert mask("account", "110-123-456789") == "**********6789"


def test_mask_unexpected_shape_hides_everything():
    assert mask("rrn", "12345") == "*****"


def test_missing_key_raises(settings):
    settings.BASIS = {"ROLES": ("writer",)}
    with pytest.raises(ImproperlyConfigured):
        Note.objects.create(title="a", rrn=RRN)
