from datetime import date, timedelta

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from rest_framework.test import APIClient

from basis import clock
from basis.attachments.models import Attachment
from basis.audit.models import AuditEntry
from basis.crypto import mask
from basis.errors import Denied
from basis.settings.base import require_local_database
from notes.models import Note

pytestmark = pytest.mark.django_db
PW = "Very-long-pass-123"
PDF = b"%PDF-1.7\n" + b"0" * 64


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def authed(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_001_soft_delete_mode_patch_cannot_restore(make_user):
    writer = make_user("w", roles=["writer"])
    note = Note.objects.create(title="a", created_by=writer)
    note.delete()
    client = authed(writer)
    response = client.patch(f"/api/notes/{note.pk}/?soft_delete_mode=all", {"deleted_at": None}, format="json")
    assert response.status_code in (400, 405)
    assert Note.all_objects.get(pk=note.pk).deleted_at is not None


def test_001_update_command_cannot_touch_status_or_deleted(make_user):
    writer = make_user("w", roles=["writer"])
    note = Note.objects.create(title="a", created_by=writer, status="approved")
    client = authed(writer)
    client.post(f"/api/notes/{note.pk}/update/", {"version": 1, "status": "draft", "deleted_at": "2020-01-01T00:00:00Z"}, format="json")
    note.refresh_from_db()
    assert note.status == "approved"
    assert note.deleted_at is None


def test_001_cannot_detach_someone_elses_attachment_by_id(make_user):
    writer = make_user("w", roles=["writer"])
    other = make_user("o", roles=["writer"])
    victim_note = Note.objects.create(title="victim", created_by=other)
    attacker_note = Note.objects.create(title="attacker", created_by=writer)
    victim_file = authed(other).post(
        f"/api/attachments/notes.note/{victim_note.pk}/", {"file": SimpleUploadedFile("a.pdf", PDF)}, format="multipart"
    ).json()["data"]["id"]
    response = authed(writer).post(f"/api/attachments/notes.note/{attacker_note.pk}/{victim_file}/detach/")
    assert response.status_code == 404
    assert Attachment.objects.filter(pk=victim_file).exists()


def test_001_queryset_delete_does_not_hard_delete():
    Note.objects.create(title="a")
    Note.objects.all().delete()
    assert Note.all_objects.count() == 1


def test_001_owner_cannot_reset_system_admin_password(make_user, jwt_login):
    make_user("owner", tier="owner")
    system = make_user("sys", tier="system")
    client, _ = jwt_login("owner")
    assert client.post(f"/api/accounts/{system.pk}/reset-password/", {}, format="json").status_code == 403


@pytest.mark.parametrize("path, body", [("lock/", {"reason": "x"}), ("tier/", {"tier": "member"}), ("roles/", {"roles": []})])
def test_001_admin_cannot_manage_higher_tier(make_user, jwt_login, path, body):
    make_user("admin", tier="admin")
    owner = make_user("owner", tier="owner")
    client, _ = jwt_login("admin")
    assert client.post(f"/api/accounts/{owner.pk}/{path}", body, format="json").status_code == 403


def test_001_spoofed_xff_does_not_bypass_login_throttle(make_user, jwt_login):
    make_user("w")
    statuses = [
        jwt_login("w", password="wrong", HTTP_X_FORWARDED_FOR=f"198.51.100.{n}, 203.0.113.9")[1].status_code
        for n in range(6)
    ]
    assert statuses[-1] == 429


def test_001_old_token_dies_after_password_change(make_user, jwt_login):
    make_user("w", roles=["writer"])
    client, _ = jwt_login("w")
    old = client._credentials["HTTP_AUTHORIZATION"]
    client.post("/api/auth/password/", {"current": PW, "new": "Brand-new-pass-789"}, format="json")
    client.credentials(HTTP_AUTHORIZATION=old)
    assert client.get("/api/notes/").status_code == 401


def test_001_temp_password_cannot_be_used_for_work(make_user, jwt_login):
    make_user("w", roles=["writer"], temp_password_until=clock.now() + timedelta(days=1))
    client, _ = jwt_login("w")
    assert client.post("/api/notes/create/", {"title": "x"}, format="json").status_code == 403


def test_001_rrn_never_plaintext_in_db():
    note = Note.objects.create(title="a", rrn="9001011234567")
    with connection.cursor() as cursor:
        cursor.execute("select rrn from notes_note where id = %s", [note.pk])
        assert "9001011234567" not in cursor.fetchone()[0]


def test_001_passport_mask_hides_number():
    assert mask("passport", "M12345678") == "M********"


def test_001_audit_entries_cannot_be_deleted(make_user):
    from basis.audit.service import record

    record(make_user("a"), "x.y")
    with pytest.raises(Denied):
        AuditEntry.objects.all().delete()
    assert AuditEntry.objects.count() == 1


def test_001_tests_refuse_shared_database():
    with pytest.raises(ImproperlyConfigured):
        require_local_database({"default": {"ENGINE": "django.db.backends.postgresql", "HOST": "192.0.2.10"}})


def test_001_date_logic_uses_injected_clock(make_user):
    writer = make_user("w", roles=["writer"])
    with clock.freeze(date(2031, 3, 1)):
        note = Note.objects.create(title="a", created_by=writer)
    assert clock.today() != date(2031, 3, 1)
    assert note.created_at.date() == date(2031, 3, 1)
